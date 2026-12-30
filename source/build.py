#!/usr/bin/env python3
"""Builds street.z80 and street.tap. Needs Python 3 with numpy, and pasmo."""
import json, os, re, struct, subprocess, sys
import numpy as np
import art, blitc, cast, city, menu, pack, pickle, roof, weave, tune, fx
from blitc import scr

HERE = os.path.dirname(os.path.abspath(__file__))
LINELO, FLOORTAB, SEG, PTAB, ROOFCOST, JUMPTAB, FALLTAB, FXTAB, FRAMES, PLAS = (
    0xA500, 0xA5C0, 0xA6C0, 0xA700, 0xA7B0, 0xA9B0, 0xA9CC, 0xAA00, 0xAA50, 0xBF80)
STASH = 0x7C20                                    # the menu keeps a part of the wall's code here
PIECES = 176                                      # room for so many in the tables at PTAB
P3 = int(os.environ.get('P3', 0))                 # for the +2A and +3? There the slow banks are 4-7 instead of 1, 3, 5, 7,
WHERE = {n: {1: 4, 4: 1, 3: 6, 6: 3}.get(n, n) if P3 else n for n in range(8)}       # so what is in bank n here goes there
PAGE = {n: 0x50 | WHERE[n] for n in range(8)}
NAME = 'street3' if P3 else 'street'
# Both versions keep everything at the same addresses, so that the tape needs only one of them and a small patch for the
# other. The one for the +2A and +3 has more program: it is built first, and the other leaves the same room.
LAYOUT = os.path.join(HERE, 'layout.json'); layout = {} if P3 or not os.path.exists(LAYOUT) else json.load(open(LAYOUT))
HZ = 'skhz: db ' + ','.join(map(str, city.HAZE[::2])) + '\n'
FIXED = ''


def bits(a):
    return np.packbits(np.asarray(a).astype(np.uint8), axis=-1)


def pasmo(name):
    subprocess.run(['pasmo', '--bin', name + '.asm', name + '.bin', name + '.sym'], cwd=HERE, check=True)
    sym = {m[1]: int(m[2], 16) for m in re.finditer(r'(?m)^(\S+)\s+EQU\s+0?([0-9A-F]+)H', open(os.path.join(HERE, name + '.sym')).read())}
    return open(os.path.join(HERE, name + '.bin'), 'rb').read(), sym


def with_gaps(name, code, sym):
    """Routines go where the other version has them, as far as there is room: gaps between them."""
    if not layout: return code, sym
    text = open(os.path.join(HERE, name + '.asm')).read(); there = layout[name]; before = ''; found = []; lines = text.split('\n')
    for i, l in enumerate(lines):
        m = re.match(r'(\w+):', l); c = re.sub(r'^\w+:', '', l).split(';')[0].strip()
        if m and m[1] in there and m[1] in sym and there[m[1]] >> 14 == sym[m[1]] >> 14: found.append((i, there[m[1]] - sym[m[1]], sym[m[1]] >> 14, bool(re.match(r'(ret|jp [^,]*|jr [^,]*)$', before))))
        if c and c not in ('endif', 'else') and not c.startswith('if '): before = c
    least = {}; gap = {}; put = {}
    for k in range(len(found) - 1, -1, -1):        # not more than what every later routine can take
        i, d, part, safe = found[k]; least[part] = min(least.get(part, d), d); found[k] = (i, least[part], part, safe)
    for i, d, part, safe in found:
        if safe and d > gap.get(part, 0): put[i] = d - gap.get(part, 0); gap[part] = d
    open(os.path.join(HERE, name + 'gaps.asm'), 'w').write('\n'.join(('        ds %d\n' % put[i] if i in put else '') + l for i, l in enumerate(lines)))
    code, sym = pasmo(name + 'gaps'); os.replace(os.path.join(HERE, name + 'gaps.sym'), os.path.join(HERE, name + '.sym')); return code, sym


def assemble(gen):
    open(os.path.join(HERE, 'tab.asm'), 'w').write(HZ)
    open(os.path.join(HERE, 'gen.asm'), 'w').write(gen)
    global names; code, names = with_gaps('engine', *pasmo('engine'))
    return code, {k.upper(): v for k, v in names.items()}


