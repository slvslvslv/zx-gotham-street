"""Blitter compiler: turns pictures into straight-line Z80 code.

Nothing here runs on the Spectrum. Every routine below returns machine code
that draws one fixed picture by pointing SP at the screen and PUSHing, with the
register loads chosen by a small optimiser. Each routine also returns its exact
uncontended cost in T-states, which the engine uses to budget the frame.
"""
import collections, hashlib, itertools, os, pickle, random

COLS = 32
NEXT_ROW = (0x20 - 0x700) & 0xFFFF      # last line of a character row -> first line of the next
NEXT_THIRD = 0x0020                     # the same step across a screen third


def scr(y, col=0):
    return 0x4000 | ((y & 0xC0) << 5) | ((y & 7) << 8) | ((y & 0x38) << 2) + col


class Code:
    def __init__(self, org=0):
        self.b, self.t, self.org = bytearray(), 0, org

    def op(self, t, *bs):
        self.b += bytes(bs)
        self.t += t

    def nn(self, t, op, v):
        op = op if isinstance(op, tuple) else (op,)
        self.b += bytes(op) + bytes((v & 255, (v >> 8) & 255))
        self.t += t

    @property
    def pc(self):
        return self.org + len(self.b)


# ---------------------------------------------------------------- layer 1: city

# Memory order of the eight words popped for a line, left to right on screen.
#   D0=AF  D1..D3=set Y (HL,DE,BC)  D4..D6=set X (HL',DE',BC')  D7=IY
def compile_city(pages_of_line, y0, words, ret):
    """Code that draws the whole periodic layer for any scroll position.

    pages_of_line: page number of the pattern data for each line. A line whose
    page equals the previous line's reuses the registers and skips the loads.
    IXL selects shift and byte offset; the push order never changes.
    """
    c = Code()
    prev = None
    exx = lambda: c.op(4, 0xD9)
    for i, page in enumerate(pages_of_line):
        if page != prev:                               # here set Y is active
            c.op(11, 0xDD, 0x26, page)                 # LD IXH,page
            c.op(10, 0xDD, 0xF9)                       # LD SP,IX
            c.op(10, 0xF1)                             # POP AF
            c.op(10, 0xE1); c.op(10, 0xD1); c.op(10, 0xC1)
            exx()
            c.op(10, 0xE1); c.op(10, 0xD1); c.op(10, 0xC1)
            c.op(14, 0xFD, 0xE1)                       # POP IY
            prev = page
        else:
            exx()
        c.nn(10, 0x31, scr(y0 + i, 1 + 2 * words))
        # words from the right: j = words-1 .. 0, register = j mod 8
        in_x = True
        for j in range(words - 1, -1, -1):
            r = j % 8
            if r == 0:
                c.op(11, 0xF5)
            elif r == 7:
                c.op(15, 0xFD, 0xE5)
            else:
                want_x = r >= 4
                if want_x != in_x:
                    exx(); in_x = want_x
                c.op(11, {1: 0xE5, 2: 0xD5, 3: 0xC5}[(r - 1) % 3 + 1])
        if in_x:
            exx()                                      # leave with set Y active
    c.nn(10, 0xC3, ret)
    return c


# ------------------------------------------------- layer 2 and sprites: segments

REG = {'BC': (0x01, 0xC5, 'B', 'C'), 'DE': (0x11, 0xD5, 'D', 'E')}
RCODE = dict(B=0, C=1, D=2, E=3, H=4, L=5, A=7)


def _load(regs, pair, want):
    """Cheapest way to make `pair` hold `want`; regs maps 8-bit names to values."""
    hi, lo = REG[pair][2], REG[pair][3]
    wh, wl = want >> 8, want & 255
    if regs[hi] == wh and regs[lo] == wl:
        return 0, b'', regs
    best = (10, bytes((REG[pair][0], wl, wh)))
    r = dict(regs)
    ops, t = b'', 0
    for order in ((hi, wh), (lo, wl)), ((lo, wl), (hi, wh)):
        r, ops, t = dict(regs), b'', 0
        for name, v in order:
            if r[name] == v:
                continue
            src = next((s for s in 'ABCDE' if r[s] == v), None)
            if src:
                ops += bytes((0x40 | RCODE[name] << 3 | RCODE[src],)); t += 4
            else:
                ops += bytes((0x06 | RCODE[name] << 3, v)); t += 7
            r[name] = v
        if t < best[0] or (t == best[0] and len(ops) < len(best[1])):
            best = (t, ops)
    new = dict(regs); new[hi], new[lo] = wh, wl
    return best[0], best[1], new


