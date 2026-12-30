#!/usr/bin/env python3
"""Builds the game for both kinds of 128K Spectrum and puts them on one tape, gotham-street.tap.

The tape: a BASIC line; the show (show.asm, show.py), which finds out which computer it is on, plays while the rest loads
and is then overwritten by the game; the game in packed blocks, the same for all. All blocks wait packed until the end.
A +2A or +3 puts the pages where that machine wants them and takes one block more, with corrections: its engine and the
numbers for its timing. On a 128 or grey +2 this block passes by: every block has a flag of its own (from 128 on: those
get the short leader)."""
import functools, operator, os, re, struct, subprocess, sys
from multiprocessing import Pool
import numpy as np
import sing, stopwatch, tune
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
HOME, TOP = 0x7D00, 0x7B14                              # the last part of the loader; the end of what the game brings along below it
SHOW, TUNE, ON = 0x9800, 0x8000, 0x8000                 # the show; its music; before that, the picture with all bars
LM, LMROWS, MINS, BLEV, AFTAB = 0x5B00, 216, 0x7600, 0x7800, 0x7920              # needed only while the show is prepared
PTRLO, PTRHI, RING, EDGES, DFA, FIFO, IMTAB, IRQ = 0xBE00, 0xBF00, 0x8D00, 0x8E00, 0x8F00, 0x9000, 0x9100, 0x9393; MORE = 0x9400     # the last six where the picture with all bars was
FLAGS = [130, 131, 132, 133, 134, 65, 135, 136, 137]    # of the blocks: below 128 they get the long leader, time for the show to begin
TURN = [5, 0, 1, 2, 3, 4, 6, 7, 8]                      # their order on the tape: first page 7, where the longest song has room
word = lambda v: struct.pack('<H', v)
db = lambda d, n=16: ''.join('        db ' + ','.join(map(str, d[i:i + n])) + '\n' for i in range(0, len(d), n))
dw = lambda d, n=8: ''.join('        dw ' + ','.join(map(str, d[i:i + n])) + '\n' for i in range(0, len(d), n))


