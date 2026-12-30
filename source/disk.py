#!/usr/bin/env python3
"""Builds the game for the +3 and puts it on a disk, gotham-street-plus3.dsk.

The disk has three files, as that of https://github.com/slvslvslv/zx-umbra: DISK, the BASIC line that the +3's menu starts;
LOADER (disk.asm); and GOTHAM.DAT, the packed game. There is only the version for the +2A and +3 here, so nothing has to be
corrected as on the tape."""
import os, struct, subprocess, sys
from multiprocessing import Pool
import numpy as np
import art, show
from art import YEL, WHT, B
from tape import HERE, HOME, TOP, word, db, dw, screen, squeezed
START, MASK, BITS, LM = 0x6000, 0x6900, 0x7900, 0xA200
PIECE = 2048                                           # read at a time; then the show has its turn
TRACKS, SECTORS, SECTOR, UNIT = 40, 9, 512, 1024       # the +3's own format; UNIT: what the directory counts in


def plus3(kind, data, param, more=0):
    """A file as +3 BASIC writes it: a header of 128 bytes in front. kind 0: a program, 3: code."""
    h = b'PLUS3DOS\x1A\x01\x00' + struct.pack('<IBHHH', len(data) + 128, kind, len(data), param, more)
    h = h.ljust(127, b'\0'); return h + bytes((sum(h) & 255,)) + data


