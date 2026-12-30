"""A gothic city street at night, drawn by code: 1 = ink.
sky()   40 x 256  still: the moon and the highest towers
far()   24 x 384  the skyline, half speed
near()  56 x 768  the street: seven houses and an alley
roofs() 24 x 768  what stands higher than the street's 56 lines; 0 = see through, 1 = black, 2 = ink"""
import math, random
import numpy as np
from art import text

W = 768
Y, X = np.mgrid[0:96, 0:W]
D50 = (X + Y) % 2 == 0
D25 = (X % 2 == 0) & (Y % 2 == 0)
D75 = ~D25
D12 = (X % 4 == (Y // 2 % 2) * 2) & (Y % 2 == 0)


class Pic:
    """Lines count from the top of the picture; the shades from the top of the houses."""
    def __init__(s, h, w, shade=0): s.a = np.zeros((h, w), np.uint8); s.h, s.w, s.o = h, w, shade
    def fill(s, x, y, w, h, p=1):
        x0, x1, y0, y1 = max(0, x), min(s.w, x + w), max(0, y), min(s.h, y + h)
        if x1 > x0 and y1 > y0: s.a[y0:y1, x0:x1] = p if np.isscalar(p) else p[y0 + s.o:y1 + s.o, x0:x1]
    def box(s, x, y, w, h, p=D50):                  # a raised stone: black edge, light from the upper left
        s.fill(x, y, w, h, 0); s.fill(x + 1, y + 1, w - 2, h - 2, p); s.fill(x + 1, y + 1, w - 2, 1); s.fill(x + 1, y + 1, 1, h - 2)
    def frame(s, x, y, w, h, v=1): s.fill(x, y, w, 1, v); s.fill(x, y + h - 1, w, 1, v); s.fill(x, y, 1, h, v); s.fill(x + w - 1, y, 1, h, v)
    def bricks(s, x, y, w, h, p=D50, bw=12, bh=5, seed=1):
        r_ = random.Random(seed); s.fill(x, y, w, h, 0)
        for r in range(0, h, bh):
            for c in range(-(r // bh % 2) * bw // 2, w, bw):
                x0, x1 = max(x, x + c), min(x + w, x + c + bw - 1)
                if x1 > x0:
                    v = r_.random(); q = p if v < .8 else D25 if v < .93 else D75
                    s.fill(x0, y + r, x1 - x0, min(bh - 1, h - r), q); s.fill(x0, y + r, x1 - x0, 1)
    def arch(s, x, y, w, h, grow=0):                # mask of a pointed arch
        m = np.zeros_like(s.a, bool); c = x + (w - 1) / 2; r = w * .95
        for yy in range(y - grow, min(s.h, y + h + grow)):
            t = y + w * .85 - yy                    # above the springing line
            half = w / 2 if t <= 0 else math.sqrt(max(0, r * r - t * t)) - (r - w / 2)
            if half + grow > .4 and (half > 0 or grow): m[yy, max(0, math.ceil(c - half - grow)):max(0, math.floor(c + half + grow)) + 1] = half > -1
        return m
    def gothic(s, x, y, w, h, kind='lit'):          # pointed window with tracery
        s.a[s.arch(x, y, w, h, 3)] = 0; s.a[s.arch(x, y, w, h, 2)] = 1; m = s.arch(x, y, w, h, 0); s.a[m] = 0
        p = {'lit': 1, 'dim': D25[s.o:s.o + s.h, :s.w], 'half': D50[s.o:s.o + s.h, :s.w]}[kind]; s.a[m] = (p if np.isscalar(p) else p[m])
        s.a[y:y + h, x + w // 2][m[y:y + h, x + w // 2]] = 0
        for k in range(y + w, y + h, 7): s.fill(x, k, w, 1, 0)
        s.fill(x - 3, y + h, w + 6, 1, 0); s.fill(x - 3, y + h + 1, w + 6, 2); s.fill(x - 3, y + h + 3, w + 6, 1, 0)
    def window(s, x, y, w, h, kind):
        s.fill(x - 3, y - 3, w + 6, h + 7, 0); s.frame(x - 2, y - 2, w + 4, h + 4); s.fill(x - 3, y + h + 1, w + 6, 2)
        if kind == 'lit':
            s.fill(x, y, w, h); s.fill(x + w // 2, y, 1, h, 0); s.fill(x, y + h // 3, w, 1, 0)
            for k in range(h): s.fill(x, y + k, max(0, 4 - k // 3), 1, D50); s.fill(x + w - max(0, 4 - k // 3), y + k, 9 if 0 else max(0, 4 - k // 3), 1, D50)
        elif kind == 'blind':
            s.fill(x, y, w, h, 0)
            for k in range(0, h, 3): s.fill(x, y + k, w, 2)
        else:
            s.fill(x, y, w, h, D25); d = (X - Y) % 12; s.fill(x, y, w, h, (d < 3) | D25 & (d < 8)); s.fill(x + w // 2, y, 1, h, 0); s.fill(x, y + h // 2, w, 1, 0)
    def sign(s, x, y, t, scale=2, step=8, pad=4, inv=True):
        w = len(t) * step * scale + pad * 2 - (step - 7) * scale; h = 7 * scale + 5; b = np.zeros((h, w), np.uint8); text(b, pad, 2, t, scale, step)
        s.fill(x - 1, y - 1, w + 2, h + 2, 0); s.a[y:y + h, x:x + w] = 1 - b if inv else b
        if not inv: s.frame(x, y, w, h)
        return w
    def cornice(s, x, w, y=0):
        s.fill(x, y, w, 8, 0); s.fill(x, y, w, 2)
        for k in range(x + 1, x + w - 3, 6): s.fill(k, y + 3, 4, 2); s.fill(k + 1, y + 5, 2, 1)
        s.fill(x, y + 6, w, 1, D50)
    def lamp(s, x, y=8):
        s.fill(x - 2, y + 6, 5, s.h - y - 6, 0); s.fill(x - 1, y + 7, 1, s.h - y - 7); s.fill(x, y + 7, 2, s.h - y - 7, D50); s.fill(x - 6, y - 1, 13, 9, 0)
        s.fill(x - 4, y + 1, 9, 5); s.fill(x - 2, y, 5, 1); s.fill(x - 5, y + 6, 11, 1); s.fill(x, y + 1, 1, 5, 0); s.fill(x - 4, s.h - 4, 9, 4, 0); s.fill(x - 3, s.h - 3, 7, 3)


def near():
    s = Pic(56, W)
    # 0: a gothic bank, 112
    for r in range(0, 56, 8):
        for c in range(-(r // 8 % 2) * 8, 112, 16): s.box(max(0, c), r, min(16, 112 - c, 16 + c if c < 0 else 16), 8, D50 if (r // 8 * 5 + c // 16 * 3) % 4 else D25)
    s.fill(0, 0, 112, 7, 0); s.fill(0, 0, 112, 2); s.fill(0, 3, 112, 2, D50); s.fill(0, 6, 112, 1)
    for k, t in ((10, 'half'), (88, 'lit')): s.gothic(k, 13, 13, 28, t)
    s.a[s.arch(37, 10, 38, 50, 3)] = 0; s.a[s.arch(37, 10, 38, 50, 2)] = 1; s.a[s.arch(39, 13, 34, 50)] = 0; m = s.arch(41, 16, 30, 50); s.a[m] = D50[:56, :W][m]
    s.a[s.arch(44, 20, 24, 50)] = 0; s.fill(46, 32, 9, 24, D75); s.fill(57, 32, 9, 24, D75); s.fill(53, 42, 2, 3); s.fill(57, 42, 2, 3); s.fill(46, 32, 20, 1); m = s.arch(46, 21, 20, 9); s.a[m] = 1; s.fill(55, 20, 2, 36, 0)
    for k in (34, 77): s.fill(k - 1, 12, 6, 44, 0); s.fill(k, 12, 1, 44); s.fill(k + 1, 12, 3, 44, D50); s.fill(k - 1, 12, 6, 2)
    s.fill(28, 51, 56, 5, 0); s.fill(30, 52, 52, 1); s.fill(30, 53, 52, 1, D50); s.fill(28, 54, 56, 2)
    # 1: brick tenement, pawn shop, fire escape, 112
    x = 112; s.bricks(x, 0, 112, 56, seed=2); s.cornice(x, 112)
    for k, t in ((8, 'blind'), (32, 'lit'), (92, 'glass')): s.window(x + k, 11, 13, 14, t)
    s.sign(x + 5, 29, 'PAWN', 1, 9, 5); s.fill(x + 3, 41, 46, 15, 0); s.frame(x + 4, 41, 44, 14); s.fill(x + 6, 43, 40, 10, D25)
    for k, h in ((9, 6), (16, 8), (23, 5), (30, 8), (38, 6)): s.fill(x + k, 53 - h, 5, h); s.fill(x + k + 1, 54 - h, 3, h - 3, 0)
    s.fill(x + 54, 26, 20, 30, 0); s.box(x + 55, 27, 18, 29, D50); s.box(x + 58, 31, 12, 10, D25); s.box(x + 58, 43, 12, 12, D25); s.fill(x + 68, 41, 2, 3)
    s.window(x + 58, 9, 10, 12, 'lit')
    for y in (22, 40):                              # fire escape
        s.fill(x + 78, y - 9, 34, 11, 0) if y > 30 else None
        s.fill(x + 78, y, 34, 1, 0); s.fill(x + 78, y + 1, 34, 2); s.fill(x + 78, y + 3, 34, 1, 0); s.fill(x + 78, y - 8, 34, 1)
        for k in range(79, 112, 4): s.fill(x + k, y - 8, 1, 9)
    for k in range(26, 40): c = x + 82 + (k - 26) * 2; s.fill(c - 1, k, 8, 1, 0); s.fill(c, k, 2, 1); s.fill(c + 4, k, 2, 1); s.fill(c + 2, k, 2, 1, k % 3 == 0 and 1 or 0)
    s.box(x + 80, 44, 12, 12, D25); s.box(x + 95, 46, 14, 10, D75)
    # 2: hotel, 112
    x = 224; s.fill(x, 0, 112, 56, 0)
    for k in range(0, 112, 8): s.fill(x + k, 0, 7, 56, D75 if k // 8 % 2 else D50); s.fill(x + k, 0, 1, 56)
    s.fill(x, 0, 112, 3, 0); s.fill(x, 0, 112, 2)
    for k, t in ((7, 'glass'), (91, 'blind')): s.window(x + k, 9, 14, 17, t); s.window(x + k, 36, 14, 14, 'lit' if t == 'glass' else 'glass')
    s.sign(x + 27, 5, 'HOTEL', 1, 11, 4, False); s.fill(x + 24, 20, 64, 36, 0)
    for k in range(12):
        s.fill(x + 26 - k // 3, 20 + k, 60 + k // 3 * 2, 1, ((X - x - 26) // 6 % 2 == 0) | (k in (0, 11)))
    for q in range(x + 24, x + 89, 6): s.fill(q, 32, 4, 2)
    s.fill(x + 30, 36, 52, 20, 0); s.frame(x + 30, 35, 52, 21)
    for k in (33, 58): s.fill(x + k, 38, 21, 18, D75); s.fill(x + k + 4, 41, 13, 10, 0); s.fill(x + k + 5, 42, 11, 8, D50)
    s.fill(x + 53, 46, 1, 5); s.fill(x + 58, 46, 1, 5); s.lamp(x + 20, 22); s.lamp(x + 92, 22)
    # 3: alley, 64: fence, bins, a lit back door
    x = 336; s.fill(x, 0, 64, 56, 0); s.fill(x, 0, 64, 56, D12)
    s.bricks(x, 0, 14, 56, D25, seed=5); s.bricks(x + 50, 0, 14, 56, D25, seed=6); s.fill(x + 13, 0, 2, 56, 0); s.fill(x + 49, 0, 2, 56, 0)
    s.box(x + 22, 4, 20, 30, D25); s.window(x + 27, 9, 10, 12, 'lit')
    for r in range(18, 56):
        for c in range(x + 15, x + 49):
            if (c + r) % 8 == 0 or (c - r) % 8 == 0: s.a[r, c] = 1; s.a[r, c + 1] = 0
    s.fill(x + 15, 16, 34, 1, 0); s.fill(x + 15, 17, 34, 2); s.fill(x + 31, 17, 1, 39, 0); s.fill(x + 32, 17, 2, 39)
    for c, h in ((18, 17), (38, 14)):
        s.fill(x + c - 1, 56 - h - 4, 15, h + 4, 0); s.fill(x + c, 56 - h, 13, h, D50); s.fill(x + c - 1, 54 - h, 15, 2); s.fill(x + c + 4, 52 - h, 5, 1)
        for k in range(2, 13, 3): s.fill(x + c + k, 57 - h, 1, h - 2)
    # 4: picture house, 112
    x = 400; s.fill(x, 0, 112, 56, D25)
    for k in range(0, 112, 16): s.fill(x + k, 0, 1, 24, 0); s.fill(x + k + 1, 0, 2, 24); s.fill(x + k + 8, 0, 1, 24, 0)
    s.fill(x, 0, 112, 2); s.fill(x, 2, 112, 1, 0)
    s.fill(x + 4, 6, 104, 23, 0); s.frame(x + 5, 7, 102, 21); s.sign(x + 21, 9, 'CINE', 2, 9, 1, False); s.frame(x + 21, 9, 71, 19, 0)
    for k in range(x + 7, x + 106, 4): s.fill(k, 8, 2, 1, 0); s.fill(k, 26, 2, 1, 0)
    for k in range(10, 26, 4): s.fill(x + 8, k, 10, 2); s.fill(x + 94, k, 10, 2)
    s.fill(x, 30, 112, 26, 0); s.fill(x + 2, 30, 108, 1, D50)
    for k in (4, 88):                               # posters
        s.fill(x + k, 33, 20, 23); s.fill(x + k + 2, 35, 16, 14, D50); s.a[41:47, x + k + 6:x + k + 14] = 0; s.fill(x + k + 7, 37, 6, 5); s.fill(x + k + 5, 43, 10, 6); s.fill(x + k + 3, 51, 14, 1, 0); s.fill(x + k + 5, 53, 10, 1, 0)
    for k in range(28, 84, 14): s.fill(x + k, 33, 13, 23, D50); s.fill(x + k, 33, 13, 1); s.fill(x + k, 33, 1, 23); s.fill(x + k + 3, 36, 8, 13, 0); s.fill(x + k + 4, 37, 6, 11, D75); s.fill(x + k + 10, 45, 1, 5)
    # 5: corner bar, 112
    x = 512; s.bricks(x, 0, 112, 56, D25, 10, 4, seed=8); s.cornice(x, 112)
    s.sign(x + 8, 11, 'BAR', 2, 9, 5, False); s.fill(x + 66, 10, 40, 19, 0); s.window(x + 70, 12, 13, 13, 'lit'); s.window(x + 90, 12, 13, 13, 'blind')
    s.fill(x + 5, 32, 62, 24, 0); s.frame(x + 6, 33, 60, 18); s.fill(x + 8, 35, 56, 14, D25); r_ = random.Random(3)
    for k in range(10, 62, 5): h = r_.randrange(6, 11); s.fill(x + k, 49 - h, 3, h, 1 if k % 3 else D50); s.fill(x + k + 1, 47 - h, 1, 2)
    s.box(x + 5, 51, 62, 5, D50); s.fill(x + 72, 31, 24, 25, 0); s.box(x + 74, 33, 20, 23, D75); s.fill(x + 78, 36, 12, 10, 0); s.fill(x + 79, 37, 10, 8, D50); s.fill(x + 91, 45, 2, 4, 0); s.lamp(x + 104, 26)
    # 6: warehouse, 144
    x = 624
    for r in range(0, 56, 14):
        for c in range(0, 144, 24): s.box(x + c, r, 24, 14, D25 if (r // 14 + c // 24) % 2 else D50); s.fill(x + c + 4, r + 4, 2, 2, 0); s.fill(x + c + 18, r + 9, 2, 2, 0)
    s.fill(x, 0, 144, 2); s.fill(x + 10, 9, 90, 47, 0); s.frame(x + 11, 10, 88, 46)
    for k in range(13, 56, 4): s.fill(x + 13, k, 84, 1); s.fill(x + 13, k + 1, 84, 1, D50); s.fill(x + 13, k + 2, 84, 1, D25)
    g = np.zeros((36, 84), np.uint8); text(g, 8, 2, 'RUN', 3, 8); m = np.zeros_like(g)
    for dy in range(-2, 3):
        for dx in range(-2, 3): m |= np.roll(np.roll(g, dy, 0), dx, 1)
    q = s.a[18:54, x + 13:x + 97]; q[m > 0] = 0; q[g > 0] = 1
    s.gothic(x + 112, 10, 15, 20, 'half'); s.box(x + 107, 38, 14, 18, D75); s.box(x + 123, 34, 16, 22, D50); s.fill(x + 126, 38, 10, 1, 0); s.fill(x + 126, 41, 10, 1, 0)
    # the fighters stand before this wall: half the light in the grey areas, so that they come out
    p = np.pad(s.a, 1); alone = (s.a > 0) & (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] == 0); s.a[alone & (Y[:56] % 2 == 1)] = 0
    return s.a


def roofs():
    """Boxes of 16 pixels whose first six stay empty at the left, so that no shift adds a column."""
    s = Pic(24, W, 40); t = np.zeros((24, W), bool)                   # t: solid
    def solid(x, y, w, h=99): t[max(1, y):min(24, y + h), x:x + w] = True
    def spire(x):                                   # 10 wide
        for y in range(3, 24):
            h = min(4.5, (y - 2) * .32); c = x + 10.5; a, b = math.ceil(c - h - 1), math.floor(c + h + 1); solid(a, y, b - a + 1, 1); s.fill(a + 1, y, b - a - 1, 1, D50); s.fill(a + 1, y, max(1, (b - a) // 3), 1)
        solid(x + 10, 1, 1, 3); s.fill(x + 10, 1, 1, 3); solid(x + 9, 2, 3, 1); s.fill(x + 9, 2, 3, 1)
        s.fill(x + 7, 17, 8, 1, 0); s.fill(x + 7, 18, 8, 1)
    def gable(x):                                   # 42 wide, a rose window
        for y in range(2, 24):
            h = min(20.5, (y - 1) * .95 + 1); c = x + 26.5; a, b = math.ceil(c - h), math.floor(c + h); solid(a, y, b - a + 1, 1); s.fill(a + 1, y, b - a - 1, 1, D50); s.fill(a + 1, y, 3, 1); s.fill(b - 2, y, 2, 1)
            if y < 21: s.fill(a + 4, y, 1, 1, 0); s.fill(b - 4, y, 1, 1, 0)
        d = np.hypot(np.mgrid[0:24, 0:W][0] - 15.5, np.mgrid[0:24, 0:W][1] - x - 26.5); s.a[d < 7.5] = 0; s.a[d < 6.6] = 1; s.a[d < 5.6] = 0
        ang = np.arctan2(np.mgrid[0:24, 0:W][0] - 15.5, np.mgrid[0:24, 0:W][1] - x - 26.5); s.a[(d < 5.6) & (np.cos(ang * 4) > -.2)] = 1; s.a[d < 1.5] = 0
    def tank(x):                                    # water tower, 26 wide
        c = x + 18.5
        for y in range(1, 24):
            h = 1 + (y - 1) * 2 if y < 7 else 12.5
            if y < 17: a, b = math.ceil(c - h), math.floor(c + h); solid(a, y, b - a + 1, 1); s.fill(a + 1, y, b - a - 1, 1, D50 if y >= 7 else 1); 
            if 7 <= y < 17: s.fill(a + 1, y, 4, 1); s.fill(b - 4, y, 4, 1, D25)
        for y in (7, 11, 16): s.fill(x + 7, y, 24, 1, 0)
        for k in (8, 17, 26): solid(x + k - 1, 17, 5); s.fill(x + k, 17, 2, 7)
        solid(x + 7, 19, 24, 3); s.fill(x + 7, 20, 24, 1)
    def chimney(x):                                 # 10 wide
        solid(x + 6, 7, 10); s.fill(x + 7, 8, 8, 2); s.fill(x + 8, 11, 6, 13, D50); s.fill(x + 8, 11, 2, 13)
        solid(x + 8, 3, 3, 4); s.fill(x + 9, 4, 1, 3); solid(x + 12, 5, 3, 2); s.fill(x + 13, 5, 1, 2)
        for y in (14, 18, 22): s.fill(x + 8, y, 6, 1, 0)
    def block(x, n):                                # upper floors, 16n - 6 wide
        w = 16 * n - 6; x += 6; solid(x, 2, w); s.fill(x + 1, 3, w - 2, 21, D25); s.fill(x + 1, 3, w - 2, 2); s.fill(x + 1, 5, w - 2, 1, 0); s.fill(x + 1, 3, 1, 21)
        for k in range(4, w - 8, 8):
            for y in (8, 16): s.fill(x + k, y - 1, 6, 7, 0); s.fill(x + k + 1, y, 4, 5, 1 if (k // 8 * 3 + y // 8) % 4 else D50); s.fill(x + k + 1, y + 2, 4, 1, 0)
    def crown(x):                                   # stepped deco crown, 42 wide
        for y0, h in ((18, 21), (12, 15), (6, 9), (2, 3)):
            c = x + 27; solid(c - h, y0, 2 * h); s.fill(c - h + 1, y0 + 1, 2 * h - 2, 23 - y0, D50); s.fill(c - h + 1, y0 + 1, 2 * h - 2, 1); s.fill(c - h + 1, y0 + 1, 1, 23 - y0)
            s.fill(c + h, y0, 1, 0)
        for k in (-7, -2, 3): s.fill(x + 27 + k, 9, 4, 15, 0); s.fill(x + 28 + k, 10, 2, 14)
    gable(32); tank(176); block(304, 2); crown(448); tank(608)
    r = np.where(t, 1 + s.a, 0).astype(np.uint8); r[0] = 0
    return r


def tower(s, x, w, top, seed, body, spire=0):
    """A distant tower with lit windows, its left edge in the light of the moon."""
    r = random.Random(seed); s.fill(x - 1, top, w + 2, 99, 0); s.fill(x, top, w, 99, body); s.fill(x, top, w, 1); s.fill(x, top, 1, 99)
    for y in range(top + 3, s.h, 4):
        for c in range(x + 3, x + w - 2, 4):
            if r.random() < .55: s.fill(c - 1, y - 1, 4, 4, 0); s.fill(c, y, 2, 2)
    if spire:
        c = x + w // 2
        for k in range(spire): h = k * w // 2 // spire; s.fill(c - h - 1, top - spire + k, 2 * h + 3, 1, 0); s.fill(c - h, top - spire + k, 2 * h + 1, 1, body); s.fill(c - h, top - spire + k, 1, 1)
        s.fill(c, top - spire - 2, 1, 3)


def far():
    s = Pic(24, 256, 0)
    B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
    s.a[:] = B4[Y[:24, :256] % 4, (X[:24, :256] + Y[:24, :256] // 4 * 2) % 4] * 24 < Y[:24, :256] * 2.4 - 6     # haze, thicker towards the ground
    for i, (x, w, top, sp) in enumerate(((0, 22, 9, 0), (24, 14, 12, 7), (40, 30, 14, 0), (66, 16, 7, 0), (84, 26, 11, 0), (112, 12, 10, 6), (126, 34, 13, 0), (158, 18, 5, 0), (178, 24, 12, 8),
                                         (204, 30, 15, 0), (236, 18, 10, 6))):
        tower(s, x, w, top, i, D25 if i % 3 else D12, sp)
    s.a[0] = np.arange(256) % 8 == 3                # one dot a byte in every shift: the beam is found by it
    s.a[1] = 0
    return s.a


MOON = 126                                          # left edge of the moon's box of 33 pixels; its cells are yellow
HAZE = tuple(v ^ 255 for v in (0x11, 0, 0x55, 0xFF, 0x55, 0xFF, 0x55, 0))     # black on blue paper; every second line looks the same when it moves


def sky():
    """A ring of 256 pixels, 32 lines: the engine rolls it on the screen itself, through the hidden
    columns 30, 31 and 0. Eight pixels each side of the moon stay empty for the edges of its colour
    cells. Below it 8 lines of haze that repeat every 8 pixels, an even number of ones in every byte."""
    s = Pic(40, 256, 0); r = random.Random(9); a = s.a
    def lone(x, w): return MOON - 8 <= x + w and x <= MOON + 41
    for _ in range(46):
        x, y = r.randrange(256), r.randrange(0, 26)
        if not lone(x - 2, 4): a[y, x] = 1
    yy, xx = np.mgrid[0:40, 0:256]; cx, cy, R = MOON + 16, 15.5, 15.6
    d = np.hypot(yy - cy, xx - cx); a[d < R] = 1
    for x, y, q in ((-6, 9, 4.5), (6, 6, 3), (8, 17, 4), (0, 14, 2)):
        e = np.hypot(yy - y, xx - cx - x); m = (e < q) & (d < R - 1); a[m] = ((xx + yy) % 2 == 0)[m]; m &= e < q - 2; a[m] = ((xx % 2 == 0) & (yy % 2 == 0))[m]
    disc = d < R                                    # a cathedral stands before the moon
    for x, top, w in ((-7, 17, 5), (5, 14, 5), (-3, 23, 9)):
        q = np.zeros((40, 256), bool); q[top:32, cx + x:cx + x + w] = True
        if w == 5:
            for k in range(6): q[top - 6 + k, cx + x + 2 - (k + 1) // 3:cx + x + 3 + (k + 1) // 3] = True
        a[q & disc] = 0
        if w == 5:
            for k in range(top + 3, 31, 5): a[k:k + 2, cx + x + 2] = 1
    e = np.hypot(yy - 27, xx - cx - 1.5); a[(e < 2.6) & (e > 1)] = 1
    bat = ['#.........#', '###.#.#.###', '.#########.', '..#######..', '...#.#.#...', '.....#.....']
    for bx, by in ((cx - 13, 14), (MOON - 32, 5), (MOON + 47, 11)):
        for j, l in enumerate(bat):
            for i, ch in enumerate(l):
                if ch == '#': a[by + j, bx + i] = 0 if disc[by + j, bx + i] else 1
    for x, w, top, sd, sp in ((2, 14, 20, 8, 0), (18, 18, 12, 1, 9), (38, 24, 19, 2, 0), (64, 14, 10, 3, 8), (80, 26, 21, 4, 0), (176, 16, 17, 5, 0), (194, 18, 11, 6, 9), (214, 20, 19, 7, 0), (236, 14, 13, 9, 8)):
        assert not lone(x, w); tower(s, x, w, top, sd, D25, sp)
    for y in range(24, 32):                         # mist over the feet of the towers
        for x in range(256):
            if not lone(x - 1, 2) and r.random() < (y - 23) / 9: a[y, x] = 0 if (x + y) % 2 else (r.random() < .3)
    for y in range(8): a[32 + y] = np.tile(np.unpackbits(np.array([HAZE[y]], np.uint8)), 32)
    return a