def screen(pix, att):
    rows = np.packbits(pix, axis=1); out = bytearray(6912)
    for y in range(192): q = (y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2; out[q:q + 32] = rows[y].tobytes()
    out[6144:] = np.asarray(att, np.uint8).tobytes(); return bytes(out)


def scenery():
    """What show.asm includes, and what is packed for it."""
    import art, show
    from art import BLU, RED, B
    pix, sky, lm, att, unit, lit = show.picture(); equ = {}
    def say(name, row, s):
        col = (32 - len(s)) // 2; art.text(pix, 8 * col + 1, 8 * row, s)
        equ.update({name: 0x5800 + 32 * row + col, 'LEN0' if name == 'ATT0' else 'MSGLEN': len(s), 'PIX0': 0x4000 | (row & 24) << 8 | (row & 7) << 5 | col})
    say('MSGATT', 16, 'REWIND A LITTLE'); say('ATT0', 19, 'THIS GAME NEEDS 128K')
    still = pix.copy(); still[8 * 19:8 * 20] = 0; on = screen(still | sky, att)[:4096]; assert sky[140:].all() and not sky[128:140].any() and not still[140:].any()
    levels = np.concatenate([lm, unit]).astype(np.uint8); d = levels.copy(); d[1:] = levels[1:] - levels[:-1]
    border = bytes(round(show.lev(y)) for y in show.LINES)
    lo = min(lm[lm > 0].min(), min(b for b in border if b)); hi = max(lm.max(), max(border)); assert hi < show.UNIT - 1
    dfa, st = show.automaton()
    n = (int(hi) - 11 - int(lo)) // 12 + 1             # the show begins with so many edges of bars, 12 levels apart
    equ.update(NEDGES=n, EDGE0=int(hi) - 11 - 12 * (n - 1), TSTATE=0 if n % 2 else 255, KMIN=int(lo), KMAX=int(hi), UNIT=show.UNIT, LATE=13, LAG=110, WLEADER=12, WZERO=5, WONE=10, YELLOW=art.YEL | B,
               SEARCH=st['s', 0, 1], PILOT0=st['p', 0, 7], PILOT1=st['p', 1, 7])
    order = [23 - k for k in range(23)] + [23 + k for k in range(1, 14)]                  # new colours start at the horizon: rows 1..36
    steps = [(r, show.UNIT + r - 7 if 0 <= r - 7 < 24 and (unit == show.UNIT + r - 7).any() else 0) for r in order]
    themes = [show.rows(t) for t in show.THEMES]; assert all(len(t) == 36 for t in themes), [len(t) for t in themes]
    text = 'WINDOWS:\n' + dw([0x5800 + 32 * r + c for r, c in lit] + [0x5AFF] * 4) + 'WIPE:\n' + db([v for s in steps for v in s] + [0])
    text += 'LEADER:\n' + db(show.rows(show.LEADER)) + ''.join('THEME%d: dw THEME%d\n' % (i, (i + 1) % len(themes)) + db(t) for i, t in enumerate(themes)) + 'SILENT: db 0,0,0,56,0\nHUSH: ds 18\n'
    music = show.music(TUNE); assert len(music) <= RING - TUNE
    blobs = dict(pic=screen(pix, att), lm=d.tobytes() + bytes(BLEV - LM - d.size) + border, on=on, dfa=dfa, tune=music)
    return equ, text, blobs, len(lit)


def squeezed(job):
    import squeeze
    p = squeeze.pack(*job); return p, squeeze.unpack(p, job[1])[1]


def block(flag, d):
    x = flag
    for v in d: x ^= v
    return word(len(d) + 2) + bytes((flag,)) + bytes(d) + bytes((x,))


def head(kind, name, n, p1, p2): return block(0, bytes((kind,)) + name.ljust(10).encode() + word(n) + word(p1) + word(p2))


def corrections(old, new, page, start):
    """What must be written over the old memory of a page."""
    runs = []
    for i in range(len(old)):
        if old[i] != new[i]:
            if runs and i - runs[-1][1] <= 3: runs[-1][1] = i + 1
            else: runs.append([i, i + 1])
    return bytes((0x10 | page,)) + b''.join(word(start + k) + bytes((min(255, b - k),)) + new[k:min(b, k + 255)] for a, b in runs for k in range(a, b, 255)) + b'\0\0'


def main():
    if '-n' not in sys.argv:                           # -n: the two versions are there already
        for p3 in '1', '': subprocess.run([sys.executable, 'build.py'], env=dict(os.environ, P3=p3) if p3 else os.environ, check=True, stdout=subprocess.DEVNULL)
    one, three = ([open(n + '.ram', 'rb').read()[k:k + 16384] for k in range(0, 131072, 16384)] for n in ('street', 'street3'))
    assert not any(one[5][TOP - 0x4000:]) and not any(three[5][TOP - 0x4000:])
    where = {0: 0, 1: 4, 3: 6, 4: 1, 6: 3, 7: 7}; paged = list(where); low = TOP - 0x4000
    # Bank 5 comes last, over the place where the others were unpacked. Its corrections wait above it.
    PARK = TOP + 2; own = corrections(one[5][:low], three[5][:low], 0, 0x4000) + b'\0'
    fix = b''.join(corrections(one[n], three[where[n]], where[n], 0xC000) for n in paged) + corrections(one[2], three[2], 0, 0x8000)[:-2]
    fix += b''.join(word(PARK + k) + bytes((len(own[k:k + 255]),)) + own[k:k + 255] for k in range(0, len(own), 255)) + b'\0\0\0'
    assert PARK + len(own) <= HOME and 0x5B00 + len(fix) <= PARK
    around = list(one[2]) + list(one[3]) + [None] * 0x5B00       # what a +2A has from 8000h on, round to 5B00h, when the corrections come
    equ, text, blobs, windows = scenery(); names = list(blobs)
    # A page is unpacked over itself. For that its last four bytes come from elsewhere.
    jobs = [(one[n][:-4], b'') for n in paged] + [(one[2], b''), (fix, around), (one[5][:low], b'')] + [(blobs[n], b'') for n in names]
    with Pool() as pool: packed = pool.map(squeezed, jobs, 1)
    for n, (p, _) in zip(names, packed[9:]): open('z_%s.bin' % n, 'wb').write(p)
    room = [r for _, r in packed[:9]]; packed = [p for p, _ in packed[:9]]; size = list(map(len, packed)); assert max(room[:6]) <= 4
    # Where the blocks wait: each page's own at its end, but page 0 is full of the show's code. Those without a place of
    # their own are guests at the beginning of other pages. (The byte before a block is for its flag.) What the tape sings
    # comes in front of a block. It takes over from the sound chip on a beat: so its first note has to wait a little.
    at = {n: 0x10000 - size[i] for i, n in enumerate(paged)}; guest = {1: 0, 3: 6, 4: 8, 6: 7}; load = {}; songs = {}; clock = 0
    ROW = tune.FRAMES * sing.FRAME; LATE_BY = 1.25 * sing.FRAME                # so long after a block's flag the show knows of it
    for i in TURN:
        clock += (8063 if FLAGS[i] < 128 else 3223) * 2168 + 1402 + sing.length(bytes((FLAGS[i],)))
        if i == TURN[0]: first = 0; rows = 64; wait = 60; zero = clock + wait * sing.UNIT
        elif i == 7: first = rows = wait = 0               # this one is not for all
        else: first = -int(-((clock - zero + 60 * sing.UNIT) / ROW) // 4) * 4; rows = 32; wait = round((zero + first * ROW - clock) / sing.UNIT)
        songs[i] = (sing.sing(first % 256, rows, wait) if rows else b'', max(1, round((wait * sing.UNIT - LATE_BY) / sing.FRAME) + 1), first % 256, rows, wait)
        d = songs[i][0] + packed[i]; clock += sing.length(d + bytes((functools.reduce(operator.xor, d, FLAGS[i]),))) + 945 + 3546900
    song = {i: len(songs[i][0]) for i in songs}; load.update({i: (n, at[n] - song[i]) for i, n in enumerate(paged) if n})
    for n, i in guest.items(): load[i] = (n, 0xC001); assert 0xC001 + song[i] + size[i] + 2 < load[paged.index(n)][1], (n, i)
    fixat = HOME - size[7]; lastat = PARK - size[8]; assert HOME - 0x5B00 - len(fix) >= room[7] and PARK - TOP >= room[8] and 0x5B00 + size[8] <= fixat and size[8] <= 0x1800 and 0x5B00 + size[0] <= HOME
    def table_for(page, more):
        page = [page.get(n, n) for n in range(8)]; blocks = [i for i in TURN if i != 7 or more]
        def do(what, n, src=0, dst=0, x=0): return bytes((what, 0x10 | page[n])) + word(src) + word(dst) + word(x)
        def whole(n): return do(2, n, at[n], 0xC000) + bytes((4, 0x10 | page[n])) + one[n][-4:] + bytes(2)
        steps = do(1, 1, 0xC001 + song[0], 0x5B00, size[0]) + do(2, 0, 0x5B00, 0xC000) + bytes((4, 0x10 | page[0])) + one[0][-4:] + bytes(2) + whole(1)
        steps += do(1, 4, 0xC001 + song[8], 0x5B00, size[8]) + whole(4) + (do(1, 6, 0xC001 + song[7], fixat, size[7]) if more else b'') + whole(6) + whole(7)
        steps += do(3, 0) + do(1, 0, 0x5B00, 0x4000, size[8]) + do(2, 3, 0xC001 + song[6], 0x8000) + whole(3) + (do(2, 3, fixat, 0x5B00, 0x5B00) if more else b'')
        steps += do(1, 0, 0x4000, lastat, size[8]) + do(2, 0, lastat, 0x4000, PARK if more else 0) + b'\0'
        rows = b''.join(bytes((FLAGS[i], 0x10 | page[load[i][0]])) + word(load[i][1]) + word(song[i] + size[i]) + bytes(songs[i][1:4]) for i in blocks) + b'\0' * 9
        return steps, sum(song[i] + size[i] for i in blocks) // windows + 1, rows
    s1, w1, r1 = table_for({}, 0); s3, w3, r3 = table_for(where, 1)
    open('tables.asm', 'w').write('STEPS1:\n' + db(s1, 8) + 'STEPS3:\n' + db(s3, 8))
    def asm(name, src=None):
        subprocess.run(['pasmo', '--bin', (src or name) + '.asm', name + '.bin', name + '.sym'], check=True)
        return open(name + '.bin', 'rb').read(), {l.split()[0]: int(l.split()[-1].strip('H'), 16) for l in open(name + '.sym') if l.strip()}
    open('tapetab.asm', 'w').write('HOME equ %d\n' % HOME); res, sym = asm('resident'); assert len(res) < 0x280, len(res)     # (the stack comes down from 8000h)
    equ.update(SHOW=SHOW, HOME=HOME, HOMELEN=len(res), UNPACK=sym['unpack'], SOFTSTK=0x8000, TUNE=TUNE, TUNELOOP=TUNE, ON=ON, LM=LM, LMROWS=LMROWS, MINS=MINS, BLEV=BLEV,
               AFTAB=AFTAB, RING=RING, EDGES=EDGES, PTRLO=PTRLO, PTRHI=PTRHI, DFA=DFA, FIFO=FIFO, IMTAB=IMTAB, IRQ=IRQ, MORE=MORE)
    open('showdata.asm', 'w').write(text + 'TAB1: dw %d,%d\n' % (sym['STEPS1'], w1) + db(r1, 9) + 'TAB3: dw %d,%d\n' % (sym['STEPS3'], w3) + db(r3, 9))
    timed, loose = stopwatch.expand(open('show.asm').read()); open('show_.asm', 'w').write(timed)
    sym = {}
    for go in range(3):
        open('showtab.asm', 'w').write(''.join('%s equ %d\n' % kv for kv in equ.items()) + 'SCHED equ %d\nBOP equ SCHED+1000\nEXTRA equ BOP+592\nPRELEN equ %d\n' % (sym.get('once', 0), sym.get('prend', 0) - sym.get('pre', 0))); show, sym = asm('show', 'show_')
    assert sym['once'] + 1000 + 592 + 1700 <= PTRLO and sym['finish'] <= 0xC000, (hex(sym['once']), hex(sym['finish']))
    def num(v): return str(v).encode() + b'\x0E\x00\x00' + word(v) + b'\x00'
    line = b'\xFD' + num(32511) + b':\xE7' + num(0) + b':\xDA' + num(0) + b':\xD9' + num(0) + b':\xFB:\xEF""\xAF:\xF9\xC0' + num(SHOW) + b'\x0D'
    basic = struct.pack('>H', 10) + word(len(line)) + line
    tap = (head(0, 'GOTHAM ST', len(basic), 10, len(basic)) + block(255, basic) + head(3, 'show', len(show), sym['resident'], 32768) + block(255, show)
           + b''.join(block(FLAGS[i], songs[i][0] + packed[i]) for i in TURN))
    open('gotham-street.tap', 'wb').write(tap)
    t = lambda n: sum(5.9 * l / 1000 + 3 for l in n)
    print('show %d bytes, up to %04X: %s, last part %d; windows %d' % (len(show), sym['finish'], {n: os.path.getsize('z_%s.bin' % n) for n in names}, len(res), windows))
    print('songs', [(FLAGS[i], song[i]) + songs[i][1:] for i in TURN])
    print('game %s; corrections for the +2A and +3 %d bytes, packed %d' % ([n for i, n in enumerate(size) if i != 7], len(fix), size[7]))
    print('tape %d bytes, about %d s, %d of them before the show' % (len(tap), t([17, len(basic), 17, len(show)] + size + [sum(song.values())]), t([17, len(basic), 17, len(show)])))


if __name__ == '__main__': main()
