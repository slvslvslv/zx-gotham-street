"""The show while the tape loads: its scene and its tables. The program is show.asm.

The bars of the tape run over the whole television picture, border and screen as one: down in perspective
to a horizon behind the city, bent round the moon, broken on the water. Every byte of the screen and every line of the
border has a level, the place of the bars' pattern that is seen there. When the bars move by one level, only what
stands at the edges of the bars changes, so the Spectrum makes itself a piece of code for each level (`gen` in show.asm)."""
import math, random
import numpy as np
import art, fighters, menu
from art import BLU, RED, MAG, GRN, CYN, YEL, WHT, B

HOR, SEA = 132, 140                                # the lines of the horizon and of the shore
MX, MY, R = 172, 44, 25                            # the moon
UNIT = 200                                         # levels from here on are the colours of a row of cells
LINES = range(-48, 240)                            # of the television picture; the screen is 0..191


def lev(y): return 5200 / (HOR - y + 34) if y < HOR else (4600 / (y - SEA + 26) if y >= SEA else 0)


def towers():
    """The black city: the top line for each column."""
    r = random.Random(5); t = []
    while len(t) < 32: w = r.choice([2, 2, 3, 3, 4]); t += [r.choice([80, 88, 72, 96, 64, 88, 80, 56])] * w
    t = t[:32]; t[:2] = 104, 96; t[30:] = 96, 104; t[19:24] = 88, 72, 72, 72, 80
    return t


def scene():
    """The still picture, where bars may be seen, and the levels."""
    pix = np.zeros((192, 256), np.uint8); sky = np.zeros((192, 256), np.uint8); lm = np.zeros((192, 32), int); top = towers()
    for x in range(32): sky[:top[x], 8 * x:8 * x + 8] = 1
    r = random.Random(9); x = 0
    while x < 32:                                  # roofs
        w = 1
        while x + w < 32 and top[x + w] == top[x]: w += 1
        k = r.choice('ts') if w >= 2 and not 19 <= x <= 23 else ''; c = 8 * x + 4 * w; y = top[x]
        if k == 's':
            for i in range(4 * w): sky[y - min(i, 12):y, 8 * x + i] = 0; sky[y - min(i, 12):y, 8 * (x + w) - 1 - i] = 0
            sky[y - 20:y, c - 1:c + 1] = 0
        if k == 't': sky[y - 9:y - 3, c - 6:c + 6] = 0; sky[y - 3:y, c - 5] = 0; sky[y - 3:y, c + 4] = 0; sky[y - 11:y - 9, c - 3:c + 3] = 0
        x += w
    yy, xx = np.mgrid[:192, :256]; d = np.hypot(xx + .5 - MX, yy + .5 - MY); sky[d < R + 2.2] = 0; moon = d < R
    for a, b, q in ((-13, -10, 5), (-12, 17, 3), (13, 12, 4), (-3, -18, 2.6)): moon &= ~((np.hypot(xx - MX - a, yy - MY - b) < q) & ((xx + yy) % 2 == 0))
    f = figure(); y0 = 72 - f.shape[0]; body = np.zeros_like(moon); body[y0:72, MX - 32:MX + 32] = f
    moon[72:] = 0; moon &= ~body; sky[body] = 0; pix[moon] = 1; sky[SEA:] = 1

    def air(x, y):                                 # the bars go round the moon like water round a stone
        dx = 8 * x + 4 - MX; dy = y + .5 - MY; w = max(0, min(1, x / 5, (31 - x) / 5)); w = w * w * (3 - 2 * w)
        return lev(min(MY + dy * (1 - w * min(.65, (R + 5) ** 2 / max(dx * dx + dy * dy, 1))), HOR - 1))
    def water(x, y):
        w = max(0, min(1, x / 3, (31 - x) / 3)); q = y - SEA
        return lev(max(SEA, y + w * (1.2 + q / 12) * math.sin(x * 1.9 + q * .55 + 1.3 * math.sin(x * .7))))
    for y in range(192):                           # two columns share a level where nobody sees it: that is faster
        for x in range(32):
            if y < HOR: lm[y, x] = round(air(x if math.hypot(8 * x + 4 - MX, y - MY) < R + 14 or x in (0, 31) else (x & ~1) + .5, y))
            elif y >= SEA: o = y // 2 % 2; lm[y, x] = round(water(min(31, max(0, (x + o) // 2 * 2 - o + .5)), y))
    lm[np.packbits(sky, axis=1) == 0] = 0
    return pix, sky, lm, top


