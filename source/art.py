"""All pictures of the demo, drawn by code at the Spectrum's own resolution."""
import math, random
import numpy as np

BLU, RED, MAG, GRN, CYN, YEL, WHT = 1, 2, 3, 4, 5, 6, 7
B = 64                                               # BRIGHT

FONT = {k: v.split('/') for k, v in {
    'A': '.####./##..##/##..##/######/##..##/##..##/##..##', 'B': '#####./##..##/##..##/#####./##..##/##..##/#####.',
    'C': '.#####/##..../##..../##..../##..../##..../.#####', 'D': '#####./##..##/##..##/##..##/##..##/##..##/#####.',
    'E': '######/##..../##..../#####./##..../##..../######', 'F': '######/##..../##..../#####./##..../##..../##....',
    'G': '.#####/##..../##..../##.###/##..##/##..##/.#####', 'H': '##..##/##..##/##..##/######/##..##/##..##/##..##',
    'I': '.####./..##../..##../..##../..##../..##../.####.', 'K': '##..##/##.##./####../###.../####../##.##./##..##',
    'L': '##..../##..../##..../##..../##..../##..../######', 'M': '##..##/######/######/##..##/##..##/##..##/##..##',
    'N': '##..##/###.##/######/##.###/##..##/##..##/##..##', 'O': '.####./##..##/##..##/##..##/##..##/##..##/.####.',
    'P': '#####./##..##/##..##/#####./##..../##..../##....', 'R': '#####./##..##/##..##/#####./####../##.##./##..##',
    'S': '.#####/##..../##..../.####./....##/....##/#####.', 'T': '######/..##../..##../..##../..##../..##../..##..',
    'U': '##..##/##..##/##..##/##..##/##..##/##..##/.####.', 'V': '##..##/##..##/##..##/##..##/##..##/.####./..##..',
    'W': '##..##/##..##/##..##/##..##/######/######/##..##', 'X': '##..##/##..##/.####./..##../.####./##..##/##..##', 'Y': '##..##/##..##/.####./..##../..##../..##../..##..',
    '0': '.####./##..##/##.###/######/###.##/##..##/.####.', '1': '..##../.###../..##../..##../..##../..##../.####.',
    '2': '.####./##..##/....##/..###./.##.../##..../######', '3': '#####./....##/....##/..###./....##/....##/#####.',
    '4': '##..##/##..##/##..##/######/....##/....##/....##', '5': '######/##..../#####./....##/....##/##..##/.####.',
    '6': '.####./##..../#####./##..##/##..##/##..##/.####.', '7': '######/....##/...##./..##../..##../..##../..##..',
    '8': '.####./##..##/##..##/.####./##..##/##..##/.####.', '9': '.####./##..##/##..##/.#####/....##/....##/.####.',
    'J': '....##/....##/....##/....##/##..##/##..##/.####.', 'Q': '.####./##..##/##..##/##..##/##.###/##.##./.###.#', 'Z': '######/....##/...##./..##../.##.../##..../######',
    '.': '....../....../....../....../....../..##../..##..', '+': '....../..##../..##../######/..##../..##../......', ',': '....../....../....../....../..##../..##../.##...', '!': '..##../..##../..##../..##../....../..##../..##..',
    '%': '##..##/##.##./...##./..##../.##.../.##.##/##..##', '-': '....../....../....../######/....../....../......', ' ': '/'.join(['......'] * 7),
}.items()}


def text(img, x, y, s, scale=1, step=8, val=1):
    for ch in s:
        for j, row in enumerate(FONT[ch]):
            for i, c in enumerate(row):
                if c == '#':
                    img[y + j * scale:y + (j + 1) * scale, x + i * scale:x + (i + 1) * scale] = val
        x += step * scale


# ------------------------------------------------------------------ city layer
CITY_Y, CITY_W, CITY_H = 32, 128, 88
#            row 4 ................................................ row 14
CITY_INK = [BLU, BLU, BLU | B, BLU | B, MAG, MAG, MAG | B, MAG | B, RED, RED | B, RED | B]