def _optimise(steps, beam=32):
    """Pick registers for a list of steps, by beam search over register contents.

    ('w', word)       push a word; PUSH AF is the cheapest zero while F is clean
    ('raw', t, code)  fixed code that leaves the registers alone
    ('down', h)       next line: INC H spoils F in the middle third, LD H,h does not
    ('add', v)        HL += v through DE or BC, optionally shielding F with EX AF,AF'
    """
    start = dict(A=0, B=None, C=None, D=None, E=None, F=True)
    key = lambda r: (r['B'], r['C'], r['D'], r['E'], r['F'])
    states = {key(start): (0, (), start)}
    for step in steps:
        nxt = {}

        def offer(t, code, regs):
            k = key(regs)
            if k not in nxt or t < nxt[k][0]:
                nxt[k] = (t, code, regs)
        for t, code, regs in states.values():
            kind = step[0]
            if kind == 'raw':
                offer(t + step[1], (code, step[2]), regs)
            elif kind == 'down':
                clean = regs['F'] and step[1] & 0x28 == 0
                offer(t + 4, (code, b'\x24'), dict(regs, F=clean))
                if regs['F'] and not clean:
                    offer(t + 7, (code, bytes((0x26, step[1]))), regs)
            elif kind == 'add':
                for p, add in (('BC', b'\x09'), ('DE', b'\x19')):
                    lt, lb, r = _load(regs, p, step[1])
                    offer(t + lt + 11, (code, lb + add), dict(r, F=False))
                    if regs['F']:
                        offer(t + lt + 19, (code, lb + b'\x08' + add + b'\x08'), r)
            else:
                if step[1] == 0 and regs['F']:
                    offer(t + 11, (code, b'\xF5'), regs)
                for p in ('DE', 'BC'):
                    lt, lb, r = _load(regs, p, step[1])
                    offer(t + lt + 11, (code, lb + bytes((REG[p][1],))), r)
        states = dict(sorted(nxt.items(), key=lambda kv: kv[1][0])[:beam])
    t, code, _ = min(states.values(), key=lambda s: s[0])
    out = []
    while code:
        code, b = code
        out.append(b)
    return t, b''.join(reversed(out))


def _words(r):
    """Steps that push the opaque words of a four-byte row; None is transparent."""
    if r is None or (r[0] is None and r[2] is None):
        return []
    steps = [('raw', 6, b'\xF9')]                                  # LD SP,HL
    if r[2] is None:
        steps.append(('raw', 12, b'\x3B\x3B'))                     # DEC SP twice
    else:
        steps.append(('w', r[2] | r[3] << 8))
    if r[0] is not None:
        steps.append(('w', r[0] | r[1] << 8))
    return steps


def compile_segment(rows, attrs, y0, ret):
    """A 4-byte wide piece of the street layer at a fixed height, with colours.

    rows: per line, four bytes or None per word where the city shows through.
    Entry: HL = screen address of line y0 just right of the segment, AF = 0.
    """
    steps = []
    for i, r in enumerate(rows):
        y = y0 + i
        steps += _words(r)
        if i < len(rows) - 1:
            if y & 7 != 7:
                steps.append(('down', scr(y + 1) >> 8))
            else:
                steps.append(('add', NEXT_THIRD if y & 63 == 63 else NEXT_ROW))
    # from the last line straight to the first attribute row, same column
    steps.append(('add', (0x5800 + (y0 >> 3) * 32 - scr(y0 + len(rows) - 1)) & 0xFFFF))
    for i, r in enumerate(attrs):
        steps += _words(r)
        if i < len(attrs) - 1:
            steps.append(('add', 0x20))
    t, b = _optimise(steps)
    return b + bytes((0xC3, ret & 255, ret >> 8)), t + 10