def figure():
    """The hero on the tower, seen against the moon: legs apart, hands on the hips, the coat in the wind."""
    f = fighters.blob([((33, 15.5), (33, 17), 3, 2.6), ((33, 19), (33, 21), 1.5, 2), ((28.6, 23.4), (37.4, 23.4), 2, 2), ((33, 24), (33, 33), 4.8, 3), ((33, 33), (33, 36), 3, 3.6),
                       ((37.6, 23.6), (42.6, 28.6), 1.7, 1.4), ((42.6, 28.6), (36.6, 33.4), 1.4, 1.2),
                       ((31, 36), (28.4, 45), 2.5, 1.9), ((28.4, 45), (27, 54), 1.9, 1.5), ((35, 36), (38, 45), 2.5, 1.9), ((38, 45), (39, 54), 1.9, 1.5),
                       ((27, 54.5), (25, 55), 1.3, .9), ((39, 54.5), (41.6, 55), 1.3, .9)])
    coat = [(33, 21), (28, 21.5), (22, 25), (17, 27.5), (12.5, 27), (15, 31), (12, 35), (17, 36.5), (16.5, 41), (21.5, 40), (24.5, 43), (28, 39), (31, 33)]; line = []
    for k in range(len(coat)):                     # a round line through these points
        a, b, c, d = (coat[(k + q) % len(coat)] for q in (-1, 0, 1, 2))
        for t in np.arange(0, 1, .125): line.append([.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3) for q in (0, 1)])
    y, x = np.mgrid[:56 * 4, :64 * 4] / 4 + .125; m = np.zeros(y.shape, bool)
    for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
        if y0 != y1: m ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return f | (m.reshape(56, 4, 64, 4).mean((1, 3)) >= .5)


def cells(pix, sky, top):
    """The colours that never change, the levels of those that do, and the city's windows. The moon has the colours of the
    bars beside it: so its edge can be round, no matter where the cells are."""
    att = np.zeros((24, 32), int); unit = np.zeros((24, 32), int); lit = []
    for r in range(24):
        for x in range(32):
            if sky[8 * r:8 * r + 8, 8 * x:8 * x + 8].any() or r < 9 and math.hypot(8 * x + 4 - MX, 8 * r + 4 - MY) < R: unit[r, x] = UNIT + r
    for r in range(7, 13): lit += [(r, x) for x in range(32) if 8 * r >= top[x] + 4]
    lit += [(16, x) for x in range(1, 31) if not 7 <= x <= 24]
    return att, unit, lit


# A theme is a list of (rows, colour of the bars, colour between them) from the top of the border down; 36 rows. The moon is
# in rows 9 to 15, the horizon after row 23.
THEMES = [[(36, YEL, BLU)],
          [(6, BLU, 0), (2, MAG, 0), (8, YEL, 0), (3, RED, 0), (5, MAG, 0), (3, MAG, 0), (4, YEL, 0), (5, BLU, 0)],
          [(4, BLU, 0), (4, MAG, BLU), (8, YEL, RED), (4, YEL, MAG), (4, WHT, MAG), (3, YEL, MAG), (4, YEL, RED), (3, MAG, BLU), (2, BLU, 0)],
          [(5, BLU, 0), (3, CYN, 0), (8, WHT, 0), (4, CYN, 0), (4, WHT, 0), (4, CYN, 0), (8, BLU, 0)]]
LEADER = [(36, CYN, RED)]                          # as the ROM shows it


def picture(at=None):
    pix, sky, lm, top = scene(); att, unit, lit = cells(pix, sky, top); r = random.Random(3)
    pix[104:128] = menu.logo(); att[13], att[14], att[15] = YEL | B, YEL, RED | B
    for y, x in lit:
        k = r.choice((1, 1, 2, 2, 3)); att[y, x] = BLU
        for i in (0, 1):
            if k >> i & 1: pix[8 * y + 2:8 * y + 5, 8 * x + 1 + 4 * i:8 * x + 3 + 4 * i] = 1
    r.shuffle(lit)
    return pix, sky, lm, att, unit, lit


