"""Packs sprites that are seen for moments only: pixels as plain data, drawn by a small set of line routines.

A piece is a list of lines, read with POP: the address of a routine, then the bytes it needs. Every routine
draws one kind of line from right to left, then goes down a line and with RET straight into the next one:
    .  nothing here      S  a full byte (one byte of data)      K  only black (the mask)
    O  only ink          M  mask and ink (two bytes)
Nothing is lost: the picture is the same as that of the compiled pieces, in half the memory and about one and a
half times the time. No code has to be changed when such a piece moves up or down."""

import os

FITS = {'.': '.KOM', 'S': 'SM', 'K': 'KM', 'O': 'OM', 'M': 'M'}
DATA = {'.': 0, 'S': 1, 'K': 1, 'O': 1, 'M': 2}


def token(m, v): return '.' if m == 0 else 'S' if m == 255 else 'K' if v == 0 else 'O' if v == m else 'M'


def data(kind, m, v):
    """The bytes for one screen byte, drawn by a part of a routine of this kind."""
    return b'' if kind == '.' else bytes((v,)) if kind in 'SO' else bytes((m ^ 255,)) if kind == 'K' else bytes((m ^ 255, v))


def routine(shape, step):
    """Code and T-states. HL = the screen, C = L in the first column, B = lines before the next character row."""
    code = bytearray(); t = 0; spare = False
    def op(cost, *b):
        nonlocal t
        code.extend(b); t += cost
    def byte(base, cost):                           # an instruction that takes the next byte: E, then D
        nonlocal spare
        if not spare: op(10, 0xD1)
        op(cost, base | (2 if spare else 3)); spare = not spare
    for k, c in enumerate(shape):
        if k: op(4, 0x2D)
        if c == 'S': byte(0x70, 7)
        elif c != '.':
            op(7, 0x7E)
            if c in 'KM': byte(0xA0, 4)
            if c in 'OM': byte(0xB0, 4)
            op(7, 0x77)
    if len(shape) > 1: op(4, 0x69)
    op(4, 0x24); op(4, 0x05); op(11, 0xC0); code.extend((0xC3, step & 255, step >> 8))
    return bytes(code), t


def fits(line, shape): return len(line) <= len(shape) and all(b in FITS[a] for a, b in zip(line.ljust(len(shape), '.'), shape))
def size(shape): return 2 + (sum(DATA[c] for c in shape) + 1) // 2 * 2


def choose(lines, time=float(os.environ.get('PTIME', .12))):
    """Which routines are worth having: from all kinds of lines, drop the least useful one after the other.
    time: how many bytes a T-state in every line is worth."""
    count = {}
    for l in lines: count[l] = count.get(l, 0) + 1
    cost = {}; ok = {}
    for r in count:
        c, t = routine(r, 0); cost[r] = (len(c), size(r) + time * t)
        for l in count:
            if fits(l, r): ok.setdefault(l, []).append(r)
    live = set(count)
    def lose(r):                                    # what it costs to do without r
        total = -cost[r][0]
        for l in count:
            if r in ok[l]:
                a = min(cost[q][1] for q in ok[l] if q in live); b = min((cost[q][1] for q in ok[l] if q in live and q != r), default=1e6); total += (b - a) * count[l]
        return total
    while True:
        r = min(sorted(live), key=lose)
        if lose(r) >= 0: break
        live.remove(r)
    return {l: min((q for q in ok[l] if q in live), key=lambda q: cost[q][1]) for l in count}


def rows(so, ink):
    """A picture's lines from right to left, as (mask, ink) and as a string."""
    out = []
    for a, b in zip(so, ink):
        r = [(int(m), int(v)) for m, v in zip(a[::-1], b[::-1])]; out.append((r, ''.join(token(m, v) for m, v in r).rstrip('.')))
    return out


def stream(rs, use, at, end):
    """The data of a piece. use: which routine draws which kind of line, at: their addresses."""
    d = bytearray(); t = 120
    for r, line in rs:
        shape = use[line]; a = at[shape]; e = b''.join(data(c, *(r[k] if k < len(r) else (0, 0))) for k, c in enumerate(shape))
        d += bytes((a & 255, a >> 8)) + e + bytes(len(e) & 1); t += routine(shape, 0)[1]
    return bytes(d) + bytes((end & 255, end >> 8)), t + 60 * (len(rs) // 8 + 1)