def assemble_game():
    """The rest of the program, in bank 3. It gets those names of the engine that it uses."""
    src = re.sub(r';.*', '', open(os.path.join(HERE, 'game.asm')).read()); own = set(re.findall(r'(?m)^(\w+):?\s', src))
    used = set(re.findall(r'\b[A-Za-z_]\w*', src)) - own
    open(os.path.join(HERE, 'eng.inc'), 'w').write(''.join('%s equ %d\n' % (n, names[n]) for n in sorted(used) if n in names))
    return with_gaps('game', *pasmo('game'))


def equs(d):
    return ''.join('%s equ %d\n' % kv for kv in d.items())


WALL = 0x92A0
N = 26; NF = 4
hero = cast.hero(); AIM = [cast.piece('hero', 'aim', 'up', f, 0) for f in (0, 1)]; assert AIM[1] == AIM[0] + 1
thug, ninja = cast.foe('thug', cast.THUG), cast.foe('ninja', cast.NINJA)
DRONE = [cast.thing('drone', art.drone(f), 36, cast.ALL) for f in (0, 1)][0]; BLAST = [cast.thing('blast', art.blast(f), 30, cast.HALF) for f in range(4)][0]
SPARK = cast.extra('flash', cast.flash(False)); cast.extra('big flash', cast.flash(True)); ITEMS = [cast.thing('item%d' % i, a, 50 - len(a), cast.ALL) for i, a in enumerate(art.ITEMS)][0]; assert len(cast.pieces) <= PIECES
env = lambda n, v: int(os.environ.get(n, v))
BASE = dict(SKYRATE=12, SKYSKIP=env('SKYSKIP', 100), HEAVY=env('HEAVY', 134 if P3 else 126), HEAVIER=env('HEAVIER', 130), OWED=env('OWED', 16), HEAVIEST=132 if P3 else 130, SKYFREE=env('SKYFREE', 104), SKYIDLE=env('SKYIDLE', 6), SKYBUSY=env('SKYBUSY', 108), ROADMAX=env('ROADMAX', 126 if P3 else 122), HUDMAX=env('HUDMAX', 120),
            FARTAB=SEG, NEARTAB=SEG + 32, ROOFTAB=0x5E00, ROOFCOST=ROOFCOST, MOON=city.MOON, ROW3=art.ROW3, WALL=WALL, LINELO=LINELO, FLOORTAB=FLOORTAB, ROADTAB=FLOORTAB + 32, JUMPTAB=JUMPTAB, FALLTAB=FALLTAB, FALL0=cast.FALL[0], PTAB=PTAB,
            HEROFR=FRAMES, THUGFR=FRAMES + len(hero), NINJAFR=FRAMES + len(hero + thug), AIM=AIM[0], DRONE=DRONE, BLAST=BLAST, SPARK=SPARK, PLAS=PLAS, PLASCOST=183 if P3 else 64, REPATCH=113 if P3 else 45, MSGCOST=244 if P3 else 350, BOLTCOST=51 if P3 else 16, MSGBUF=0x7F00, ITEMS=ITEMS, HX=120, HEROHP=56, GUNT=12, PATIENCE=env('PATIENCE', 2), CATCH=env('CATCH', 90), WVWAIT=env('WVWAIT', 60), WVCALM=env('WVCALM', 50), WINDT=env('WINDT', 18), WINDN=env('WINDN', 11), NF=NF,
            FULL=56, SHOTCOST=env('SHOTCOST', 14), RECHARGE=env('RECHARGE', 12), SHOTHARM=env('SHOTHARM', 7), HANDLOAD=env('HANDLOAD', 5), WAVE3=env('WAVE3', 7), WAITDEMO=900, PAGE3=PAGE[3], PAGE0=PAGE[0], STASH=STASH, MOONWAIT=280, TITLEWAIT=60,
            CYN_=5, WHT_=0x47, YEL_=0x46, RED_=0x42, SKYLINE_=art.SKYLINE, **{'G_' + n: 0xC000 + 3 * i for i, n in enumerate(('BOOT', 'MENU', 'RULES', 'HUD', 'AUTO', 'KEYS'))})