def compile_sprite(rows, ret):
    """A sprite that can be drawn at any height.

    rows: per line, bytes or None (transparent). Returns the code and, for each
    line after the first, the offset of its INC H. Where the sprite crosses a
    character row at run time, the engine patches that one-byte opcode into
    ADD HL,BC (BC = NEXT_ROW), so an unaligned sprite costs 7 T per crossing.
    """
    w = len(rows[0])
    out = bytearray(); t = 0; marks = []
    regs = dict(A=None, B=NEXT_ROW >> 8, C=NEXT_ROW & 255, D=None, E=None)
    for i, r in enumerate(rows):
        if i:
            marks.append(len(out)); out += b'\x24'; t += 4
        idx = [k for k, v in enumerate(r) if v is not None]
        out += b'\xF9'; t += 6                                     # LD SP,HL
        if not idx:
            continue
        l, e = idx[0], idx[-1] + 1
        if e - l < 2:                                              # nothing narrower than a word
            l = max(0, e - 2); e = l + 2
        full = [v if v is not None else 0 for v in r]
        pos = w
        while pos > e:
            out += b'\x3B'; t += 6; pos -= 1
        while pos > l:
            if pos - l == 1:
                out += b'\x33'; t += 6; pos += 1                   # INC SP: overlap one byte
            word = full[pos - 2] | full[pos - 1] << 8
            if word == 0:
                out += b'\xDD\xE5'; t += 15                        # PUSH IX, kept at zero
            else:
                lt, lb, regs = _load(regs, 'DE', word)
                out += lb + b'\xD5'; t += lt + 11
            pos -= 2
    out += bytes((0xC3, ret & 255, ret >> 8))
    return bytes(out), t + 10, marks


def registers(uses, weight=float(os.environ.get('WEIGHT', 2))):
    """Which of a sprite's constants wait in a register, and when. uses: the constants in the order they are
    needed. Returns for each use None or a register 0..3, and for each register its first constant.

    A constant in a register saves 3 T and a byte; loading one costs 7 T and two bytes, at the start half of
    10 T and three. Four registers are four paths through the list, and the best four are a flow of least cost."""
    n = len(uses); gain, load, first = 3 + weight, 7 + 2 * weight, 5 + 1.5 * weight
    nxt = {}; follow = [None] * n
    for k in range(n - 1, -1, -1): follow[k] = nxt.get(uses[k]); nxt[uses[k]] = k
    F, I, A, B = (lambda k: k), (lambda k: n + 1 + k), (lambda k: 2 * n + 2 + k), (lambda k: 3 * n + 2 + k); T = I(n)
    to, cost, cap, out = [], [], [], [[] for _ in range(4 * n + 2)]
    def edge(a, b_, c, k=1):
        out[a].append(len(to)); to.append(b_); cost.append(c); cap.append(k); out[b_].append(len(to)); to.append(a); cost.append(-c); cap.append(0)
    for k in range(n):
        edge(F(k), F(k + 1), 0, 4); edge(I(k), I(k + 1), 0, 4); edge(F(k), A(k), first); edge(I(k), A(k), load); edge(A(k), B(k), -gain); edge(B(k), I(k + 1), 0)
        if follow[k] is not None: edge(B(k), A(follow[k]), 0)
    edge(F(n), I(n), 0, 4)
    for _ in range(4):
        dist = [1e9] * len(out); dist[0] = 0; via = [None] * len(out); q = collections.deque([0]); inq = [False] * len(out)
        while q:
            u = q.popleft(); inq[u] = False
            for e in out[u]:
                if cap[e] and dist[u] + cost[e] < dist[to[e]] - 1e-9:
                    dist[to[e]] = dist[u] + cost[e]; via[to[e]] = e
                    if not inq[to[e]]: q.append(to[e]); inq[to[e]] = True
        if dist[T] >= -1e-9: break
        v = T
        while v != 0: e = via[v]; cap[e] -= 1; cap[e ^ 1] += 1; v = to[e ^ 1]
    served = [False] * n; kept = [False] * n                                        # kept: still there since the use before
    for u in range(n):
        for e in out[A(u)]:
            if not e & 1 and cap[e] == 0: served[u] = True
        for e in out[B(u)]:
            if not e & 1 and cap[e] == 0 and to[e] < I(0) + 4 * n and to[e] >= A(0): kept[to[e] - A(0)] = True
    where = [None] * n; free = [None] * 4; start = [None] * 4; busy = {}
    ends = {}                                                                       # a register is busy until its last kept use
    for u in range(n):
        if not served[u]: continue
        if kept[u]: where[u] = next(r for r in range(4) if free[r] == uses[u])
        else:
            last = u
            while follow[last] is not None and kept[follow[last]]: last = follow[last]
            r = next(r for r in range(4) if busy.get(r, -1) < u); where[u] = r; busy[r] = last; free[r] = uses[u]
            if start[r] is None: start[r] = uses[u]
    return where, start


CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.sprites')
try: KNOWN = pickle.load(open(CACHE, 'rb'))
except (OSError, EOFError): KNOWN = {}
SELF = hashlib.sha1(open(os.path.abspath(__file__), 'rb').read()).hexdigest() + os.environ.get('WEIGHT', '')


def compile_masked(rows, ret, thirds=()):
    """compile_exactly, but what has not changed since the last build is taken from a file."""
    key = hashlib.sha1(repr((SELF, rows, ret, sorted(map(int, thirds)))).encode()).hexdigest()
    if key not in KNOWN: KNOWN[key] = compile_exactly(rows, ret, thirds); compile_masked.new = True
    return KNOWN[key]


def save_cache():
    if getattr(compile_masked, 'new', False): pickle.dump(KNOWN, open(CACHE, 'wb'))


def first_loads(start):
    """The registers E, D, C, B at the start: LD rr,nn for two, LD r,n for one."""
    out = bytearray(); t = 0
    for lo, op in ((0, 0x11), (2, 0x01)):
        a, b = start[lo:lo + 2]
        if a is not None and b is not None: out += bytes((op, a, b)); t += 10
        elif a is not None: out += bytes((op + 13, a)); t += 7                      # LD E,n / LD C,n
        elif b is not None: out += bytes((op + 5, b)); t += 7                       # LD D,n / LD B,n
    return out, t


def compile_exactly(rows, ret, thirds=()):
    """HL enters at the last byte of the first line. The pen stays in columns 0..31, so L is enough.
    A sprite with bit-exact edges. rows: per line, (mask, ink) bytes.

    HL walks to and fro over the lines. B, C, D and E hold constants (see registers). SP holds the step to the
    next character row (there are no interrupts, and nothing here needs a stack): the engine patches INC H into
    ADD HL,SP there. thirds: the lines at which this piece, at the heights it is ever drawn at, can step over
    a third of the screen: INC H / NOP, to become JP (IY)."""
    w = len(rows[0]); lines = [[k for k, (m, _) in enumerate(r) if m] for r in rows]
    ways = {w - 1: (0, ())}                                                         # the shortest way over all lines
    for idx in lines:
        new = {}
        for x, (d, path) in ways.items():
            for turn in ((0, 1) if idx else (0,)):
                a, z = (idx[-turn], idx[turn - 1]) if idx else (x, x); c = d + abs(a - x) + abs(z - a)
                if z not in new or c < new[z][0]: new[z] = (c, path + (turn,))
        ways = new
    path = min(ways.values())[1]; uses = []
    for r, idx, turn in zip(rows, lines, path):
        for k in idx[::-1] if turn else idx:
            m, v = r[k]
            if m == 255: uses.append(v)
            elif m & (m - 1): uses += ([m ^ 255] if m != v else []) + ([v] if v else [])
    where, start = registers(uses); now = [v if v is not None else 0 for v in start]; name = (3, 2, 1, 0)        # E, D, C, B
    out = bytearray(); t = 0; marks = []; x = w - 1; at = 0
    c, t = first_loads(start); out += c
    def const(op, imm, reg_t, imm_t, v):                                            # an instruction with a constant
        nonlocal out, t, at
        r = where[at]; assert uses[at] == v; at += 1
        if r is not None and now[r] != v: out += bytes((0x06 | name[r] << 3, v)); t += 7; now[r] = v
        if r is None: out += bytes((imm, v)); t += imm_t
        else: out.append(op | name[r]); t += reg_t
    for i, (r, idx, turn) in enumerate(zip(rows, lines, path)):
        if i:
            marks.append(len(out)); out += b'\x24'; t += 4
            if i in thirds: out += b'\x00'; t += 4
        for k in idx[::-1] if turn else idx:
            while x < k: out += b'\x2C'; t += 4; x += 1
            while x > k: out += b'\x2D'; t += 4; x -= 1
            m, v = r[k]
            if m == 255: const(0x70, 0x36, 7, 10, v)
            elif m & (m - 1) == 0:                                                  # a single pixel: RES or SET
                out += bytes((0xCB, (0xC6 if v else 0x86) | m.bit_length() - 1 << 3)); t += 15
            else:
                out += b'\x7E'; t += 7
                if m != v: const(0xA0, 0xE6, 4, 7, m ^ 255)
                if v: const(0xB0, 0xF6, 4, 7, v)
                out += b'\x77'; t += 7
    out += bytes((0xC3, ret & 255, ret >> 8))
    return bytes(out), t + 10, marks


