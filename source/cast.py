"""The cast: which poses there are, cut into pieces that several poses and fighters share.

The camera follows the hero, so he is always at the same place of the screen, at a byte boundary:
one picture of each pose and side is enough. Everybody else goes by in steps of two pixels."""
import os
import numpy as np
import art, blitc, fighters

BITS = lambda a: np.packbits(a.astype(np.uint8), axis=-1)
ALL, HALF = (0, 2, 4, 6), (0, 4)
WALK = [('walk%d' % k, 'stand', 'walk%d' % (2 * k), ALL) for k in range(4)]
HERO = [(n, u, l, (0,)) for n, u, l, _ in WALK] + [(n, u, l, (0,)) for n, u, l in (
    ('jab', 'jab', 'cross'), ('cross', 'cross', 'cross'), ('kick', 'kick', 'kick'), ('upper', 'upper', 'cross'), ('duck', 'duck', 'duck'),
    ('sweep', 'sweep', 'sweep'), ('hit', 'hit', 'walk0'), ('jump', 'stand', 'jump'), ('fly', 'fly', 'fly'), ('fall', 'fall', 'fall'), ('lie', 'lie', 'lie'))]
THUG = WALK + [('wind', 'wind', 'walk0', HALF), ('punch', 'cross', 'cross', HALF), ('hit', 'hit', 'walk0', HALF), ('guard', 'guard', 'walk0', HALF), ('fall', 'fall', 'fall', HALF), ('lie', 'lie', 'lie', ALL)]
NINJA = WALK + [('wind', 'wind', 'walk0', HALF), ('punch', 'cross', 'cross', HALF), ('hit', 'hit', 'walk0', HALF), ('guard', 'guard', 'walk0', HALF)]        # beaten, he is gone in a puff of smoke
pieces, index = [], {}

CUT = {'duck': 43, 'sweep': 44, 'kick': None, 'fly': None, 'fall': None, 'lie': None}      # line between upper and lower piece


N = 26                                             # a jump and a fall, line by line; all heights are even
JUMP = [2 * round(13 * (1 - ((i - N / 2) / (N / 2)) ** 2)) for i in range(N)]
FALL = [2 * max(0, round(10 * (1 - ((i - 7) / 10.5) ** 2))) for i in range(18)]
DEPTHS = range(0, 15, 2)


PACKED = os.environ.get('PACKED', 'lie,drone,blast,item,guard').replace(',', ' ').split()   # what is stored as data: half the memory, 1.7 times the time


def heights(name):
    """How far above the ground line a piece is ever drawn: depth less height; None: anywhere."""
    w = name.split()
    if 'flash' in name: return None
    if w[0] == 'drone': return [6 - z for z in range(22, 54, 2)]
    if w[0][:4] == 'item': return [-z for z in range(0, 10)]
    if w[0] == 'blast': return [6 - z for z in range(22, 54, 2)] + list(DEPTHS)
    z = {0}
    if w[1] in ('jump', 'fly', 'aim') or w[0] == 'hero' and w[1] == 'stand': z |= set(JUMP)
    if w[1] == 'fall': z |= set(FALL)
    return [y - v for y in DEPTHS for v in z]


def add(A, y0, name):
    """A is a picture, 8 pixels a byte, whose first column is the leftmost one; empty columns are cut off."""
    c = np.flatnonzero(A.any(0)); l, h = c[0] // 8, c[-1] // 8 + 1; A = A[:, l * 8:h * 8].copy()
    so, ink = BITS(A > 0), BITS(A == 2); at = heights(name)
    thirds = set(range(0, 34, 2)) if at is None else {third - (65 + y0 + v) for v in at for third in (64, 128)} & set(range(1, len(A)))
    if any(w in name for w in PACKED): code = A.tobytes(); t = 0; marks = None                          # data: see pack.py
    else: code, t, marks = blitc.compile_masked([[(int(so[y, i]), int(ink[y, i])) for i in range(h - l)] for y in range(len(A))], 0, thirds)
    assert len(A) <= 33
    k = (code, y0, h, marks is None)
    if k not in index: index[k] = len(pieces); pieces.append(dict(code=code, t=t, marks=marks, thirds=thirds, so=so, ink=ink, dy=int(y0), pen=int(h), w=int(h - l), h=len(A), A=A, name=name))
    return index[k]


