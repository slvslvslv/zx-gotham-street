"""A small lossless packer for pictures. A bit says what comes next:
    1  a byte as it is
    0  a repetition: its length, 2 or more, as an Elias gamma code (pairs of bits: 1 and a digit; 0 ends it),
       then how far back: a byte 0-127 for 1-128, or two bytes, 128 + high and low, for more
The bits stand in bytes of their own among the data, taken when the last one is used up. Length 65536 is the end."""


def gamma(n):                                      # n >= 1, without its leading one: 1d 1d ... 0
    return [b for d in bin(n)[3:] for b in (1, int(d))] + [0]


def pack(data):
    n = len(data); cost = [0] * (n + 1); step = [None] * n; last = {}; prev = [-1] * n
    for i in range(n - 1): k = data[i:i + 2]; prev[i] = last.get(k, -1); last[k] = i
    for i in range(n - 1, -1, -1):                 # the cheapest way from i to the end
        best = (9 + cost[i + 1], (1, 0)); j = prev[i]; tries = 0; longest = {}
        while j >= 0 and tries < 400:
            l = 2
            while i + l < n and data[j + l] == data[i + l]: l += 1
            far = i - j > 128
            if l > longest.get(far, 1):
                for m in range(longest.get(far, 1) + 1, l + 1): best = min(best, (1 + 2 * (m - 1).bit_length() - 1 + (16 if far else 8) + cost[i + m], (m, i - j)))
                longest[far] = l
            j = prev[j]; tries += 1
        cost[i], step[i] = best
    out = bytearray(); at = None; used = 8
    def bit(b):
        nonlocal at, used
        if used == 8: at = len(out); out.append(0); used = 0
        out[at] |= b << 7 - used; used += 1
    i = 0
    while i < n:
        l, o = step[i]
        if o == 0: bit(1); out.append(data[i]); i += 1; continue
        bit(0)
        for b in gamma(l - 1): bit(b)
        out.extend((o - 1,) if o <= 128 else (128 | o - 1 >> 8, o - 1 & 255)); i += l
    bit(0)
    for b in gamma(65536): bit(b)
    assert unpack(bytes(out)) == bytes(data); return bytes(out)


def unpack(d):
    out = bytearray(); p = 0; cur = 0; left = 0
    def bit():
        nonlocal p, cur, left
        if left == 0: cur = d[p]; p += 1; left = 8
        left -= 1; return cur >> left & 1
    while True:
        if bit(): out.append(d[p]); p += 1; continue
        n = 1
        while bit(): n = 2 * n + bit()
        if n > 65535: return bytes(out)
        o = d[p]; p += 1
        if o > 127: o = (o & 127) << 8 | d[p]; p += 1
        for _ in range(n + 1): out.append(out[-o - 1])