def compile_cells(mask, ret):
    """Colour the cells a sprite touches. HL = top left attribute, A = colour, DE = 32."""
    out = bytearray(); t = 0; x = 0
    for i, row in enumerate(mask):
        if i:
            out += b'\x19'; t += 11                                # ADD HL,DE
        cells = [k for k, v in enumerate(row) if v]
        if cells and abs(cells[-1] - x) < abs(cells[0] - x):
            cells.reverse()                                        # serpentine
        for k in cells:
            while x < k: out += b'\x23'; t += 6; x += 1            # INC HL
            while x > k: out += b'\x2B'; t += 6; x -= 1            # DEC HL
            out += b'\x77'; t += 7                                 # LD (HL),A
    out += bytes((0xC3, ret & 255, ret >> 8))
    return bytes(out), t + 10


# --------------------------------------------------------------- layer 3: floor

def compile_wide_any(lines, right, ret):
    """compile_wide with the lines in the order that gives the shortest code."""
    key = hashlib.sha1(repr((SELF, 'wide', lines, right)).encode()).hexdigest()
    if key not in KNOWN:
        rnd = random.Random(1); n = len(lines)
        ways = itertools.permutations(range(n)) if n < 6 else [rnd.sample(range(n), n) for _ in range(400)]
        KNOWN[key] = min(ways, key=lambda w: (lambda c: (len(c.b), c.t))(compile_wide([lines[k] for k in w], right, 0))); compile_masked.new = True
    return compile_wide([lines[k] for k in KNOWN[key]], right, ret)


def compile_wide(lines, right, ret):
    """Full-width lines, every one of them different (the perspective floor).

    lines: (screen address of the line, list of words left to right).
    BC, DE and HL are a three-entry cache managed with Belady's rule; AF = 0,
    IX and IY hold the two most useful constants."""
    c = Code()
    seq = [(k, w) for k, (_, ws) in enumerate(lines) for w in reversed(ws)]
    count = {}
    for _, w in seq:
        count[w] = count.get(w, 0) + 1
    const = [w for w, _ in sorted(count.items(), key=lambda kv: -kv[1]) if w][:2]
    const += [0] * (2 - len(const))
    c.nn(14, (0xDD, 0x21), const[0]); c.nn(14, (0xFD, 0x21), const[1])
    regs = {'BC': None, 'DE': None, 'HL': None}
    opc = {'BC': (0x01, 0xC5), 'DE': (0x11, 0xD5), 'HL': (0x21, 0xE5)}
    uses = {}
    for n, (_, w) in enumerate(seq):
        uses.setdefault(w, []).append(n)
    n = 0
    for k, (addr, ws) in enumerate(lines):
        c.nn(10, 0x31, addr + right)
        for w in reversed(ws):
            u = uses[w]; u.pop(0)
            hit = next((r for r in regs if regs[r] == w), None)
            nxt = lambda v: uses[v][0] if v is not None and uses.get(v) else 1 << 30
            if w == 0:
                c.op(11, 0xF5)
            elif hit:
                c.op(11, opc[hit][1])
            else:
                near = [i for i in u if i < n + 15]
                if w in const and len(near) < 3:
                    c.op(15, 0xDD if w == const[0] else 0xFD, 0xE5)
                else:
                    r = max(regs, key=lambda q: nxt(regs[q]))
                    c.nn(10, opc[r][0], w); regs[r] = w
                    c.op(11, opc[r][1])
            n += 1
    c.nn(10, 0xC3, ret)
    return c