BASE.update({'P_' + p[0].upper(): i for i, p in enumerate(cast.HERO)}); BASE.update({'T_' + p[0].upper(): i for i, p in enumerate(cast.THUG)})
FXSIZE = fx.POINTS // 2 + 3
SOUND = dict({'FX_' + n.upper(): i for i, (n, _) in enumerate(fx.EFFECTS)}, FXTAB=FXTAB, FXPTS=fx.POINTS, FXSIZE=FXSIZE)
T3 = dict(ROADT=208, SKYT0=207, SKYT1=99, SKYT2=52, SKYT3=316, T3START=-1971, LOCKED=22, LOCKX=14, CROSSX=25, CROSSV=12, PACKIN=2, T3LIMIT=1143, T3SPARE=260, T3HOLD=3670, T3LATE=1100, ROOFOV=112, EMPTY=30, CLIP3=32, CLIP3B=24, EMPTYI=15, NOSPARK=44, ACROSS=32, ACRK=45, ACRG=8, EMPTY1=46, EMPTY2=75, REPWAIT=5,
          L_SPARK=111, L_ITEM=102, L_HLOW=116, L_HUP=73, L_AIM=76, L_LOW=150, L_UP=65, L_DRONE=133, L_PUFF=133)      # the +3's account of its time, see calibrate.py
if P3 and os.path.exists(os.path.join(HERE, 't3.json')): T3.update(json.load(open(os.path.join(HERE, 't3.json'))))
T3['ROOFMIN'] = T3['ROOFOV'] + 236
BASE.update({n: v & 65535 for n, v in T3.items()}, P3=P3, ROOF3=0)
BASE.update({n: 0 for n in 'W_BANK W_IX0 W_IY0 W_IX1 W_IY1 W_IX2 W_IY2 WALL3 WALL3T'.split()})
BASE.update(SOUND, TUNE=0, MUTE=0, FXQUIET=0, FXLIST=0, FLOORA=0)
empty = [not any(art.floor(s)[y, 8:240].any() for s in range(16)) for y in range(40)]
paper = [v >> 3 & 7 for v in art.FLOOR_COL]       # a change may hide in an empty line between lines with black paper
cols = [None if e and 0 < y < 39 and not (paper[y - 1] or paper[y] or paper[y + 1]) else art.FLOOR_COL[y] for y, e in enumerate(empty)]
if P3: import hold; ctab, T3COL, _, _, hold_t = hold.table(120, cols); open(os.path.join(HERE, 'ctab.asm'), 'w').write('        db ' + ','.join(map(str, ctab)) + '\n')
_, sym = assemble(equs(BASE))      # pass 1: where to return to
data, menu_sizes = menu.tables(); open(os.path.join(HERE, 'gamedata.asm'), 'w').write(data)
game_size = len(assemble_game()[0])

# --------------------------------------------------------------------- memory
class Bank:
    def __init__(self, n, start=0xC000):
        self.n, self.b, self.pc, self.end = n, bytearray(16384), start, 0x10000

    def room(self):
        return self.end - self.pc

    def put(self, data):
        assert len(data) <= self.room(), 'bank %d is full' % self.n
        at = self.pc; self.b[at - 0xC000:at - 0xC000 + len(data)] = data; self.pc += len(data)
        return at


banks = {n: Bank(n) for n in (0, 1, 3, 4, 6, 7)}
main = bytearray(0x4000)                          # bank 2, 8000-BFFF


def poke(at, data):
    main[at - 0x8000:at - 0x8000 + len(data)] = data


def word(v):
    return bytes((v & 255, v >> 8))


class Low:                                        # a free piece of bank 2, always paged in
    n = 0
    def __init__(self, at, end): self.pc, self.end = at, end
    def room(self): return self.end - self.pc
    def put(self, d):
        assert len(d) <= self.room(); at = self.pc; poke(at, d); self.pc += len(d); return at


class Tail(Low):                                  # the same in bank 3
    n = 3
    def put(self, d):
        assert len(d) <= self.room(); at = self.pc; banks[3].b[at - 0xC000:at - 0xC000 + len(d)] = d; self.pc += len(d); return at


