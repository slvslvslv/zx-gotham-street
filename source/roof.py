"""Compiles what stands higher than the street's opaque part into strips of 16 pixels.

A strip is Z80 code that draws two columns of 24 lines over the skyline: HL points to its
upper left byte and leaves pointing to the next strip's. Strips end with RET and the stack
pointer runs through a table of them, so one strip jumps straight into the next. Whole
strips only ever leave the window through its black margins, so nothing is clipped."""
import numpy as np
import blitc



def compile_strip(px):
    """px: 24 x 16, 0 = see through, 1 = black, 2 = ink. Returns code and T-states."""
    if not px.any(): return b'\x2C\x2C\xC9', 18
    so, ink = np.packbits(px > 0, axis=1), np.packbits(px == 2, axis=1)
    lines = [y for y in range(24) if so[y].any()]
    code, t = bytearray(), 0
    h, l = 0, 0                                    # where HL is, from the strip's corner; L counts rows in 32s
    def op(cost, *b):
        nonlocal t; code.extend(b); t += cost
    def goto(y, x):
        nonlocal h, l
        nh, nl = y % 8, y // 8 * 32 + x
        if abs(nl - l) <= 2:
            while l < nl: op(4, 0x2C); l += 1
            while l > nl: op(4, 0x2D); l -= 1
        elif nl != l: op(15, 0x7D, 0xC6, (nl - l) & 255, 0x6F); l = nl
        if abs(nh - h) <= 1:
            if nh > h: op(4, 0x24)
            if nh < h: op(4, 0x25)
        elif nh != h: op(7, 0x26, 0x40 + nh)
        h = nh
    order = [y for r in range(3) for y in (range(r * 8, r * 8 + 8) if r % 2 == 0 else range(r * 8 + 7, r * 8 - 1, -1)) if y in lines]
    todo = []; col = 0
    for y in order:
        xs = [x for x in (0, 1) if so[y, x]]
        if len(xs) == 2 and col == 1: xs = [1, 0]
        todo += [(y, x, int(so[y, x]), int(ink[y, x])) for x in xs]; col = xs[-1]
    single = lambda s, v: bin(s).count('1') == 1 and v in (0, s)
    uses = []
    for y, x, s, v in todo:
        if s == 255: uses.append(v)
        elif not single(s, v): uses += ([s ^ 255] if v != s else []) + ([v] if v else [])
    where, now = blitc.registers(uses); c, t0 = blitc.first_loads(now); code += c; t += t0; name = (3, 2, 1, 0); n = 0
    def const(reg, imm, reg_t, imm_t, v):
        nonlocal n
        r = where[n]; n += 1
        if r is None: op(imm_t, imm, v)
        else:
            if now[r] != v: op(7, 0x06 | name[r] << 3, v); now[r] = v
            op(reg_t, reg | name[r])
    for y, x, s, v in todo:
        goto(y, x)
        if s == 255: const(0x70, 0x36, 7, 10, v)
        elif single(s, v): op(15, 0xCB, (0x86 if v == 0 else 0xC6) + 8 * (s.bit_length() - 1))
        else:
            op(7, 0x7E)
            if v != s: const(0xA0, 0xE6, 4, 7, s ^ 255)
            if v: const(0xB0, 0xF6, 4, 7, v)
            op(7, 0x77)
    goto(0, 2); op(10, 0xC9)
    return bytes(code), t


def strips(r, shifts=4):
    """All strips of the picture in every shift: a list of code, and for each shift the numbers of its strips."""
    codes, index, times = {}, [], []
    for s in range(shifts):
        q = np.roll(r, -2 * s, axis=1); row = []
        for x in range(0, r.shape[1], 16):
            c, t = compile_strip(q[:, x:x + 16])
            if c not in codes: codes[c] = len(codes); times.append(t)
            row.append(codes[c])
        index.append(row)
    return list(codes), index, times


if __name__ == '__main__':
    import city
    r = city.roofs(); c, ix, t = strips(r); n = r.shape[1] // 16
    print('strips', len(c), 'bytes', sum(map(len, c)))
    v = np.array([[sum(t[ix[s][(k + i) % n]] for i in range(15)) for k in range(n)] for s in range(4)]); print('worst view', v.max(), 'at', np.unravel_index(v.argmax(), v.shape), 'mean', v.mean().round())
    print('by view', v.max(0)); print('strip cost', np.array([[t[i] for i in row] for row in ix]).max(0))
