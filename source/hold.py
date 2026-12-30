"""The +2A and +3 have no floating bus, so there the engine counts its own time from the interrupt.
When a picture is not ready in time, the wall is not drawn again, but the pavement still needs its
colours: this makes the table for that (label `cpass` in engine.asm)."""
from weave import LINE, TOP, PLUS3, slowed, slack, paint, SAFE
LOCK, FILL = 9, 7                                  # turns of the loop that falls into step with the beam, and its filler


def ex(t):                                         # EX (SP),HL in slow memory
    t += 4
    for n in (3, 3 + 1, 3, 3 + 2): t = slowed(t) + n
    return t


def lock(t):
    t += 10 + 7
    for k in range(LOCK):
        for _ in range(4): t = ex(t)
        t += 7 + 16 * FILL - 5 + (13 if k < LOCK - 1 else 8)
    return t


def event(t, n, log=None):
    """One colour change: wait n turns, then three thirds of a row, all as in engine.asm."""
    t += 7 + 6 + 13 * n - 5 + (7 + 6) * 3 + 13 * 6 + 7 * 2 + 4 * 3 + 7
    for _ in range(3):
        t += 10
        for _ in range(5):
            t += 5
            for _ in (0, 1):
                t = slowed(t)
                if log is not None: log.append(t)
                t += 3
    return t + 7 + 4 + 12


def table(top, colours):
    todo = []; rows = set()
    for r in range(len(colours) // 8):
        seq = [(y, colours[y]) for y in range(r * 8, r * 8 + 8) if colours[y] is not None]
        for (a, c0), (b, c1) in zip(seq, seq[1:]):
            if c0 != c1: todo.append((top // 8 + r, c1, top + a, top + b)); rows.add(r)
    redo = [(top // 8 + r, colours[r * 8] or colours[r * 8 + 1], None, top + r * 8) for r in sorted(rows)]
    t0 = TOP + PLUS3 + (top - 4) * LINE; ends = {}
    for t in range(t0 - LINE, t0 + LINE): ends.setdefault(lock(t), []).append(t)
    end = max(ends, key=lambda k: len(ends[k])); start = ends[end]; t = end + 10; out = b''; report = []
    todo = redo + todo
    while todo:
        row, col, a, b = todo.pop(0); best = None
        if a is not None and t - PLUS3 + 255 * 13 + 100 < TOP + a * LINE:              # a long wait: some colour once more
            q = min((q for q in redo if q[3] > a - 8), key=lambda q: -q[3]); out += bytes((200, (q[0] * 32 + 11) & 255, 0x58 + (q[0] * 32 + 11 >> 8), q[1])); t = event(t, 200)
            assert t - PLUS3 < TOP + q[3] * LINE - 400; todo.insert(0, (row, col, a, b)); continue
        for n in range(1, 256):
            log = []; e = event(t, n, log); w = 999
            for i, at in enumerate(log):
                c = (10, 20, 30)[i // 10] - i % 10
                if c == 30: continue                    # the margin
                beam = c // 2 * 8 + c % 2 * 2 + 1 + PLUS3 + 3
                if a is not None: w = min(w, at - (TOP + a * LINE + beam))
                w = min(w, TOP + b * LINE + beam - at)
            if a is None: w = 500 if w > 500 else w
            if best is None or w > best[0]: best = (w, n, e)
            if a is None and w == 500: break
        assert best[0] >= SAFE, ('no time for the colour', a, b, best); report.append((a and a - top, b - top, best[0]))
        out += bytes((best[1], (row * 32 + 11) & 255, 0x58 + (row * 32 + 11 >> 8), col)); t = best[2]
    return out + b'\0', (min(start) + max(start)) // 2 - PLUS3, len(start), t - PLUS3, report