def automaton():
    """The tape's ear: for each state and level of the tape the next state. There is one step in each line of the television
    picture, 228 T. 128 states; + 128: the tape is at 1. The last eight say `a bit has come`, and which."""
    LONG, SPLIT = 12, 11
    names = [('dead',)]; idx = {}
    names += [('s', l, c) for l in (0, 1) for c in range(1, 14)] + [('p', l, c) for l in (0, 1) for c in range(1, 8)] + [('y', l, c) for l in (0, 1) for c in range(1, 7)]
    names += [('a', l, c) for l in (0, 1) for c in range(1, 14)] + [('b', l, c) for l in (0, 1) for c in range(2, SPLIT + 1)]
    assert len(names) <= 112, len(names)
    idx = {n: i for i, n in enumerate(names)}
    for i, (k, l, c) in enumerate((k, l, c) for k in 'SA' for l in (0, 1) for c in (1, 2)):      # S: while looking for a leader, A: in the data
        for b in (0, 1): idx[k, l, c, b] = 112 + 2 * i + b
    t = bytearray(256)
    for n, i in idx.items():
        for s in (0, 1):
            k = n[0]
            if k == 'dead': m = n
            else:
                l, c = n[1:3]
                if k in 'sS':
                    if s == l: m = ('S', l, 2, n[3]) if k == 'S' and c == 1 else ('s', l, min(c + 1, 13))
                    else: m = ('S', s, 1, int(8 <= c <= LONG))
                elif k == 'p': m = ('p', l, min(c + 1, 7)) if s == l else (('p', s, 1) if c == 7 else ('y', s, 1))
                elif k == 'y': m = (('y', l, c + 1) if c < 6 else ('dead',)) if s == l else ('a', s, 1)
                elif k in 'aA':
                    if s == l: m = ('A', l, 2, n[3]) if k == 'A' and c == 1 else (('a', l, c + 1) if c < 13 else ('dead',))
                    else: m = ('b', s, min(c + 1, SPLIT))
                elif k == 'b': m = ('b', l, min(c + 1, SPLIT)) if s == l else ('A', s, 1, int(c >= SPLIT))
            t[i + 128 * s] = idx[m]
    return bytes(t), idx


def rows(theme): return [a | b << 3 for n, a, b in theme for _ in range(n)]


def music(at):
    """The game's tune in F minor, a little flat: that is the key of the tape. Three channels; for each row of 6 frames the
    address of its numbers, in pages of their own (low and high bytes), then the numbers."""
    import sing, tune
    tune.KEY = -416; data = bytearray(); known = {}; pages = [bytearray() for _ in range(6)]
    def put(c, d):
        if d not in known: known[d] = at + 6 * 256 + len(data); data.extend(d)
        pages[2 * c].append(known[d] & 255); pages[2 * c + 1].append(known[d] >> 8)
    for bar, (ch, mel) in enumerate(tune.SONG):
        _, root, notes = tune.CHORDS[ch]
        for k in tune.FILL if bar % 8 == 7 else tune.BASS: put(0, tune.bass(tune.up(root, 12) if k in ('oct', 'hat') else root, k))
        for h in tune.ARP: put(1, tune.arp(notes, h))
        for m in mel.split():
            note, n = m.split(':')
            for k in range(int(n)):
                d = bytearray(tune.lead(note, k, int(n))); d[1] |= 0 if sing.units(note) else 128; put(2, bytes(d))   # 128: the tape can't sing it, so the chip does
    tune.KEY = 0; assert all(len(p) == 256 for p in pages); return b''.join(pages) + bytes(data)


if __name__ == '__main__':
    import squeeze
    pix, sky, lm, att, unit, lit = picture(); full = np.concatenate([lm, unit]).astype(np.uint8)
    pack = lambda d: len(squeeze.pack(bytes(d), b''))
    dx = full.copy(); dx[:, 1:] = full[:, 1:] - full[:, :-1]; dy = full.copy(); dy[1:] = full[1:] - full[:-1]; dxy = dy.copy(); dxy[:, 1:] = dy[:, 1:] - dy[:, :-1]
    print('levels', lm[lm > 0].min(), lm.max(), 'packed: plain', pack(full.tobytes()), 'dx', pack(dx.tobytes()), 'dy', pack(dy.tobytes()), 'dxy', pack(dxy.tobytes()), 'columns', pack(dy.T.tobytes()), pack(dx.T.tobytes()))
    print('states', len(automaton()[1]), 'windows', len(lit), 'table', pack(automaton()[0]))
    m = music(0x8000); print('tune', len(m), 'packed', pack(m))
