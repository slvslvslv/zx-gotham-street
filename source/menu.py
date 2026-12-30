"""The menu and all texts: made here into the tables that game.asm prints from."""
import numpy as np
import art, lz
from art import BLU, RED, MAG, GRN, CYN, YEL, WHT, B

VERSION = '1.0'
MOVES = [('O P', 'WALK'), ('Q A', 'IN AND OUT'), ('SPACE', 'PUNCH X 3'), ('M', 'KICK'), ('N', 'JUMP'), ('B', 'GUN'),
         ('A+SPACE', 'UPPERCUT'), ('A+M', 'SWEEP'), ('N, M', 'FLYING KICK')]
TEXTS = [(9 + i, 11, k.ljust(8) + n) for i, (k, n) in enumerate(MOVES)] + [
    (8, 25, 'V' + VERSION), (19, 4, 'HEALTH'), (19, 14, 'AMMO'), (19, 22, 'POINTS'), (21, 2, 'HIGH'), (21, 17, 'SCORE'), (23, 8, 'SPACE TO START')]
MESSAGES = {'WAVE': 'WAVE     ', 'OVER': 'GAME OVER', 'RECORD': 'RECORD!  ', 'DEMO': 'DEMO     ', 'FISTS': 'USE FISTS'}
CHARS = '0123456789 ' + ''.join(sorted(set(''.join(t for _, _, t in TEXTS) + ''.join(MESSAGES.values())) - set('0123456789 ')))
code = lambda s: [CHARS.index(c) for c in s]


def font():
    out = b''
    for c in CHARS:
        g = np.zeros((8, 8), np.uint8); art.text(g, 1, 0, c); out += np.packbits(g, axis=-1).tobytes()
    return out


def logo():
    """The title in tall letters, 21 lines: the small ones three times as high, with round corners."""
    a = np.zeros((24, 256), np.uint8); x = 21
    for ch in 'GOTHAM STREET':
        if ch == ' ': x += 9; continue
        g = np.zeros((9, 10), np.uint8); art.text(g, 1, 1, ch); g = g[1:8, 1:7]
        b = np.pad(np.array([[g[y // 3, min(5, int(x0 / 2.5))] for x0 in range(15)] for y in range(21)]), 1); c = b.copy()
        for y in range(1, 22):
            for x0 in range(1, 16):                # an outer corner loses its pixel, an inner one gets one
                h, v = b[y, x0 - 1] + b[y, x0 + 1], b[y - 1, x0] + b[y + 1, x0]
                if h == 1 and v == 1: c[y, x0] = 0 if b[y, x0] else 1
        a[:21, x:x + 15] = c[1:-1, 1:-1]; x += 17
    assert x < 242, x
    return a


def palettes():
    """Colours line by line. Each palette goes round after 32 lines."""
    def flow(a, b, c, d, e):                       # from dark to bright and back, lines of two colours taking turns in between
        p = dict(a=a, b=b, c=c, d=d, e=e); return [p[x] for x in 'aababbcbccdcddedeededdcdccbcbbab']
    R, Y, W = RED | B, YEL | B, WHT | B
    pals = [flow(RED, R, YEL, Y, W), flow(BLU | B, BLU | B, CYN, CYN | B, W), flow(MAG, MAG | B, YEL, Y, W), flow(GRN, GRN | B, YEL, Y, W)]
    moon = [Y] * 22 + [W, Y, W, W, Y, W, W, W, W, Y, W, W, Y, W] + [Y] * 14 + [YEL, Y, YEL, YEL, R, YEL, YEL, R, YEL, YEL, Y, YEL, Y, YEL]
    wave1 = [R, R, R, R, YEL, YEL, Y, Y, W, W, W, Y, Y, YEL, YEL, R] * 2; wave2 = [Y] * 26 + [W, W, W, W, W, Y]
    assert len(moon) == 64 and all(len(p) == 32 for p in pals + [wave1, wave2])
    return pals, moon + moon[:32], wave1, wave2


def tables():
    """Source text for game.asm."""
    db = lambda n, d: '%s:\n' % n + ''.join('        db ' + ','.join(map(str, d[i:i + 24])) + '\n' for i in range(0, len(d), 24))
    pix, att = art.still(); pb = np.packbits(pix, axis=1)
    order = [(128 + r * 8 + y, x) for y in range(8) for r in range(8) for x in range(32)]
    panel = bytes(int(pb[y, x]) for y, x in order); colours = att[5:].tobytes()
    lg = np.packbits(logo(), axis=1); title = b''.join(lg[y::8].tobytes() for y in range(8))
    texts = b''.join(bytes((r % 8 * 32 + c, 0x40 + r // 8 * 8)) + bytes(code(t)) + b'\xFF' for r, c, t in TEXTS) + b'\0\0'
    m = np.zeros((24, 32), np.uint8)
    m[8, 25:30] = MAG | B                          # (rows 5 to 7, the title, stay black until its colours run)
    m[8:18, 1:11] = WHT | B; m[9:18, 11:19] = WHT; m[9:18, 19:30] = CYN; m[18:20, 1:30] = CYN | B; m[18:20, 1:4] = RED | B; m[18:20, 11:14] = YEL | B; m[18:20, 19:22] = GRN | B
    m[21, 1:30] = WHT; m[21, 7:13] = m[21, 23:29] = WHT | B; m[23, 1:30] = YEL | B
    items = b''.join(np.packbits(np.pad(a[1:-1, 1:-1] == 2, ((1, 1), (0, 1))), axis=1).tobytes() for a in art.ITEMS)
    sizes = {}; out = 'NGLYPH equ %d\nSPC equ %d\n' % (len(CHARS), CHARS.index(' '))
    for n, d in (('FONT', font()), ('TEXTS', texts), ('ICONS', items)): out += db(n, d); sizes[n] = len(d)
    for n, d in (('PANEL', panel), ('COLOURS', colours), ('TITLE', title), ('MENUCOL', m[5:].tobytes())): p = lz.pack(d); out += db(n, p); sizes[n] = (len(d), len(p))
    pals, moon, w1, w2 = palettes(); out += 'NPAL equ %d\n' % len(pals)
    for n, d in (('PAL0', sum(pals, [])), ('PALOFF', [0] * 32), ('MOONPAL', moon), ('WAVE1', w1), ('WAVE2', w2)): out += db(n, d); sizes[n] = len(d)
    for n, t in MESSAGES.items(): out += db('M_' + n, bytes(code(t)))
    return out, sizes


if __name__ == '__main__':
    print(tables()[1], len(CHARS), CHARS)
