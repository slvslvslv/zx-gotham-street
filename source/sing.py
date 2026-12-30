"""The tape sings. In the ROM's tape format a 0 is one wave of 1710 T and a 1 is one of 3420 T: a unit and two units. Ones and
zeros that come again after k units sound like a note of 2074 / k Hz, and 4, 5, 6, 8, 10 and 12 units happen to make a chord:
F minor, a little flat. That is why the show plays the game's tune in this key. These bytes are nothing but the notes of
that tune's melody, or of a second voice where the tape can't sing it. The loader takes them for data and puts them in front of a block, where the memory is still free."""
import random
import tune

UNIT, FRAME = 1710, 70908
CENTS = -416                                       # from the tune's A minor to the tape's F minor


def cells(n, how):
    """One wave of the note as bits: ones, then zeros; n units altogether. The more ones and zeros differ, the louder."""
    ones = {'loud': max(1, (n + 1) // 3), 'soft': max(1, n // 4)}[how]
    return [1] * ones + [0] * (n - 2 * ones)


def units(note):
    """The length of a note's wave in units, of two waves where only those are a whole number, or 0: the tape can't sing it."""
    k = 3546900 / UNIT / (440 * 2 ** ((number(note) - 57 + CENTS / 100) / 12))
    return round(k) if abs(k - round(k)) < .1 else round(2 * k) if abs(2 * k - round(2 * k)) < .1 else 0


def number(note): return tune.N[note[:-1]] + 12 * int(note[-1])


def melody():
    """For each row of the tune what the tape sings and whether a note begins there. Where it can't sing a note (the sound chip
    has to), it sings the next lower one of the chord."""
    out = []
    for chord, line in tune.SONG:
        for m in line.split():
            note, n = m.split(':'); v = number(note); name = lambda v: list(tune.N)[v % 12] + str(v // 12)
            while not units(name(v)) or v < number(note) and v % 12 not in [number(c) % 12 for c in tune.CHORDS[chord][2]]: v -= 1
            out += [(name(v), k == 0) for k in range(int(n))]
    return out


def sing(first, count, wait=0):
    """The bytes for `count` rows of the melody from row `first` on, after `wait` units."""
    r = random.Random(first); mel = melody(); bits = [0] * wait; now = 0; row = 0; at = lambda row: row * tune.FRAMES * FRAME / UNIT
    while row < count:
        note = mel[(first + row) % len(mel)][0]; n = 1
        while row + n < count and not mel[(first + row + n) % len(mel)][1]: n += 1
        k = units(note); start, end = at(row), at(row + n); row += n
        waves = [k // 2, k - k // 2] if k % 2 and abs(3546900 / UNIT / (440 * 2 ** ((number(note) - 57 + CENTS / 100) / 12)) - k / 2) < .1 else [k]
        while now < start + 10: b = r.random() < .5; bits.append(int(b)); now += 1 + b              # the attack: noise
        rest = end - (42 if n > 1 else 20)
        while now < rest - 1:
            for w in waves: bits += cells(w, 'loud' if now < start + (end - start) * .7 else 'soft')
            now += k
        while now < end - 1: bits.append(1); now += 2                                            # a breath
    bits += [0] * (-len(bits) % 8)
    return bytes(sum(b << 7 - i for i, b in enumerate(bits[k:k + 8])) for k in range(0, len(bits), 8))


def length(d): return sum(8 + bin(x).count('1') for x in d) * UNIT      # T


if __name__ == '__main__':
    for a, n in ((0, 64), (64, 32), (100, 32)): d = sing(a, n); print(a, n, len(d), 'bytes', round(length(d) / 3546900, 2), 's')
