"""Places the pavement's colour changes inside the wall's drawing code.

The wall is drawn while the beam shows the pavement below it, so nobody has time to
wait for a pixel line. But the wall's code always takes the same time. This module
knows the memory timing of the Spectrum 128K and of the +2A and +3, follows the code clock by
clock on both, and puts each colour change into a gap between two half lines of the wall, at
a time when the beam lets it pass unseen on either machine.

A moment is a number; for the +2A and +3 it is a number above PLUS3.
"""
import heapq
from blitc import scr
LINE, TOP = 228, 14361                             # T-states a line; first slowed T-state of a frame
WAITS = (6, 5, 4, 3, 2, 1, 0, 0)
WAITS3 = (1, 0, 7, 6, 5, 4, 3, 2)                  # the +2A and +3; there an IN or OUT is never held back
PLUS3 = 1 << 24
Y0, LINES = 40, 80                                 # the window the wall's code fills
HEADS = {16: 0, 24: 1, 52: 2}                      # before these lines the source changes; 1: the bank, too
SAFE = 20                                          # every colour change keeps this far from the beam


def slowed(t):
    l, x = divmod(t % PLUS3 - TOP, LINE)
    return t + ((WAITS3 if t > PLUS3 else WAITS)[x & 7] if 0 <= l < 192 and x < 128 else 0)


def each(ts):
    """The moments of the 128 and those of the +3, on the same clock."""
    return [q for q in ([t for t in ts if t < PLUS3], [t - PLUS3 for t in ts if t > PLUS3]) if q]
def latest(ts): return max(max(q) for q in each(ts))
def doubt(ts): return max(max(q) - min(q) for q in each(ts))


class Piece:
    """Code with its bus pattern: a number is time off the slow memory, 'w' a write to
    the screen, 'o' a cycle of an OUT to port 7FFDh."""
    def __init__(self):
        self.b, self.p, self.fix = bytearray(), [], []

    def op(self, t, *bs):
        self.b += bytes(bs); self.p.append(t); return self

    def push(self, *ops):
        for o in ops:
            self.b.append(o); self.p += [5, 'w', 'w']
        return self

    def nn(self, op, v):
        self.b += bytes((op, v & 255, v >> 8)); self.p.append(10); return self

    def run(self, t, log=None):
        for p in self.p:
            if p == 'w':
                t = slowed(t)
                if log is not None: log.append(t)
                t += 3
            elif p == 'o':
                t = (t if t > PLUS3 else slowed(t)) + 1
            elif p == 'u':                         # the rest of an OUT to port FEh
                t = (t if t > PLUS3 else slowed(t)) + 3
            else:
                t += p
        return t


def half(right, y, last):
    """One half of a wall line: seven or eight words popped from the picture and pushed."""
    c = Piece()
    if right:
        c.op(10, 0xFD, 0xF9)
    else:
        c.op(10, 0xDD, 0xF9).op(10, 0xF1).op(4, 0x08)
    for o in (0xF1, 0xC1, 0xD1, 0xE1): c.op(10, o)
    c.op(4, 0xD9)
    for o in (0xC1, 0xD1, 0xE1): c.op(10, o)
    c.nn(0x31, scr(Y0 + y, 31 if right else 17)).push(0xE5, 0xD5, 0xC5).op(4, 0xD9).push(0xE5, 0xD5, 0xC5, 0xF5)
    if not right:
        c.op(4, 0x08).push(0xF5)
        if not last: c.op(8, 0xDD, 0x24).op(8, 0xFD, 0x24)
    return c


def head(y, k):
    """At three lines the picture goes on elsewhere; the engine fills in where."""
    c = Piece()
    if k == 1: c.op(7, 0x3E, 0); c.fix.append(('W_BANK', len(c.b) - 1)); c.b += b'\xD3\xFD'; c.p += [7, 'o', 'o', 'o', 'o']
    for p, n in ((0xDD, 'W_IX%d'), (0xFD, 'W_IY%d')): c.op(14, p, 0x21, 0, 0); c.fix.append((n % k, len(c.b) - 2))
    return c


def speaker(at):
    """One bit for the beeper: LD A,(at) / OUT (0FEh),A."""
    c = Piece(); c.b += bytes((0x3A, at & 255, at >> 8, 0xD3, 0xFE)); c.p += [13, 8, 'u']
    return c