# ---------------------------------------------------------------- the window, 80 lines
# Lines 0-23: the skyline, 256 pixels round, in 8 shifts of 1 pixel. A line is a ring of 32 bytes and the first
# 16 again; five lines stand side by side in a page, each line of a shift one page after the other.
far, near, roofs = city.far(), city.near(), city.roofs()
assert far.shape == (24, 256) and near.shape == (56, 768) and roofs.shape == (24, 768)
fartab = b''
upper = [(0xC0, 48 * k) for k in range(5)] + [(0xD0, 48 * k) for k in range(3)]                 # lines 0-15
lower = [(p, 48 * k) for p in (0xD0, 0xD8) for k in (3, 4)] + [(0xE0, 48 * k) for k in range(4)]     # lines 16-23
for s in range(8):
    for y in range(24):
        pg, base = (upper[s][0] + y, upper[s][1]) if y < 16 else (lower[s][0] + y - 16, lower[s][1])
        d = bits(np.roll(far[y], -s)).tobytes(); at = (pg << 8) + base - 0xC000; assert not any(banks[0].b[at:at + 48]); banks[0].b[at:at + 48] = d + d[:16]
    fartab += bytes(upper[s] + lower[s])
banks[0].pc = 0xE800
# Lines 24-79: the street, 768 pixels round, in 4 shifts of 2 pixels: lines i and i+28, 96 bytes and the first 16 again.
# The last 32 bytes of each page stay free, and 16 or 64 beside the skyline. They hold the sprites' tables of steps:
# four times eight bytes, each eight in the page after the last.
gaps = [(n, pg << 8 | lo) for n in (4, 6) for pg in range(0xC0, 0xF8, 4) for lo in range(224, 256, 8)] + [(0, pg << 8 | lo) for pg in range(0xC0, 0xE0, 4) for lo in (240, 248)] + [(0, pg << 8 | lo) for pg in (0xE0, 0xE4) for lo in range(192, 256, 8)]
neartab = b''
for s in range(4):
    b = banks[4 if s < 2 else 6]; neartab += bytes((PAGE[b.n], b.pc >> 8))
    for i in range(28): b.put(b''.join(d + d[:16] for d in (bits(np.roll(near[y], -2 * s)).tobytes() for y in (i, i + 28))) + bytes(32))
