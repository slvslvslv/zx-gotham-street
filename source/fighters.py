"""The fighters, posed on a skeleton and drawn at the Spectrum's resolution.

Every pose is a 64 x 56 picture: 0 see through, 1 black, 2 ink. It faces right, its anchor is
the middle of the body at x = 32 and the soles stand on line 54."""
import math
import numpy as np

W, H, S = 64, 56, 4
YY, XX = np.mgrid[0:H, 0:W]
CHK = (XX + YY) % 2 == 0
DOT = CHK & (YY % 2 == 0)


def blob(segs):
    """Tapered limbs, sampled finely. segs: (p, q, radius at p, radius at q)."""
    y, x = (np.mgrid[0:H * S, 0:W * S] + .5) / S; m = np.zeros((H * S, W * S), bool)
    for p, q, r0, r1 in segs:
        dx, dy = q[0] - p[0], q[1] - p[1]; n = dx * dx + dy * dy or 1e-9
        t = np.clip(((x - p[0]) * dx + (y - p[1]) * dy) / n, 0, 1)
        m |= np.hypot(x - p[0] - t * dx, y - p[1] - t * dy) <= r0 + (r1 - r0) * t
    return m.reshape(H, S, W, S).mean((1, 3)) >= .5


def ring(m):
    p = np.pad(m, 1); return (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~m


def two(a, b, l0, l1, side):
    """The joint between a and b: a knee or an elbow, bent to the given side."""
    dx, dy = b[0] - a[0], b[1] - a[1]; d = min(math.hypot(dx, dy), l0 + l1 - .01) or .01
    u = (l0 * l0 - l1 * l1 + d * d) / (2 * d); h = math.sqrt(max(0, l0 * l0 - u * u)); ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    return a[0] + ux * u - uy * h * side, a[1] + uy * u + ux * h * side


# A pose: hip, chest (from the hip), head (from the chest); front and rear foot (absolute), toe angle and the
# side the knee bends to; front and rear hand (from the chest) and the side the elbow bends to.
def P(hip=(31, 34), chest=(1.5, -11.5), head=(2.5, -8.2), ff=(40, 53), rf=(23, 53), fh=(12, -3), rh=(9, 1), ft=0, rt=0, fk=-1, rk=-1, fe=1, re=1, tilt=0):
    return dict(hip=hip, chest=chest, head=head, ff=ff, rf=rf, fh=fh, rh=rh, ft=ft, rt=rt, fk=fk, rk=rk, fe=fe, re=re, tilt=tilt)


def walk(k):
    """One step in eight pictures: the legs look alike, so two steps are the same eight again."""
    t = k / 8; a = 8.5 - 17 * t; lift = math.sin(math.pi * t) * 5
    return P(hip=(31, 34), ff=(32 + a, 53), rf=(32 - a, 53 - lift), rt=.5 * math.sin(math.pi * t) + .15, ft=0)


POSES = {
    'stand': P(),
    'jab': P(fh=(21, -2.5), rh=(8, 2), chest=(3, -11.2), hip=(32, 34), ff=(42, 53), rf=(23, 53), rt=.3),
    'cross': P(rh=(21, -3.5), fh=(7, 4), chest=(5, -10.8), hip=(33, 34), ff=(43, 53), rf=(22, 52.5), rt=.7),
    'kick0': P(hip=(30, 33.5), chest=(-1.5, -11.5), ff=(38, 40), rf=(28, 53), ft=.4, fh=(10, 1), rh=(8, 3)),
    'kick': P(hip=(30, 33), chest=(-6.5, -9.5), head=(0, -8.4), ff=(52, 19), rf=(28, 53), ft=-1.2, fh=(8, 6), rh=(-7, 7), re=-1),
    'duck': P(hip=(30, 41), chest=(4, -10.5), head=(4, -7), ff=(41, 53), rf=(22, 53), fh=(9, 2), rh=(8, 4)),
    'upper': P(hip=(33, 33), chest=(1.5, -12), head=(-1.5, -8), ff=(38, 53), rf=(27, 52), rt=.6, fh=(9, -17), rh=(3, 9), fe=1),
    'sweep': P(hip=(26, 43), chest=(-2, -10.5), head=(3, -7.5), ff=(54, 52), rf=(24, 53), ft=-.5, fh=(11, 3), rh=(-6, 9), rk=-1, re=-1),
    'jump': P(hip=(31, 32), chest=(2, -11.5), ff=(38, 44), rf=(27, 47), ft=.5, rt=.8, fh=(11, -1), rh=(8, 2)),
    'fly': P(hip=(28, 30), chest=(-3.5, -11), head=(2, -8.2), ff=(54, 36), rf=(33, 40), ft=-.6, rt=1.2, fh=(9, 5), rh=(-6, 6), re=-1),
    'aim': P(fh=(17, -3), rh=(15, -1.5), chest=(1, -11.6), head=(2.5, -8.2)),
    'wind': P(chest=(-1, -11.5), rh=(-9, 1), fh=(10, 0), re=1, rt=.2),
    'guard': P(chest=(-.5, -11.2), head=(1.5, -7.6), fh=(8.5, -8), rh=(6, -6.5), fe=1, re=1),
    'hit': P(hip=(32, 34), chest=(-5, -10.5), head=(-4.5, -6.5), ff=(40, 53), rf=(25, 53), fh=(10, 3), rh=(6, 8), tilt=-.5),
    'low': P(hip=(28, 35), chest=(5, -9.5), head=(6, -4.5), ff=(37, 53), rf=(24, 53), fh=(3, 9), rh=(1, 9), tilt=.5),
    'fall': P(hip=(32, 38), chest=(-11, -5), head=(-8, -1), ff=(52, 30), rf=(48, 40), ft=-1, rt=-.6, fh=(1, -13), rh=(-6, 8), tilt=-1.2),
    'lie': P(hip=(32, 49.5), chest=(-12, 0), head=(-8, .3), ff=(55, 51), rf=(49, 47), ft=-1.3, rt=0, fh=(9, 1.5), rh=(-2, 3), tilt=-1.5),
}
for k in range(8): POSES['walk%d' % k] = walk(k)


UPPER = {'kick': ('rarm', 'body', 'fleg', 'farm'), 'fly': ('rarm', 'body', 'fleg', 'farm')}      # the kicking leg belongs to the upper piece


def parts(pose):
    up = UPPER.get(pose, ('rarm', 'body', 'farm')); return up, tuple(l for l in ('rleg', 'fleg') if l not in up)


def fighter(pose, who='hero', only=None):
    p = POSES[pose]; ninja = who == 'ninja'; only = only or ('rarm', 'rleg', 'fleg', 'body', 'farm'); out = np.zeros((H, W), np.uint8); hero = who == 'hero'
    hip = p['hip']; ch = (hip[0] + p['chest'][0], hip[1] + p['chest'][1]); hd = (ch[0] + p['head'][0], ch[1] + p['head'][1])
    def paint(segs, tone, line=True):
        m = blob(segs)
        if line: out[ring(m)] = 1
        out[m] = 1; pad = np.pad(m, 1); lit = pad[2:, 2:] & pad[1:-1, 2:] & pad[2:, 1:-1]       # dark edge at the lower right
        if tone == 'light': out[m & (lit | CHK)] = 2
        elif tone == 'half': out[m & CHK] = 2; out[m & ~pad[:-2, 1:-1]] = 2
        elif tone == 'dark': out[m & DOT] = 2; out[m & ~pad[:-2, 1:-1] & CHK] = 2
        return m
    def leg(foot, toe, side):
        k = two(hip, foot, 11.5, 12, side); an = (foot[0], foot[1] - 2)
        paint([(hip, k, 4.3, 3.3), (k, an, 3.2, 2.2)], 'light')
        paint([((an[0] - .8, an[1] + 1), (an[0] + 5 * math.cos(toe), an[1] + 1 + 5 * math.sin(toe)), 1.9, 1.5)], 'dark')
    def arm(hand, side, tone, glove):
        sh = (ch[0] + (0 if tone == 'near' else 2.5), ch[1] - 1); h = (ch[0] + hand[0], ch[1] + hand[1]); e = two(sh, h, 9, 9.5, side)
        t = 'light' if hero else 'dark' if ninja else 'half'
        paint([(sh, e, 3.4, 2.6)], t); paint([(e, h, 2.6, 2)], 'light'); paint([((h[0] - .3, h[1]), (h[0] + .8, h[1]), 2.9, 2.7)], 'light')
    def body():
        n = math.hypot(ch[0] - hip[0], ch[1] - hip[1]); u = ((ch[0] - hip[0]) / n, (ch[1] - hip[1]) / n)
        at = lambda d: (hip[0] + u[0] * d, hip[1] + u[1] * d)
        m = paint([(at(1), at(5), 4.2, 4.6), (at(6), at(11), 5.2, 6)], 'light' if hero else 'dark' if ninja else 'half')
        if ninja:                                                                              # a light sash across the chest
            q = blob([((at(4)[0] - 4.5, at(4)[1]), (at(11)[0] + 3.5, at(11)[1]), 1.3, 1.3)]) & m; out[ring(q) & m] = 1; out[q] = 2
        b = (XX + .5 - hip[0]) * u[0] + (YY + .5 - hip[1]) * u[1]; out[m & (b > .3) & (b < 2.6)] = 1                                       # belt
        if hero: out[blob([((at(4)[0] + 1, at(4)[1]), (at(11)[0] + 1, at(11)[1]), .45, .45)]) & m] = 1; q = blob([(at(10), (at(10)[0] + 5, at(10)[1]), .45, .45)]) & m; out[q] = 1      # muscles
        # head
        paint([((hd[0] - .5, hd[1] - .6), (hd[0] + .7, hd[1] + 1.4), 4.5, 3.7)], 'half' if ninja else 'light')
        c, s = math.cos(p['tilt']), math.sin(p['tilt'])
        def dot(x, y, v):                                                                          # in the head's own directions
            a, b_ = hd[0] + x * c - y * s, hd[1] + x * s + y * c; i, j = int(round(b_ - .5)), int(round(a - .5))
            if 0 <= i < H and 0 <= j < W: out[i, j] = v
        if hero:                                                                                   # headband with flying ends, an eye
            for x in np.arange(-5, 5, .5): dot(x, -1.6, 1)
            for x in np.arange(-10, -5, .5): dot(x, -1.6 + (-x - 5) * .35, 1); dot(x, -.6 + (-x - 5) * .35, 2); dot(x, .4 + (-x - 5) * .35, 1)
            dot(3, .6, 1); dot(1.8, .6, 1)
        elif ninja:                                                                                # a hood with a slit, a knot behind
            for x in np.arange(-5, 5.5, .5): dot(x, -1.9, 1); dot(x, .9, 1)
            for x in np.arange(-1, 5, .5): dot(x, -1, 2); dot(x, 0, 2)
            for x in np.arange(-5, -1, .5): dot(x, -1, 1); dot(x, 0, 1)
            dot(2.4, -.5, 1)
            for x in np.arange(-9, -5, .5): dot(x, 1.4 + (x + 5) * .4, 1); dot(x, .4 + (x + 5) * .4, 2); dot(x, -.6 + (x + 5) * .4, 1)
        else:                                                                                      # a mohawk, dark glasses
            for x in np.arange(-5, 3, .5):
                for y in np.arange(-7 + abs(x + 1) * .3, -3.5, .5): dot(x, y, 2 if int(x + 9) % 3 else 1)
            for x in np.arange(-5.5, 3.5, .5): dot(x, -7.6 + abs(x + 1) * .3, 1)
            for x in np.arange(-.5, 5, .5): dot(x, 0, 1); dot(x, -1, 1)
            for x in np.arange(-5, 3.5, .5): dot(x, -3.2, 1)
    if 'rarm' in only: arm(p['rh'], p['re'], 'far', 0)
    if 'rleg' in only: leg(p['rf'], p['rt'], p['rk'])
    if 'fleg' in only: leg(p['ff'], p['ft'], p['fk'])
    if 'body' in only: body()
    if pose == 'aim' and 'farm' in only:                                                            # the gun, before the hand that holds it
        x, y = int(ch[0] + p['fh'][0]), int(ch[1] + p['fh'][1])
        out[y - 5:y + 2, x + 1:x + 12] = 1; out[y - 4:y - 1, x + 2:x + 11] = 2; out[y - 2, x + 5:x + 11] = 1; out[y - 1:y + 3, x + 1:x + 5] = 1
    if 'farm' in only: arm(p['fh'], p['fe'], 'near', 1)
    if 'body' not in only and pose not in ('fall', 'lie'): out[:int(hip[1]) - 1] = 0       # the upper piece covers it
    return out