def disk(files):
    """An image of a disk with these files, in the format of CPCEMU, which emulators and disk writers know."""
    size = SECTORS * SECTOR; tracks = bytearray(b'\xE5' * (TRACKS * size)); area = memoryview(tracks)[size:]       # the first track is reserved
    tracks[:16] = bytes((0, 0, TRACKS, SECTORS, 2, 1, 3, 2, 0x2A, 0x52)) + bytes(6)                                 # what kind of disk this is
    entry = 0; free = 2                                # the directory takes the first two units
    for name, data in files:
        stem, _, kind = name.partition('.')
        for n in range(0, len(data), 16 * UNIT):       # an entry of the directory knows 16 of them
            part = data[n:n + 16 * UNIT]; k = -(-len(part) // UNIT); assert (free + k) * UNIT <= len(area) and entry < 64, 'the disk is full'
            area[32 * entry:32 * entry + 32] = (b'\0' + stem.ljust(8).encode() + kind.ljust(3).encode() + bytes((n // (16 * UNIT), 0, 0, -(-len(part) // 128))) + bytes(range(free, free + k))).ljust(32, b'\0')
            area[free * UNIT:free * UNIT + len(part)] = part; free += k; entry += 1
    out = (b'MV - CPCEMU Disk-File\r\nDisk-Info\r\n' + b'Gotham Street'.ljust(14) + struct.pack('<BBH', TRACKS, 1, size + 256)).ljust(256, b'\0')
    for t in range(TRACKS):
        out += (b'Track-Info\r\n'.ljust(16, b'\0') + bytes((t, 0, 0, 0, 2, SECTORS, 0x52, 0xE5)) + b''.join(bytes((t, 0, s + 1, 2, 0, 0, 0, 0)) for s in range(SECTORS))).ljust(256, b'\0')
        out += tracks[t * size:(t + 1) * size]
    return bytes(out), free * UNIT


def asm(name, out=None):
    out = out or name; subprocess.run(['pasmo', '--bin', name + '.asm', out + '.bin', out + '.sym'], check=True)
    return open(out + '.bin', 'rb').read(), {l.split()[0]: int(l.split()[-1].strip('H'), 16) for l in open(out + '.sym') if l.strip()}


def main():
    if '-n' not in sys.argv: subprocess.run([sys.executable, 'build.py'], env=dict(os.environ, P3='1'), check=True, stdout=subprocess.DEVNULL)      # -n: the game is there already
    ram = open('street3.ram', 'rb').read(); page = [ram[k:k + 16384] for k in range(0, 131072, 16384)]; low = TOP - 0x4000; assert not any(page[5][low:])
    # the show: the picture, where bars may be seen, the level of each byte and which cells get the bars' colours
    pix, sky, lm, att, unit, lit = show.picture(); s = 'DISK ERROR'; col = (32 - len(s)) // 2; art.text(pix, 8 * col + 1, 128, s)
    pic = screen(pix, att); on = screen(pix | sky, att); mask = bytes(a ^ b for a, b in zip(pic, on)); assert sky[show.SEA:].all() and not sky[128:show.SEA].any() and not (pix & sky).any()
    levels = np.concatenate([lm, unit]).astype(np.uint8); d = levels.copy(); d[1:] = levels[1:] - levels[:-1]
    # Pages in the order of the disk. The last two come where the show is; 2 and 5 are unpacked over themselves, so 2 leaves its last four bytes to `resident`.
    order = [0, 3, 4, 6, 1, 7, 5, 2]; jobs = [(page[n][:{2: -4, 5: low}.get(n)], b'') for n in order] + [(pic, b''), (mask[:4096], b''), (d.tobytes(), b'')]
    with Pool() as pool: packed = pool.map(squeezed, jobs, 1)
    size = {n: len(p) for n, (p, _) in zip(order, packed)}; room = {n: r for n, (_, r) in zip(order, packed)}; park = TOP + room[5]
    at = {n: 0x8000 for n in order}; at[2] = 0xC000 - size[2]; at[5] = park - size[5]
    assert room[2] <= 4 and park <= HOME and max(size[n] for n in order[:6]) <= LM - 0x8000 and at[2] >= 0x8000 + size[7], (room, size)
    step = lambda what, n, src=0, dst=0, x=0: bytes((what, 0x10 | n)) + word(src) + word(dst) + word(x)
    steps = step(2, 7, at[7], 0xC000) + step(2, 0, at[2], 0x8000) + bytes((4, 0x12)) + page[2][-4:] + bytes(2) + step(3, 0) + step(2, 0, at[5], 0x4000) + step(0, 0)
    open('tapetab.asm', 'w').write('HOME equ %d\n' % HOME); open('tables.asm', 'w').write('STEPS:\n' + db(steps, 8)); res, rs = asm('resident', 'diskres')
    blobs = dict(RES=res, PIC=packed[8][0], MASK=packed[9][0], LM=packed[10][0]); equ = {}; a = 0x8000
    for n, b in blobs.items(): equ['B_' + n] = a; a += len(b)
    y = show.SEA; total = sum(size.values()); themes = [show.rows(t)[6:30] for t in [show.LEADER] + show.THEMES]
    equ.update(START=START, MASK=MASK, BITS=BITS, LM=LM, LMLEN=levels.size, HOME=HOME, RESLEN=len(res), BLOBLEN=a - 0x8000, UNPACK=rs['unpack'], STEP=rs['step'], STEPS=rs['STEPS'], PIECE=PIECE, PERWIN=total // len(lit),
               YELLOW=YEL | B, KMIN=int(lm[lm > 0].min()), KTOP=int(lm.max()) + 1, STRIDE=12, HORIZON=show.HOR // 8, SHORE=y, SHOREAT=0x4000 | (y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2,
               MSGATT=0x5800 + 32 * 16 + col, MSGLEN=len(s)); assert equ['KTOP'] + equ['STRIDE'] < 256
    open('disktab.asm', 'w').write(''.join('%s equ %d\n' % kv for kv in equ.items()))
    text = 'blocks:\n' + ''.join('        dw %d,%d\n        db %d\n' % (size[n], at[n], {5: 0x80, 2: 0xC0, 7: 0}.get(n, 0x10 | n)) for n in order) + '        dw 0,0\n        db 0\n'
    text += 'windows:\n' + dw([0x5800 + 32 * r + c for r, c in lit] + [0x5AFF] * 2) + 'themes:\n' + ''.join(db(t, 24) for t in themes) + '        db 255\nsilent:\n' + db([WHT] * 24, 24)
    open('diskdata.asm', 'w').write(text + '        if $ mod 256 > 224\n        ds 256-$ mod 256\n        endif\nfull:\n' + db([255] * 32, 16))
    code, sym = asm('disk'); assert sym['blobs'] <= min(MASK, at[5]) and BITS + 512 <= HOME, hex(sym['blobs']); loader = code + b''.join(blobs.values()); assert START + len(loader) <= 0x8000
    num = lambda v: str(v).encode() + b'\x0E\0\0' + word(v) + b'\0'
    line = b'\xFD' + num(START - 1) + b':\xE7' + num(0) + b':\xDA' + num(0) + b':\xD9' + num(0) + b':\xFB:\xEF"A:LOADER"\xAF:\xF9\xC0' + num(START) + b'\r'; basic = struct.pack('>H', 10) + word(len(line)) + line
    image, used = disk([('DISK', plus3(0, basic, 10, len(basic))), ('LOADER', plus3(3, loader, START)), ('GOTHAM.DAT', b''.join(p for p, _ in packed[:8]))])
    open('gotham-street-plus3.dsk', 'wb').write(image)
    print('loader %d bytes, %d of them program; game %s = %d; %d of 173 KB used' % (len(loader), len(code), size, total, used // 1024))


if __name__ == '__main__': main()