def city():
    rnd = random.Random(11)
    a = np.zeros((CITY_H, CITY_W), np.uint8)
    towers = [(2, 22, 24), (26, 14, 48), (42, 26, 8), (70, 16, 32), (88, 20, 16), (110, 16, 48)]
    for n, (x, w, top) in enumerate(towers):
        xs = [(x + i) % CITY_W for i in range(w)]
        a[top:, xs] = 0
        a[top:top + 2, xs] = 1                                   # roof line
        a[top:, [xs[0], xs[1]]] = 1                              # lit corner
        a[top:, xs[-1]] = 1
        if n % 3 == 2:                                           # mast and stepped roof
            m = [xs[w // 2 - 1], xs[w // 2]]
            a[max(0, top - 8):top, m] = 1
            a[top - 3:top, xs[w // 2 - 4:w // 2 + 4]] = 1
        ribs = n % 2
        for y in range((top + 11) // 8 * 8, CITY_H, 8):          # floors: 5 lines of windows, 3 dark
            for i in range(4, w - 4, 6):
                if rnd.random() < (0.72 if ribs else 0.5):
                    for k in range(4):
                        a[y + 1:y + 6, xs[min(i + k, w - 4)]] = 1
    for x0, x1, top in ((22, 27, 64), (38, 44, 72), (66, 71, 64), (84, 89, 56), (106, 111, 72)):   # low roofs between
        a[top:top + 2, x0:x1 + 2] = 1
        for y in range((top + 9) // 8 * 8, CITY_H, 8):
            a[y + 1:y + 6, x0 + 1:x1] = 1
    return a


# ---------------------------------------------------------------- street layer
# Pictures are arrays of attribute colours: 0 = black, else the ink. A second
# array marks the solid area, where the city must not show through.
class Pic:
    def __init__(self, slots, lines):
        self.c = np.zeros((lines, slots * 32), np.uint8)
        self.solid = np.zeros((lines, slots * 32), bool)

    def box(self, x, y, w, h, col, fill=False):
        if fill:
            self.c[y:y + h, x:x + w] = col
        else:
            self.c[y:y + h, x:x + 2] = col; self.c[y:y + h, x + w - 2:x + w] = col
            self.c[y:y + 2, x:x + w] = col; self.c[y + h - 2:y + h, x:x + w] = col

    def mask(self, x, y, w, h):
        self.solid[y:y + h, x:x + w] = True
        return self


def lamp():
    p = Pic(1, 88)
    p.mask(22, 8, 10, 80)                                          # never wider than one word
    p.box(25, 11, 2, 69, CYN | B, True); p.box(28, 11, 1, 69, CYN | B, True)
    for y in (28, 56):
        p.box(23, y, 8, 2, CYN | B, True)
    p.box(23, 78, 8, 10, CYN | B, True); p.box(26, 80, 2, 6, 0, True)
    p.mask(6, 0, 26, 8)
    p.box(8, 0, 23, 3, YEL | B, True); p.box(10, 3, 19, 2, YEL | B, True)
    for x in range(12, 28, 4):
        p.box(x, 7, 2, 1, YEL | B, True)
    return p


def girder():
    p = Pic(1, 88)
    p.mask(6, 0, 24, 88)
    c = CYN
    p.box(8, 0, 3, 88, c, True); p.box(25, 0, 3, 88, c, True)
    for y in range(0, 88, 22):
        for k in range(22):
            x = 11 + k * 14 // 22
            p.c[y + k, x:x + 2] = c; p.c[y + k, 34 - x:36 - x] = c
        p.box(8, y, 20, 2, c, True)
    return p


def hotel():
    """Three slots wide, 72 lines: brick, neon, lit windows, a doorway."""
    p = Pic(3, 72)
    p.mask(6, 0, 90, 72)
    for y in range(24, 72, 8):                                     # brickwork, 8 lines a course
        off = 0 if (y // 8) % 2 else 8
        p.c[y + 1:y + 7, 8:94] = RED
        for x in range(8 + off, 94, 16):
            p.c[y + 1:y + 7, x:x + 2] = 0
        p.c[y + 4, 8:94] = 0
    p.c[0:3, 8:94] = RED | B; p.c[4:6, 8:94] = RED | B
    sign = np.zeros((16, 86), np.uint8); text(sign, 5, 1, 'HOTEL', 2, 8)
    p.c[8:24, 8:94][sign > 0] = MAG | B                            # neon sign
    for x in (16, 64):                                             # windows, with black around the glass
        p.c[24:49, x - 8:x + 24] = 0
        p.c[26:46, x:x + 16] = YEL | B
        p.c[26:46, x + 7:x + 9] = 0; p.c[35:37, x:x + 16] = 0
        p.c[47:48, x - 2:x + 18] = YEL | B
    p.c[48:72, 32:72] = 0                                          # doorway with canopy
    p.c[50:53, 34:70] = GRN | B
    for x in range(36, 68, 8):
        p.c[53:55, x:x + 4] = GRN | B
    p.c[57:72, 40:63] = CYN | B
    p.c[59:72, 42:51] = 0; p.c[59:72, 53:61] = 0
    p.c[64:66, 49:51] = CYN | B
    return p


def billboard():
    p = Pic(3, 88)
    p.mask(6, 8, 88, 40)
    p.box(8, 9, 84, 38, WHT, False)
    s = np.zeros((38, 84), np.uint8); text(s, 8, 6, '50FPS', 2, 7)
    p.c[9:47, 8:92][s > 0] = YEL | B
    for x in range(14, 88, 6):
        p.c[36:40, x:x + 3] = GRN | B
    for x in (24, 72):                                             # legs, city visible between them
        p.mask(x - 2, 48, 10, 40)
        p.box(x, 48, 2, 40, WHT, True); p.box(x + 4, 48, 2, 40, WHT, True)
        for y in range(50, 88, 8):
            p.box(x, y, 6, 2, WHT, True)
    return p


def car():
    p = Pic(3, 24)
    p.mask(6, 0, 84, 24)
    c = CYN | B
    prof = [30, 28, 26, 24, 22, 20, 18, 12, 9, 8]
    for i, x in enumerate(prof):
        p.c[3 + i, x:[60, 62, 64, 66, 68, 70, 74, 80, 85, 87][i]] = c
    p.c[13:19, 8:88] = c
    p.c[5:9, 28:42] = 0; p.c[5:9, 45:62] = 0
    p.c[14, 8:88] = 0; p.c[16:17, 20:76] = 0
    for cx in (22, 72):
        for y in range(24):
            for x in range(96):
                d = math.hypot(x - cx, y - 18)
                if d < 8.4: p.c[y, x] = 0
                if y < 24 and (d < 5.6 and d > 2.6 or d < 1.2): p.c[y, x] = c
    p.c[0:3, 38:43] = RED | B; p.c[0:3, 48:53] = BLU | B
    p.c[0:2, 43:48] = 0
    return p


def fence():
    p = Pic(1, 32)
    p.mask(0, 0, 32, 32)
    c = GRN
    for x in range(2, 32, 8):
        p.c[4:32, x:x + 2] = c; p.c[2:4, x:x + 1] = c
    p.c[8:10, :] = c; p.c[24:26, :] = c
    return p


def crate():
    p = Pic(1, 24)
    p.mask(6, 0, 25, 24)
    c = YEL
    p.box(8, 1, 21, 23, c); 
    for k in range(17):
        p.c[4 + k, 10 + k:12 + k] = c; p.c[4 + k, 26 - k:28 - k] = c
    return p


# --------------------------------------------------------------------- sprites
def _limb(a, p, q, r0, r1, v, S):
    n = int(max(2, math.hypot(q[0] - p[0], q[1] - p[1]) * 3))
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    for i in range(n + 1):
        t = i / n
        a[(xx / S - p[0] - (q[0] - p[0]) * t) ** 2 + (yy / S - p[1] - (q[1] - p[1]) * t) ** 2 < (r0 + (r1 - r0) * t) ** 2] = v


def _knee(h, f, a, b):
    dx, dy = f[0] - h[0], f[1] - h[1]
    d = min(math.hypot(dx, dy), a + b - .01)
    t = math.atan2(dy, dx) - math.acos(max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d))))
    return h[0] + a * math.cos(t), h[1] + a * math.sin(t)


def hero(phase, pose='run'):
    """An armoured trooper, 48x56. Parts are posed on a skeleton, then every
    part gets a black outline, a lit edge and a shade. Returns 0 clear, 1 black, 2 ink."""
    W, H, S = 48, 56, 3
    out = np.zeros((H, W), np.uint8)
    bob = [0, 1, 0, -1][phase % 4] * .8 if pose == 'run' else 0
    hx, hy = 19, 29 + bob
    parts = []

    def leg(ph, shade):
        ph %= 8
        if pose == 'run':
            fx, fy, tl = [(12, 24, 0), (4, 24.5, 0), (-4, 24.5, 0), (-12, 23.5, .5), (-16, 17, 1), (-7, 13, .7), (7, 15, .2), (14, 20, -.3)][ph]
        elif pose == 'jump':
            fx, fy, tl = (9, 14, .2) if ph < 4 else (-9, 18, .9)
        else:
            fx, fy, tl = (6, 24.5, 0) if ph < 4 else (-6, 24.5, 0)
        f = (hx - 1 + fx, 29 + fy)
        k = _knee((hx, hy), f, 13, 13.5)
        parts.append(([((hx, hy), k, 4.2, 3.3)], shade))
        parts.append(([(k, f, 3.7, 2.7)], shade))
        parts.append(([((f[0] - 1.5, f[1]), (f[0] + 6 * math.cos(tl), f[1] + 6 * math.sin(tl)), 2.2, 1.9)], shade))

    sw = math.sin((phase + 4) / 8 * 2 * math.pi + .6) * .9 if pose == 'run' else .3
    sh = (hx + 3, hy - 14)
    e = (sh[0] + 8 * math.sin(sw), sh[1] + 8 * math.cos(sw))
    parts.append(([(sh, e, 3, 2.6), (e, (e[0] + 7 * math.sin(sw + .9), e[1] + 7 * math.cos(sw + .9)), 2.6, 2.2)], 'far'))
    leg(phase + 4, 'far'); leg(phase, 'near')
    parts.append(([((hx, hy - 1), (hx + 1, hy - 7), 4.4, 4.8)], 'belt'))
    parts.append(([((hx + 1.5, hy - 10), (hx + 3, hy - 14), 6.4, 6)], 'near'))
    hd = (hx + 5, hy - 23)
    parts.append(([((hd[0] - .5, hd[1] - .5), (hd[0] + .8, hd[1] + 1.8), 4.9, 4.2)], 'near'))
    sh = (hx + 3, hy - 13); e = (sh[0] + 7, sh[1] + 3.5); h = (sh[0] + 14.5, sh[1] + 1.5)
    parts.append(([(sh, e, 3.6, 2.8), (e, h, 2.8, 2.3)], 'near'))
    for segs, kind in parts:
        big = np.zeros((H * S, W * S), np.uint8)
        for p, q, r0, r1 in segs:
            _limb(big, p, q, r0, r1, 1, S)
        m = big.reshape(H, S, W, S).mean((1, 3)) >= .5
        pad = np.pad(m, 1)
        ring = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~m
        out[ring] = 1
        yy, xx = np.mgrid[0:H, 0:W]
        if kind == 'near':                                        # lit from upper left, shaded lower right
            inner = pad[2:, 2:] & pad[1:-1, 2:] & pad[2:, 1:-1]
            lit = m & (inner | ((xx + yy) % 2 == 0))
        elif kind == 'belt':
            lit = m & (yy % 2 == 0)
        else:
            lit = m & ((xx + yy) % 2 == 0) & (yy % 2 == 0)
        out[m] = 1; out[lit] = 2
    y, x = int(round(hd[1])), int(round(hd[0]))
    out[y - 1:y + 1, x + 1:x + 6] = 1; out[y, x + 3:x + 5] = 2      # visor slit
    y, x = int(round(h[1])), int(round(h[0]))                       # gun
    out[y - 4:y + 1, x - 1:min(48, x + 10)] = 1; out[y - 3:y - 1, x:min(47, x + 9)] = 2; out[y - 1:y + 3, x:x + 2] = 2
    return outline(out)


def outline(a):
    """One more ring of black round the whole figure."""
    m = np.pad(a > 0, 1)
    ring = (m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]) & (a == 0)
    a = a.copy(); a[ring] = 1
    return a


def _from(rows):
    return np.array([[{'.': 0, 'o': 1, '#': 2}[c] for c in r] for r in rows], np.uint8)


def drone(f):
    half = ['............', '.....#######', '...#########', '..###.######', '.###..#.#.#.', '.#####......', '.###########', '..##.##.####',
            '...####.####', '.....##.....', '......###.##', '........#.##', '.........#..', '............']
    a = np.zeros((16, 26), np.uint8)
    for y, r in enumerate(half):
        for x, c in enumerate(r):
            if c == '#':
                a[y + 1, x + 1] = 2; a[y + 1, 24 - x] = 2
    if f:
        a[1, 3:23] = 0; a[1, 6:20:2] = 2
    else:
        a[0:2, 1:25] = 0; a[0, 1:25:3] = 2; a[1, 6:20] = 2
    a[(a == 0) & (np.add.outer(np.arange(16) - 7.5, np.zeros(26)) ** 2 / 60 + (np.arange(26) - 12.5) ** 2 / 170 < 1)] = 1
    return outline(a)


def crawler(f):
    """A ground robot on tracks, 26x24."""
    a = np.zeros((24, 26), np.uint8)
    a[2:22, 2:24] = 1
    a[3:9, 8:19] = 2; a[5:7, 10:15] = 1; a[5, 11 + f] = 2             # head and eye
    a[5:7, 1:8] = 2; a[4:8, 0:2] = 2                                  # barrel
    a[10:15, 4:23] = 2; a[12, 6:21:3] = 1; a[9, 11:16] = 2
    a[16:23, 2:25] = 2; a[17:22, 3:24] = 1
    for cx in (6, 13, 20):
        a[18:21, cx - 1:cx + 2] = 2; a[19, cx] = 1
    a[16, (2 + f * 2)::4] = 1; a[22, (4 - f * 2)::4] = 1
    return outline(a)


def blast(f):
    """Five frames of an explosion, 26x24."""
    rnd = random.Random(5)
    a = np.zeros((24, 26), np.uint8)
    yy, xx = np.mgrid[0:24, 0:26]
    d = np.hypot(yy - 11.5, (xx - 12.5) * .94); ang = np.arctan2(yy - 11.5, xx - 12.5)
    r = (7, 10, 11.5, 11.5, 11.5)[f] * (1 + .12 * np.sin(ang * 7 + f)); hole = (0, 2, 5, 8, 10)[f]
    dith = (xx + yy) % 2 == 0 if f < 3 else (xx % 2 == 0) & (yy % 2 == 0)
    a[d < r] = 1
    a[(d < r) & (d >= hole) & ((d < hole + 3) | dith)] = 2
    for _ in range(14):                                            # debris
        t, q = rnd.random() * 6.28, (6, 9, 11, 11.5, 11.5)[f] * (.7 + rnd.random() * .5)
        y, x = int(11.5 + q * math.sin(t)), int(12.5 + q * math.cos(t))
        if 0 <= y < 23 and 0 <= x < 25:
            a[y:y + 2, x:x + 2] = 2
    if f == 4:
        a[a == 1] = 0
    return a


def plasma():
    a = np.zeros((8, 10), np.uint8)
    yy, xx = np.mgrid[0:8, 0:10]; d = np.hypot(yy - 3.5, xx - 4.5)
    a[d < 4.6] = 1; a[d < 3.2] = 2; a[d < 1.2] = 1
    return a


# ----------------------------------------------------------------------- floor
FLOOR_Y, FLOOR_H, STEPS = 120, 40, 16
P = lambda ink, paper=0, bright=0: ink | paper << 3 | bright << 6
STREET, SKYLINE = P(CYN, 0, 1), P(MAG, 0, 1)
ROW3 = P(0, BLU, 1)                                       # colour of the row that tells the beam is near
# One colour for each line of the pavement. A change at a multiple of 8 costs nothing; the three others are woven into the wall.
FLOOR_COL = [P(WHT, 0, 1)] * 8 + [P(WHT)] * 8 + [P(WHT, 0, 1)] * 2 + [P(MAG, BLU)] * 6 + [P(MAG, 0, 1)] * 2 + [P(MAG, BLU, 1)] * 6 + [P(BLU)] * 8


def floor(step):
    """The pavement in three parts: 8 lines that never move, 8 lines of small slabs the fighters
    stand on, and 24 lines of the road, drawn only while the street scrolls."""
    y, q = np.mgrid[0:FLOOR_H, 0:256]
    a = ((q + y) % 2 == 0).astype(np.uint8)
    hor, cx = 88, 124; joints = (15, 23)
    a[0] = 1; a[1] = 0; a[2:4] = 1; a[4] = 0; a[5] = 1
    a[6:8] = 0; a[31] = 0; a[32:34] = 1; a[34] = 0; a[34:39] = a[34:39] & np.tile(np.arange(5)[:, None] % 2 == 0, (1, 256)); a[39] = 1    # the edge of the still frame
    for y in range(8, 31):
        s = (FLOOR_Y + y - hor) / (FLOOR_Y - hor)
        if y in joints: a[y] = 0; continue
        if y - 1 in joints or y - 2 in joints: a[y] = 1; continue
        row = sum(y > j for j in joints)
        p = 32 if y < 16 else 16                     # small stones on the road: eight steps are enough for them
        for k in range(-7 * 32 // p, 8 * 32 // p):
            xi = int(math.floor(cx + s * (k * p + (p // 2 if row % 2 else 0) - step * 2) + .5)); wd = 1 + (s > 1.5)
            a[y, max(0, xi):max(0, xi + wd)] = 0
    return a


def token(sign):
    """A bright disc of 15 x 14 pixels with a black sign on it: something to pick up."""
    rows = sign.split('/'); y, x = np.mgrid[0:14, 0:15]; a = np.where(((x - 7) / 7.6) ** 2 + ((y - 6.5) / 7.1) ** 2 < 1, 2, 0).astype(np.uint8)
    y0, x0 = 7 - len(rows) // 2, 7 - len(rows[0]) // 2
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c == '#': a[y0 + j, x0 + i] = 1
    a = np.pad(a, 1); q = np.pad(a > 0, 1); a[(q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]) & (a == 0)] = 1; return a


# What one can pick up: health, ammunition, points
ITEMS = [token(s) for s in ('.##...##./####.####/#########/#########/.#######./..#####../...###.../....#....',
                            '....###../...###.../..###..../.######../....###../...###.../..###..../..##...../..#......',
                            '....#..../...###.../...###.../#########/.#######./..#####../..#####../.##...##./.#.....#.')]


def still():
    """The start screen: sky with moon and stars, the floor, and the panel."""
    pix = np.zeros((192, 256), np.uint8); att = np.zeros((24, 32), np.uint8)
    import city
    pix[0:40] = city.sky(); att[0:4, 1:30] = BLU; att[4, 1:30] = ROW3
    att[0:4, city.MOON >> 3:(city.MOON + 32 >> 3) + 1] = P(YEL, 0, 1)
    att[5:8, 1:30] = SKYLINE; att[8:15, 1:30] = STREET
    pix[FLOOR_Y:FLOOR_Y + FLOOR_H, 8:248] = floor(0)[:, 8:248]
    att[15:20, 1:30] = np.array(FLOOR_COL)[::8, None]
    att[5, 0] = att[5, 30:] = B; pix[40] = np.arange(256) % 8 == 3     # odd in every byte, see engine.asm
    # panel: score, health, ammunition, wave
    pix[161:191, 8:240] = 0
    for y in (162, 189): pix[y:y + 1, 12:236] = 1
    pix[162:190, 10:12] = 1; pix[162:190, 236:238] = 1
    for c, s in ((2, 'SCORE'), (9, 'HEALTH'), (17, 'AMMO'), (25, 'WAVE')): text(pix, 8 * c, 168, s)
    att[20:24, 1:30] = CYN; att[22, 2:8] = WHT | B; att[22, 9:16] = GRN | B; att[22, 17:24] = YEL | B; att[22, 25:29] = MAG | B
    return pix, att