THIRDS = (11, 21, 31)                              # columns 1-10, 11-20, 21-30, each written right to left


def paint(row, colour):
    """A whole character row of one colour, left third first, on the heels of the beam."""
    c = Piece().nn(0x01, colour).nn(0x11, colour * 257)
    for x in THIRDS: c.nn(0x31, 0x5800 + row * 32 + x).push(0xC5 if x == 31 else 0xD5, *[0xD5] * 4)   # column 30 is margin: black
    return c


def catch():
    """When the loop in engine.asm finds the beam: all possible moments, for any moment of arrival,
    and for a bus that is read a little earlier or later (emulators differ by two T-states).
    c: in a,(c) / ld a,(de) / ret po (to the wall) / jp c"""
    ends = set()
    for bus in range(TOP, TOP + 4):
        for t in range(TOP + (Y0 - 4) * LINE, TOP + (Y0 - 3) * LINE):
            while True:
                t += 12; l, x = divmod(t - 1 - bus, LINE); hit = l >= Y0 and x < 128 and x % 8 < 4
                t = slowed(t + 4) + 3
                if hit: break
                t += 5 + 10
            ends.add(t + 11)
    return sorted(ends)


def delay(t):
    """Code that takes exactly t T-states, or None."""
    for n in range(t // 13 + 1, -1, -1):
        r = t - (13 * n + 2 if n else 0)
        for a in range(5):
            if r - 7 * a >= 0 and (r - 7 * a) % 4 == 0 and r - 7 * a < 20:
                return bytes((0x06, n, 0x10, 0xFE) if n else ()) + b'\x3E\x00' * a + b'\x00' * ((r - 7 * a) // 4)


def swap(t):                                       # EX (SP),HL with SP in slow memory
    t += 4
    for n in (3, 3, 1, 3, 3, 1, 1): t = slowed(t) + n
    return t


STEPS = {'x': (swap, b'\xE3'), 4: (lambda t: t + 4, b'\x00'), 7: (lambda t: t + 7, b'\x3E\x00'), 12: (lambda t: t + 12, b'\x18\x00')}


def settle(ts, good, limit):
    """The shortest wait after which good(times) holds. EX (SP),HL is held back by the display,
    the more the earlier it comes, so a few of them take the doubt out of the timing."""
    if good(ts): return b'', ts
    start = tuple(sorted({t + 10 for t in ts})); q = [(latest(start), 0, start)]; seen = {start: None}; n = 0
    while q:
        _, _, s = heapq.heappop(q)
        if good(s):
            code = b''
            while seen[s]: s0, a = seen[s]; code = STEPS[a][1] + code; s = s0
            return b'\x31\x00\x5B' + code, None
        if min(min(q_) for q_ in each(s)) > limit: continue
        for name, (f, _) in STEPS.items():
            e = tuple(sorted({f(t) for t in s}))
            if e not in seen: seen[e] = (s, name); n += 1; heapq.heappush(q, (latest(e) + doubt(e), n, e))
    raise SystemExit('no way to change the colour in time: %s, latest %d' % ((ts[0], ts[-1], len(ts)), limit))


def slack(row, colour, after, before, starts):
    """How many T-states every write is away from the beam, at worst: the change must come
    after line `after` has been shown and before line `before` is."""
    worst = 999
    for t in starts:
        log = []; paint(row, colour).run(t, log)
        for i, w in enumerate(log):
            col = THIRDS[i // 10] - 1 - i % 10
            if not 1 <= col <= 29: continue
            at = col // 2 * 8 + col % 2 * 2 + 1 + (PLUS3 + 3 if t > PLUS3 else 0)      # (there the picture is shown a little later)
            worst = min(worst, w - (TOP + after * LINE + at), TOP + before * LINE + at - w)
    return worst


def weave(*args):
    """The fastest of all versions with enough tolerance for the moment the beam is caught."""
    best = None
    for shift in range(-24, 25, 2):
        try: r = weave_with(shift, *args)
        except SystemExit: continue
        if best is None or max(r[2]) < max(best[2]): best = r
    return best


def weave_with(shift, top, colours, ret, org, sound):
    """The complete code. colours: one attribute for each line from `top` on; None for a line
    that is black in black, so that a change may hide there."""
    todo = []; rows = set()
    for r in range(len(colours) // 8):
        seq = [(y, colours[y]) for y in range(r * 8, r * 8 + 8) if colours[y] is not None]
        for (a, c0), (b, c1) in zip(seq, seq[1:]):
            if c0 != c1: todo.append((top // 8 + r, c1, top + a, top + b)); rows.add(r)
    last = 1 << 30                                 # the latest start of each change, seen from the next one
    for k in range(len(todo) - 1, -1, -1):
        last = min(TOP + (todo[k][3] - 1) * LINE + 46, last - 340); todo[k] += (last,)
    # The first colours are set early in the picture and not at the end of the last one: so a picture that comes
    # too late, when nobody changes the colours, still has nearly all lines right.
    redo = [(top // 8 + r, colours[r * 8] or colours[r * 8 + 1], top + r * 8) for r in sorted(rows)]
    pieces = []
    for y in range(LINES):
        if y in HEADS: pieces.append(head(y, HEADS[y]))
        pieces += [speaker(sound + y), half(True, y, False), half(False, y, y + 1 in HEADS or y + 1 == LINES)]
    out = bytearray(); fix = {}; ts = catch(); report = [('start', ts[0], ts[-1])]; ready = lambda ts: all(len(q) == 1 for q in each(ts))
    def emit(c):
        for n, at in c.fix: fix[n] = org + len(out) + at
        out.extend(c.b); return sorted({c.run(t) for t in ts})
    # Undisturbed, a line of the wall takes exactly two lines of the display, 456 T: the slowed
    # writes pull the code into step with the beam, and no doubt is left after a few lines.
    # Two such steps exist, a display line apart, so start where all cases fall into the same one.
    def later_from(e):
        for c in pieces[:120]: e = {c.run(t) for t in e}
        return e
    def later(d): return later_from({t + d for t in ts})
    ok = {d: max(later(d)) for d in range(240) if len(later(d)) == 1}
    run = [d for d in ok if ok[d] == min(ok.values())]
    pad = min((d for d in run if d == 0 or delay(d) is not None), key=lambda d: abs(2 * d - run[0] - run[-1] - 2 * shift))    # about the middle
    out += delay(pad) if pad else b''; ts = [t + pad for t in ts]
    report.append(('pad', pad, 'of', run[0], run[-1]))
    # On the +3 the engine knows the time only roughly: any start in one display line leads to the same step.
    entry = org + len(out); t3 = {}
    for t in range(ts[0] - 300, ts[-1] + 300): t3.setdefault(max(later_from({t + PLUS3})), []).append(t)
    first = min(k for k, v in t3.items() if len(v) == LINE); lo, hi = t3[first][0], t3[first][-1]
    ts = sorted(ts + [t + PLUS3 for t in range(lo + 4, hi - 3)]); fix.update(WALL3=entry, WALL3T=(lo + hi) // 2); report.append(('+3 from', lo, hi))
    for c in pieces:
        while redo and ready(ts): r = redo.pop(0); ts = emit(paint(*r[:2])); assert latest(ts) < TOP + r[2] * LINE
        while todo:
            row, col, a, b, last = todo[0]
            good = lambda s: latest(s) <= last and slack(row, col, a, b, s) >= SAFE
            if latest([c.run(t) for t in ts]) + 50 < last: break      # there is time for one more half line
            code, _ = settle(ts, good, last); t0 = latest(ts)
            if code: out += code; ts = sorted(replay(code, ts))
            report.append((a - top, b - top, 'wait %d' % (latest(ts) - t0), 'doubt %d' % doubt(ts), 'slack %d' % slack(row, col, a, b, ts)))
            ts = emit(paint(row, col)); todo.pop(0)
        ts = emit(c)
    assert not todo and not redo
    out += bytes((0xC3, ret & 255, ret >> 8))
    return out, fix, tuple(q[0] + 10 for q in each(ts)), report


def replay(code, ts):
    ts = {t + 10 for t in ts}; i = 3
    while i < len(code):
        for f, b in STEPS.values():
            if code[i:i + len(b)] == b: ts = {f(t) for t in ts}; i += len(b); break
    return ts
