"""The packer of the tape. It has two kinds of steps:
    literals     gamma(n), then n bytes as they are
    a repetition from the same distance as the last one    0, gamma(length)
                 from a new distance                       1, gamma(high + 1), low, gamma(length - 1)
Literals come first. After literals only a repetition can follow; after a repetition a bit says what does: 0 literals,
1 a repetition from a new distance. A distance is high * 256 + low + 1; high = 256 is the end.
gamma: 1 and a digit for each binary digit after the leading one, then 0. The bits stand in bytes of their own among the
data, taken when the last one is used up.

pack(data, before) packs data that will be unpacked right behind `before`: what is alike is not said again. A distance
can go all the way round the memory, so this can also be what lies above it. None: a byte that nobody knows."""
from collections import defaultdict

G = [0] + [2 * n.bit_length() - 1 for n in range(1, 65538)]
KEEP = 7                                               # ways kept for every place, each with another last distance


def pack(data, before=b''):
    s = ''.join(chr(0x10000 + i if v is None else v) for i, v in enumerate(before)) + bytes(data).decode('latin-1'); h = len(before); n = len(s)
    chains = [(2, 40, defaultdict(list)), (4, 60, defaultdict(list)), (9, 90, defaultdict(list))]
    # a way: (bits, last distance, state 0 after literals / 1 after a repetition, start of the literals, how it came, length)
    ways = [None] * (n + 1); ways[h] = {(0, 0): (0, 0, 1, h, None, 0)}

    def offer(i, w):
        d = ways[i]
        if d is None: d = ways[i] = {}
        k = (w[1], w[2]); o = d.get(k)
        if o is None or w[0] < o[0]: d[k] = w
    for i in range(h, n + 1):
        for size, _, c in chains:                      # what starts before i can be repeated from here on
            for j in range(h) if i == h else (i - 1,): c[s[j:j + size]].append(j)
        here = sorted(ways[i].values(), key=lambda w: w[0]); best = here[0][0]
        lit = [w for w in here if w[2] == 0][:KEEP]; rep = [w for w in here if w[2] == 1][:KEEP]
        ways[i] = lit + rep
        if i == n: break
        for w in rep:                                  # literals begin
            offer(i + 1, (w[0] + (1 if w[4] else 0) + G[1] + 8, w[1], 0, i, w, 1))
        for w in lit:                                  # one more
            l = i - w[3]; offer(i + 1, (w[0] + G[l + 1] - G[l] + 8, w[1], 0, w[3], w[4], l + 1))
            d = w[1]                                   # the same distance again
            if d and s[i] == s[i - d]:
                l = 1
                while i + l < n and s[i + l] == s[i + l - d]: l += 1
                for m in {l, l - 1, l - 2, (1 << l.bit_length() - 1), (1 << l.bit_length() - 1) - 1} if l > 12 else range(1, l + 1):
                    if m > 0: offer(i + m, (w[0] + 1 + G[m], d, 1, 0, w, m))
        if i == h: continue
        w = here[0]; near = {}                         # new distances, for each length the nearest
        for size, tries, c in chains:
            for j in reversed(c.get(s[i:i + size], ())[-tries:]):
                d = i - j
                if d in near or d > 65536: continue
                l = size
                while i + l < n and s[j + l] == s[i + l]: l += 1
                near[d] = l
        got = 1
        for d, l in sorted(near.items()):
            if l <= got and l < 24: continue
            cost = w[0] + 1 + G[(d - 1 >> 8) + 1] + 8
            for m in range(got + 1, l + 1) if l < 40 else {l, l - 1, l - 2} | set(range(got + 1, 24)): offer(i + m, (cost + G[m - 1], d, 1, 0, w, m))
            got = max(got, l)
    w = min(ways[n], key=lambda w: w[0]); steps = []; i = n
    while w[4]:
        steps.append((w[2], w[1], w[5], i - w[5])); i -= w[5]; w = w[4]
    if i > h: steps.append((0, 0, i - h, h))
    steps.reverse(); assert steps[0][0] == 0
    out = bytearray(); at = 0; used = 8

    def bit(b):
        nonlocal at, used
        if used == 8: at = len(out); out.append(0); used = 0
        out[at] |= b << 7 - used; used += 1

    def gamma(v):
        for b in bin(v)[3:]: bit(1); bit(int(b))
        bit(0)
    last = 0; prev = 1
    for k, (kind, d, l, at_) in enumerate(steps):
        if kind == 0:
            if k: bit(0)
            gamma(l); out.extend(data[at_ - h:at_ - h + l])
        elif prev == 0 and d == last: bit(0); gamma(l)
        else: bit(1); gamma((d - 1 >> 8) + 1); out.append(d - 1 & 255); gamma(l - 1); last = d
        prev = kind
    bit(1); gamma(257)
    out = bytes(out); assert unpack(out, before)[0] == bytes(data); return out


def unpack(p, before=b''):
    """Also gives the least room, in bytes, that must lie between the end of the unpacked data and the end of the packed
    data when both share their memory."""
    out = [*before]; i = cur = left = 0; h = len(before); worst = -len(p)

    def bit():
        nonlocal i, cur, left
        if not left: cur = p[i]; i += 1; left = 8
        left -= 1; return cur >> left & 1

    def gamma():
        v = 1
        while bit(): v = 2 * v + bit()
        return v
    d = 0
    while True:
        n = gamma(); out += p[i:i + n]; i += n; worst = max(worst, len(out) - h - i); new = bit()
        while True:
            if new:
                q = gamma() - 1
                if q == 256: return bytes(out[h:]), worst - (len(out) - h - len(p))
                d = q * 256 + p[i] + 1; i += 1; n = gamma() + 1
            else: n = gamma()
            for _ in range(n): out.append(out[-d])
            worst = max(worst, len(out) - h - i); new = bit()
            if not new: break