UNIT = 128                                        # of the time account in the engine
poke(SEG, fartab + neartab)
# What stands higher: strips of code in the free part of bank 5, and for each shift a table of their addresses
five = bytearray(0x7EC0 - 0x5E00); strip, index, strip_t = roof.strips(roofs); at = 512; adr = []
for c in strip: adr.append(0x5E00 + at); five[at:at + len(c)] = c; at += len(c)
assert len(five) == 0x7EC0 - 0x5E00, 'the roofs are %d bytes too long' % (len(five) - 0x7EC0 + 0x5E00)
for s in range(4): five[128 * s:128 * s + 126] = b''.join(word(adr[index[s][k % 48]]) for k in range(63))
roof_free = len(five) - at; five = five[:at]
views = np.array([[sum(strip_t[index[s][(k + i) % 48]] for i in range(15)) for k in range(48)] for s in range(4)])
poke(ROOFCOST, bytes(int(v + 260 + UNIT - 1) // UNIT for v in views.max(0)))
def weave_it(ret):                                # (it takes a while, so the last result is kept)
    key = (cols, ret, WALL, FXTAB, open(os.path.join(HERE, 'weave.py')).read()); file = os.path.join(HERE, '.wall')
    if os.path.exists(file):
        k, v = pickle.load(open(file, 'rb'))
        if k == key: return v
    v = weave.weave(120, cols, ret, WALL, FXTAB); pickle.dump((key, v), open(file, 'wb')); return v
code, fix, wall_t, events = weave_it(0)
low = [Low(WALL + len(code), LINELO), Low(PTAB + len(cast.pieces), ROOFCOST), Low(PTAB + 256 + len(cast.pieces), 0xA900), Low(PTAB + 512 + len(cast.pieces), JUMPTAB), Low(0xBF01, PLAS), Low(0xBD00, 0xBDBC), Low(layout.get('main', sym['MAIN_END']), WALL)]

high = Low(FRAMES + len(hero + thug + ninja), 0xBC00)
BASE.update(fix)
_, sym3 = assemble(equs(BASE)); assert sym3['MAIN_END'] == sym['MAIN_END']; sym = sym3     # the drawing code returns to these
assert sym['WALL_RET'] < WALL
code[-2:] = word(sym['WALL_RET']); poke(WALL, code)

# ---------------------------------------------------------------- floor, bank 3
banks[3].pc += game_size                          # the rules, the menu and the panel come first
if layout: assert game_size + 256 <= layout['rest']; banks[3].pc = 0xC000 + layout['rest']
floor_t = [0, 0, 0, 0]
if P3: BASE['ROOF3'] = banks[3].put(b''.join(bytes(round((v / 7.125 + T3['ROOFOV'] - T3['ROOFMIN']) / 2) for v in views[s]) + bytes(16) for s in range(4)))
rest = banks[3].pc - 0xC000
frames = [bits(art.floor(s)) for s in range(art.STEPS)]
differ = [y for y in range(art.FLOOR_H) if any((f[y] != frames[0][y]).any() for f in frames)]
assert min(differ) >= 8
def floor_part(f, ys, part, ret):
    lines = [(scr(art.FLOOR_Y + y), [int(f[y][i]) | int(f[y][i + 1]) << 8 for i in range(1, 31, 2)]) for y in ys]
    c = blitc.compile_wide_any(lines, 31, sym[ret]); floor_t[part] = max(floor_t[part], c.t); return word(banks[3].put(c.b))
FLOORA = floor_part(frames[0], range(8), 0, 'FLA_RET'); BASE['FLOORA'] = FLOORA[0] | FLOORA[1] << 8
for s, f in enumerate(frames):
    poke(FLOORTAB + 2 * s, floor_part(f, range(8, 16), 1, 'FLOOR_RET'))
    if s < 8:
        far_part = [y for y in differ if y >= 16]; assert (f[far_part] == frames[s + 8][far_part]).all(); h = (len(far_part) + 1) // 2
        for k, ys in enumerate((far_part[:h], far_part[h:])): poke(FLOORTAB + 32 + 16 * k + 2 * s, floor_part(f, ys, 2 + k, 'RP_RET'))

blitc.save_cache()
pickle.dump({i: (p['h'], p['dy'], p['marks'] is None) for i, p in enumerate(cast.pieces)}, open(os.path.join(HERE, 'pinfo.pkl'), 'wb'))
pickle.dump({i: p['name'] for i, p in enumerate(cast.pieces)}, open(os.path.join(HERE, 'names.pkl'), 'wb'))

# --------------------------------------------------------------------- the cast
PIECE3 = json.load(open(os.path.join(HERE, 'piece3.json'))) if P3 and os.path.exists(os.path.join(HERE, 'piece3.json')) else {}
def fighter_piece(no, p, b):
    p['key'] = str(no); b.put(b'' if P3 else bytes(2))      # (there the head is longer)
    org = b.pc; poke(PTAB + no, bytes((org & 255,))); poke(PTAB + 256 + no, bytes((org >> 8,))); poke(PTAB + 512 + no, bytes((PAGE[b.n],)))
    if P3:                                        # there it must be known exactly
        t, wait, part = PIECE3.get(p['key'], (p['t'] + 60, p['t'] * .35, .4)); wait += t - 14.25 * round(t / 14.25)
        head = bytes((p['pen'] - 1, p['w'], round(t / 14.25), round(wait / 7.125), min(255, round(part * 512)), p['dy']))
    else: head = bytes((p['pen'] - 1, p['w'], min(255, round((p['t'] + 300) / 16)), p['dy']))
    if p['marks'] is None: assert p['w'] > 2 or p['name'][:4] in ('dron', 'blas', 'item'); b.put(head + bytes((7 - p['h'] % 8 if P3 and 'lie low' in p['name'] else 7 if P3 else 0,)) + p['code'])
    else: compiled_piece(p, b, org, head)
def compiled_piece(p, b, org, head):
    """Header and code; the marks into a gap: for y mod 8 = 7, 5, 3, 1 (or 6, 4, 2, 0: all heights of a piece are
    even or all are odd) the addresses of the up to four steps to a new character row."""
    code = p['code'][:-2] + word(sym['SPR_RET']); n, marks = gaps.pop()
    assert p['code'][-3] == 0xC3 and len(p['marks']) <= 32
    m = [org + (13 if P3 else 11) + v for v in p['marks']] + [0] * (32 - len(p['marks'])); odd = 1 if 'flash' in p['name'] else 1 - (65 + p['dy']) % 2     # is the first of the eight an even line?
    b.put(head + b'\xFF' + word(1) + word(marks) + bytes((p['h'] - 1, PAGE[n])) + code)
    for j in range(4): put_at(n, marks + 256 * j, b''.join(word(m[8 * k + 2 * j + odd]) for k in range(4)))
def put_at(n, at, d):
    if at < 0xC000: assert not any(main[at - 0x8000:at - 0x8000 + len(d)]); return poke(at, d)
    assert not any(banks[n].b[at - 0xC000:at - 0xC000 + len(d)]); banks[n].b[at - 0xC000:at - 0xC000 + len(d)] = d
class Five:                                        # what is left after the roofs, always paged in
    n = 0; pc = 0x5E00 + len(five)
    def room(self): return STASH - self.pc
    def put(self, d): assert len(d) <= self.room(); at = self.pc; five.extend(d); self.pc += len(d); return at
fifth = Five()
need = sum(p['marks'] is not None for p in cast.pieces) - len(gaps)
if need > 0:                                       # more in bank 2, and the end of bank 3
    raise SystemExit('no room for the tables of %d pieces' % need)
soft = [p for p in cast.pieces if p['marks'] is None]; lines = [pack.rows(p['so'], p['ink']) for p in soft]
use = pack.choose([l for q in lines for _, l in q]) if soft else {}; at = {}; pack_code = 0
for shape in sorted(set(use.values())): c = pack.routine(shape, sym['NEXTROW1'])[0]; at[shape] = fifth.put(c); pack_code += len(c)
for p, q in zip(soft, lines): p['code'], p['t'] = pack.stream(q, use, at, sym['SPR_RET'])
SIZE = lambda i: (7 if cast.pieces[i]['marks'] is None else 13) + len(cast.pieces[i]['code'])
def fill(items, spaces):
    """Which piece goes where: fill the spaces one by one, each as full as possible (subset sums)."""
    left = sorted(items, key=SIZE, reverse=True)
    for b in spaces:
        best = {0: ()}
        for i in left:
            for v, c in list(best.items()):
                if v + SIZE(i) <= b.room() and v + SIZE(i) not in best: best[v + SIZE(i)] = c + (i,)
        for i in best[max(best)]: fighter_piece(i, cast.pieces[i], b); left.remove(i)
    return left
often = [i for i, p in enumerate(cast.pieces) if 'walk' in p['name'] or 'stand' in p['name']]          # best in the fast banks
left = fill(often, [banks[0], banks[4], banks[6], high])
left = fill(left + [i for i in range(len(cast.pieces)) if i not in often], [banks[0], banks[4], banks[6], high, banks[1], banks[7], banks[3], fifth])
if left: raise SystemExit('no room for %d pieces, %d bytes' % (len(left), sum(map(SIZE, left))))
poke(FRAMES, bytes(hero + thug + ninja)); assert (FRAMES & 255) + len(hero) <= 256
for sh in range(4):
    a = np.zeros((8, 16), np.uint8); a[:, 2 * sh:2 * sh + 10] = art.plasma(); mk, vl = ~bits(a > 0), bits(a == 2)
    poke(PLAS + sh * 32, b''.join(bytes((mk[y, 0], mk[y, 1], vl[y, 0], vl[y, 1])) for y in range(8)))

# --------------------------------------------------------------- small tables
for y in range(192):                              # two columns to the left, so that columns count from -2
    poke(LINELO + y, bytes(((scr(y) - 2) & 255,))); poke(LINELO + 256 + y, bytes(((scr(y) - 2) >> 8,)))
poke(JUMPTAB, bytes(2 * round(13 * (1 - ((i - N / 2) / (N / 2)) ** 2)) for i in range(N)))      # heights are even
poke(FALLTAB, bytes(2 * max(0, round(10 * (1 - ((i - 7) / 10.5) ** 2))) for i in range(18)))

# --------------------------------------------------------------------- sound
fx_bytes = 0; fx_list = b''
ends = []
def place_sound(d):
    for m in [high] + ends + [banks[3]] + low:                    # bank 3 is paged in when the sound is made
        if m.room() >= len(d): return m.put(d)
    raise SystemExit('no room for %d bytes of sound' % len(d))
for name, fr in sorted(fx.EFFECTS, key=lambda e: len(e[1])):      # short ones first into the small free pieces
    d = b''.join(fx.code(f, sym['BE_RET']) for f in fr); fx_bytes += len(d)
    SOUND[name] = next((m.put(d) for m in low + [high] + ends + [banks[3]] if m.room() >= len(d)))
for name, fr in fx.EFFECTS: fx_list += bytes((len(fr) + 1,)) + word(SOUND[name])
quiet = place_sound(fx.code([0] * fx.POINTS, sym['BE_RET'])); fx_list = place_sound(fx_list); mute = place_sound(bytes(30))
room = banks[3].room() + high.room(); seq = tune.compile_tune(lambda d: place_sound(d))
bars_ = place_sound(b''.join(banks[3].b[a - 0xC000 + 2 * i:a - 0xC000 + 2 * i + 2] if a >= 0xC000 else main[a - 0x8000 + 2 * i:a - 0x8000 + 2 * i + 2] for i in range(len(tune.SONG)) for a in seq) + b'\0\0')
BASE.update(TUNE=bars_, MUTE=mute, FXQUIET=quiet, FXLIST=fx_list)
gen = equs(BASE)
code, sym2 = assemble(gen)
assert sym2['SPR_RET'] == sym['SPR_RET'] and sym2['BE_RET'] == sym['BE_RET']
assert sym2['MAIN_END'] <= WALL and sym2['LOW_END'] <= 0x5E00, 'too long: main %d, low %d' % (sym2['MAIN_END'] - WALL, sym2['LOW_END'] - 0x5E00)
lowcode = bytes(2) + code[:sym2['LOW_END'] - 0x5B02].ljust(0x2FE, b'\0'); code = code[0x24FE:]; assert len(code) == sym2['MAIN_END'] - 0x8000
poke(0x8000, code)
game, gsym = assemble_game(); assert len(game) == game_size
if P3: json.dump(dict(main=sym2['MAIN_END'], rest=rest, engine=names, game=gsym), open(LAYOUT, 'w'))
assert len(game) == game_size and names['score'] >> 8 == names['score'] + 2 >> 8; banks[3].b[:game_size] = game
pix, att = art.still()
even = lambda v: bin(int(v)).count('1') % 2 == 0
assert not any(even(v) for v in bits(pix[40]))
assert all(even(v) for v in bits(pix[32:40]).flat) and all(even(v) for v in att[4]) and not any(even(v) for v in att[5])
assert not any(even(v) for s in range(8) for v in bits(np.roll(far[0], -s))) and not roofs[0].any()
assert [int(v) for v in bits(pix[32:40])[:, 5]] == list(city.HAZE)
bad = [(y, k) for y in range(32) for k in range(8) for v in [bits(np.roll(pix[y], -k))] if ((v[:-8] == art.ROW3) & (v[8:] == art.ROW3)).any()]
bad += [(y, k) for y in range(32) for k in range(256) for v in [bits(np.roll(pix[y], -k))] if ((v[:-8] == art.ROW3) & (v[8:] == art.ROW3)).any()]
assert not bad and art.ROW3 not in att[:4] and art.ROW3 not in att[5:] and art.ROW3 not in art.FLOOR_COL
screen = np.zeros(6912, np.uint8)
pb = bits(pix)
for y in range(192):
    screen[scr(y) - 0x4000:scr(y) - 0x4000 + 32] = pb[y]
screen[6144:] = att.reshape(-1)
ram = {WHERE[n]: bytes(b.b) for n, b in banks.items()}; ram[2] = bytes(main); ram[5] = (screen.tobytes() + lowcode + five).ljust(16384, b'\0')

# -------------------------------------------------------------------- outputs
def z80_snapshot():
    h = bytearray(30); h[8:10] = word(0xBD00); h[10] = 0x3F; h[29] = 1
    ext = bytearray(55 if P3 else 54); ext[0:2] = word(0x8000); ext[2] = 7 if P3 else 4; ext[3] = 0x10            # version 3, 128K or +3
    if P3: ext[54] = 4
    out = bytes(h) + word(len(ext)) + bytes(ext)
    for n in range(8):
        d = ram[n]; o = bytearray(); i = 0
        while i < 16384:
            j = i
            while j < 16384 and d[j] == d[i] and j - i < 255: j += 1
            if j - i >= 5 or (d[i] == 0xED and j - i >= 2): o += bytes((0xED, 0xED, j - i, d[i])); i = j
            elif d[i] == 0xED and i + 1 < 16384: o += d[i:i + 2]; i += 2
            else: o.append(d[i]); i += 1
        out += word(len(o)) + bytes((n + 3,)) + bytes(o)
    return out


def tap():
    def block(flag, d):
        x = flag
        for v in d: x ^= v
        return word(len(d) + 2) + bytes((flag,)) + bytes(d) + bytes((x,))

    def head(kind, name, n, p1, p2):
        return block(0, bytes((kind,)) + name.ljust(10).encode() + word(n) + word(p1) + word(p2))
    # The code after the screen lies where BASIC keeps its variables: it comes last, and the ROM's routine is entered
    # past the place where it would return to BASIC's way of ending a load, so interrupts stay off.
    order = [(5, 0x4000, ram[5][:6912]), (5, 0x5E00, bytes(five)), (2, 0x8000, ram[2])] + [(n, 0xC000, bytes(ram[n]).rstrip(b'\0')) for n in (0, 1, 3, 4, 6, 7) if any(ram[n])] + [(5, 0x5B00, lowcode)]
    # loader at 7F00h: page each bank in and call the ROM's tape routine, as a table says
    ld = bytes.fromhex('F3 31007F FD21') + b'TT' + bytes.fromhex(
        'FD7E00 01FD7F ED79'            # the page
        'FD6E01 FD6602 E5 DDE1'         # IX = where to
        'FD5E03 FD5604'                 # DE = how many
        '37 3EFF 14 08 15 F3 3E0F D3FE CD6205'
        '30FE'                          # stop on a tape error
        '110500 FD19 FD7E00 B7 20') + b'JJ' + bytes.fromhex('0080')
    ld = ld.replace(b'JJ', bytes((256 - (ld.index(b'JJ') + 1 - 8), 0xC3))).replace(b'TT', word(0x7F00 + len(ld)))
    for n, at, d in order: ld += bytes((0x10 | (n if at == 0xC000 else 0),)) + word(at) + word(len(d))
    ld += b'\0'; assert len(ld) < 256, len(ld)
    def num(v): return str(v).encode() + b'\x0E\x00\x00' + word(v) + b'\x00'
    line = b'\xFD' + num(32511) + b':\xE7' + num(0) + b':\xDA' + num(0) + b':\xD9' + num(0) + b':\xFB:\xEF""\xAF:\xF9\xC0' + num(32512) + b'\x0D'
    basic = struct.pack('>H', 10) + word(len(line)) + line
    return (head(0, 'GOTHAM ST', len(basic), 10, len(basic)) + block(255, basic) + head(3, 'loader', len(ld), 32512, 32768) + block(255, ld)
            + b''.join(block(255, d) for _, _, d in order))


open(os.path.join(HERE, NAME + '.z80'), 'wb').write(z80_snapshot())
open(os.path.join(HERE, NAME + '.ram'), 'wb').write(b''.join(ram[n].ljust(16384, b'\0') for n in range(8)))      # for tape.py
open(os.path.join(HERE, NAME + '.tap'), 'wb').write(tap())
print('wall with colours: ends at', wall_t, 'T; changes after line, before line:'); print(*events, sep='\n')
print('sound: effects %d bytes, tune %d bytes' % (fx_bytes, room - banks[3].room() - high.room()))
print('T-states: floor %s; engine %d bytes; %d pieces, %d bytes, dearest %d T' % (floor_t, len(code), len(cast.pieces), sum(SIZE(i) for i in range(len(cast.pieces))), max(p['t'] for p in cast.pieces)))
print('roofs: %d strips, %d bytes, %d free; a view costs %d on average, %d at most' % (len(strip), sum(map(len, strip)), roof_free, views.mean(), views.max()))
print('sky:', len(bad), 'pictures could be mistaken for the row that announces the window')
print('game: %d bytes with texts and pictures' % game_size, menu_sizes)
print('engine: %d bytes free, after the screen %d' % (WALL - sym2['MAIN_END'], 0x5E00 - sym2['LOW_END']))
print('packed: %d pieces, %d bytes, dearest %d T; %d line routines, %d bytes' % (len(soft), sum(len(p['code']) + 5 for p in soft), max([p['t'] for p in soft] + [0]), len(at), pack_code)); print('gaps left', len(gaps), 'tails', [e.room() for e in ends]); print('free', fifth.room(), high.room(), {n: b.room() for n, b in banks.items()}, [l.room() for l in low])
