"""A stopwatch for show.asm. It follows the program from each `clock` and knows the time of every instruction, whichever way
the program goes. Its own words, which become instructions:
    clock n     the time is n here (the start of a routine: 0 is the start of a slot)
    until n     waits until the time is n
    wait n      waits for n T
    slot        ends this slot and begins the next one: the border, a moment of the tape; then the time is 47
    done        ends the last slot of a routine
    hearit      in the last lines of the frame, where time is not so strict: a moment of the tape every 256 T or so
Waiting may change A and the flags."""
import re
R8 = '(a|b|c|d|e|h|l)'; I8 = r'(ixh|ixl|iyh|iyl)'; RR = '(bc|de|hl|sp)'; N = r'[^()]+|\(.*\)[^()]+|[^()]+\(.*'
TABLE = [(p, t) for p, t in (
    (r'(nop|exx|di|ei|cpl|scf|rlca|rrca|rla|rra|halt|ex de,hl|jp \(hl\))', 4), (f'ld {R8},{R8}', 4), (f'(inc|dec) {R8}', 4), (f'(add a,|sub |and |or |xor |cp ){R8}', 4),
    (f'(inc|dec) {RR}', 6), (r'(inc|dec) \(hl\)', 11), (f'add hl,{RR}', 11), (f'sbc hl,{RR}', 15), (r'(add a,|sub |and |or |xor |cp )\(hl\)', 7), (f'(inc|dec) {I8}', 8),
    (f'ld {R8},\\(hl\\)', 7), (f'ld \\(hl\\),{R8}', 7), (r'ld a,\((bc|de)\)', 7), (r'ld \((bc|de)\),a', 7), (r'ld \(iy\+\d\),a', 19), (f'ld a,{I8}', 8), (f'ld {I8},a', 8), (f'(xor|cp|or|and) {I8}', 8),
    (f'(bit|res|set) \\d,{R8}', 8), (r'bit \d,\(hl\)', 12), (r'ldi', 16), (r'outi', 16), (r'out \(c\),' + R8, 12), (r'out \(0FEh\),a', 11), (r'in a,\(0FEh\)', 11), (r'pop af', 10), (r'pop (bc|de|hl)', 10), (r'push (af|bc|de|hl)', 11),
    (r'ld a,\([^()]*\)', 13), (r'ld \([^()]*\),a', 13), (r'ld hl,\([^()]*\)', 16), (r'ld \([^()]*\),hl', 16), (r'ld (bc|de|sp),\([^()]*\)', 20), (r'ld \([^()]*\),(bc|de|sp)', 20),
    (r'ld \(hl\),.+', 10), (f'ld {I8},.+', 11), (f'ld {RR},.+', 10), (f'ld {R8},.+', 7), (r'(add a,|sub |and |or |xor |cp ).+', 7))]
WORDS = {'slot': ['exx', 'pop af', 'out (0FEh),a', 'in a,(0FEh)', 'ld (de),a', 'inc e', 'exx'], 'hearit': ['exx', 'in a,(0FEh)', 'ld (de),a', 'inc e', 'exx'], 'done': ['ret']}


def time(op):
    for p, t in TABLE:
        if re.fullmatch(p, op): return t
    raise ValueError('no time known for: ' + op)


def pad(n, strict=True):
    """Instructions that take n T; only A and the flags may change."""
    best = {0: []}
    for t in range(1, min(n, 60) + 1):
        for c, i in ((12, 'jr $+2'), (10, 'jp $+3'), (4, 'nop'), (7, 'ld a,0')):
            if t - c in best and not (c == 7 and 'ld a,0' in best[t - c]) and (t not in best or len(best[t - c]) + 1 < len(best[t])): best[t] = best[t - c] + [i]
    if n in best and len(best[n]) < 4: return best[n]
    for k in range((n - 2) // 16, 0, -1):              # ld a,k / dec a / jr nz: 16 k + 2
        if n - 16 * k - 2 in best: return ['ld a,%d' % k, 'dec a', 'jr nz,$-1'] + best[n - 16 * k - 2]
    if n in best: return best[n]
    if strict: raise ValueError('cannot wait for %d T' % n)
    return pad(n - 1, False) if n > 0 else []


def expand(src):
    lines = []; labels = {}; macros = {}; inside = None
    for k, raw in enumerate(src.split('\n')):
        text = raw.split(';')[0].rstrip(); m = re.match(r'(\w+):', text); rest = text[m.end():].strip() if m else text.strip()
        if m: labels[m[1]] = k
        q = rest.split()
        if len(q) > 1 and q[1] == 'macro': macros[q[0]] = inside = []; rest = ''
        elif rest == 'endm': inside = None; rest = ''
        elif inside is not None: inside.append(time(rest) if rest else 0); rest = ''
        lines.append((m[0] if m else '', rest, raw))
    seen = {}; todo = [(k, int(op.split()[1])) for k, (_, op, _) in enumerate(lines) if op.startswith('clock ')]
    def err(k, s): raise SystemExit('show.asm line %d, %s: %s' % (k + 1, lines[k][2].strip(), s))
    while todo:
        k, t = todo.pop()
        while True:
            _, op, _ = lines[k]
            if op:
                old = seen.setdefault(k, set())
                if t in old: break
                old.add(t); word = op.split()[0]
                if word == 'clock': t = int(op.split()[1])
                elif word == 'until': t = int(op.split()[1]) if t <= int(op.split()[1]) else err(k, 'already %d' % t)
                elif word == 'wait': t += int(op.split()[1])
                elif word == 'slot': t = 47 if t <= 224 else err(k, 'already %d' % t)
                elif word == 'hearit': t = 15 if t <= 262 else err(k, 'already %d' % t)
                elif word == 'done': break
                elif word in macros: t += sum(macros[word])
                elif word in ('stop', 'halt'): break
                elif word in ('jp', 'jr') and op != 'jp (hl)':
                    where = op[2:].strip().split(','); to = labels.get(where[-1]) or err(k, 'where is that?'); near = word == 'jr'
                    todo.append((to, t + (12 if near else 10)))
                    if len(where) == 1: break
                    t += 7 if near else 10
                elif op == 'jp (hl)' or word == 'ret': break
                else:
                    try: t += time(op)
                    except ValueError as e: err(k, str(e))
            k += 1
    out = []
    for k, (label, op, raw) in enumerate(lines):
        word = op.split()[0] if op else ''
        if word in ('clock', 'stop'): out.append(label); continue
        if word not in ('until', 'wait', 'slot', 'hearit', 'done'): out.append(raw); continue
        ts = seen.get(k); goal = dict(slot=224, hearit=241, done=218).get(word)
        if goal is None: goal = int(op.split()[1])
        if word == 'wait': n = goal
        elif ts is None: err(k, 'nothing leads here')
        else:
            if len(ts) > 1 and word != 'hearit': err(k, 'comes at different times: %s' % sorted(ts))
            n = goal - max(ts)
        try: q = pad(max(n, 0), word != 'hearit')
        except ValueError as e: err(k, str(e))
        out.append(label); out += ['        ' + i for i in q + WORDS.get(word, [])]
    return '\n'.join(out), {k: v for k, v in seen.items() if len(v) > 1}