def piece(who, pose, part, face, shift):
    up, low = fighters.parts(pose); cut = CUT.get(pose, 35)
    if cut is None: a = fighters.fighter(pose, who, up if part == 'up' else low)
    else:                                           # both pieces of the whole figure: they meet, but do not overlap
        a = fighters.fighter(pose, who if part == 'up' else 'hero').copy()
        if part == 'up': a[cut:] = 0
        else:                                       # a knee may be higher than that: what of it the trunk does not cover
            a[:cut] = 0
            if pose[:4] in ('walk', 'jump'):
                leg = fighters.fighter(pose, 'hero', ('fleg',)); keep = (leg > 0) & (fighters.fighter('stand', 'hero') == 0); keep[:cut - 8] = keep[cut:] = False; a[keep] = leg[keep]
    if face: a = a[:, ::-1]
    r = np.flatnonzero(a.any(1)); y0 = r[0]; a = a[y0:r[-1] + 1]
    if len(a) > 33: a = a[len(a) - 33:]; y0 += r[-1] + 1 - y0 - 33
    A = np.zeros((len(a), 80), np.uint8); A[:, shift + face:shift + face + 64 - face] = a[:, :64 - face]     # the mirror keeps the anchor between two bytes
    return add(A, y0, '%s %s %s %d %d' % (who if part == 'up' else 'both', pose, part, face, shift))


def hero():
    """For each pose, right and left: the lower and the upper piece."""
    return [piece('hero', p, part, f, 0) for _, up, low, _ in HERO for f in (0, 1) for p, part in ((low, 'low'), (up, 'up'))]


def foe(who, poses):
    """For each pose, both faces and x mod 8 = 0, 2, 4, 6: the lower and the upper piece."""
    out = []
    for _, up, low, shifts in poses:
        for f in (0, 1):
            for s in ALL:
                s = max(v for v in shifts if v <= s); out += [piece(who, low, 'low', f, s), piece(who, up, 'up', f, s)]
    return out


def thing(name, a, y, shifts):
    """Something without a face, its middle at the anchor, its first line at y of the fighters' picture."""
    out = []
    for s in shifts:
        A = np.zeros((len(a), 80), np.uint8); x = 32 - (a.shape[1] + 1) // 2 + s; A[:, x:x + a.shape[1]] = a
        out.append(add(A, y, '%s %d' % (name, s)))
    assert out == list(range(out[0], out[0] + len(out))); return out[0]


def extra(name, a):
    """A piece on its own, from column 0: the flashes."""
    r = np.flatnonzero(a.any(1)); w = -(-a.shape[1] // 8) * 8; A = np.zeros((r[-1] + 1 - r[0], w), np.uint8); A[:, :a.shape[1]] = a[r[0]:r[-1] + 1]; return add(A, 0, name)


def flash(big):
    h, w = (21, 24) if big else (15, 16); y, x = np.mgrid[0:h, 0:w]; dy, dx = y - h // 2, x - w // 2 + .5; d = np.hypot(dx, dy); an = np.arctan2(dy, dx)
    r = (h // 2 - 1) * (.45 + .55 * np.abs(np.cos(an * (4 if big else 3) + .4)) ** 3); m = d < r
    a = np.zeros((h, w), np.uint8); a[fighters.ring(m)] = 1; a[m] = 2; a[d < h * .12] = 1; return a


if __name__ == '__main__':
    import collections
    OV = 11 + 32; h = hero(); n1 = len(pieces); aim = [piece('hero', 'aim', 'up', f, 0) for f in (0, 1)]; t = foe('thug', THUG); n2 = len(pieces); n = foe('ninja', NINJA); n3 = len(pieces)
    d = [thing('drone', art.drone(f), 36, ALL) for f in (0, 1)]; n4 = len(pieces); b = [thing('blast', art.blast(f), 30, HALF) for f in range(4)]; extra('f', flash(0)); extra('F', flash(1))
    for nm, a, z in (('hero', 0, n1), ('thug+aim', n1, n2), ('ninja', n2, n3), ('drone', n3, n4), ('blast, flash', n4, len(pieces))):
        q = pieces[a:z]; print('%-12s %3d pieces %6d bytes, avg %d T, max %d' % (nm, len(q), sum(len(p['code']) + OV for p in q), sum(p['t'] for p in q) / len(q), max(p['t'] for p in q)))
    print(len(pieces), 'pieces', sum(len(p['code']) + OV for p in pieces), 'bytes')
