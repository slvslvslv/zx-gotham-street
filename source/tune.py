"""An original tune for the AY chip, compiled to what the player only has to copy.

The sound of every row (6 frames, a sixteenth at 125 beats a minute) is worked out here,
so the engine needs no note tables, envelopes or arpeggio code: each frame it copies
11 bytes to 11 registers. Equal rows are stored once."""

N = {n: i for i, n in enumerate(('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'))}
FRAMES = 6
KEY = 0                                            # cents: the tape's show plays the tune lower


def period(note, cents=0):
    n = N[note[:-1]] + 12 * int(note[-1]) - 57 + (cents + KEY) / 100  # semitones from A4
    return round(1773400 / 16 / (440 * 2 ** (n / 12)))


def up(note, k):
    v = N[note[:-1]] + 12 * int(note[-1]) + k
    return list(N)[v % 12] + str(v // 12)


def abc(p, v): return bytes((p & 255, p >> 8, v))                     # a frame of channel B or C
def drum(p, noise, mix, v): return bytes((p & 255, p >> 8, noise, mix, v))


TONE, BOTH, HISS = 0x38, 0x30, 0x31                                   # mixer: channel A tone, tone and noise, noise


def bass(note, kind):
    p = period(note); v = (13, 13, 12, 11, 10, 9)
    if kind == 'kick': return b''.join([drum(q, 0, TONE, w) for q, w in ((330, 15), (560, 15), (900, 14), (1500, 13))] + [drum(p, 0, TONE, 12), drum(p, 0, TONE, 11)])
    if kind == 'hat': return b''.join([drum(p, 1, BOTH, 12)] + [drum(p, 0, TONE, w) for w in v[1:]])
    if kind == 'snare': return b''.join([drum(300, 6, BOTH, 15), drum(380, 9, BOTH, 14)] + [drum(p, 11, HISS, w) for w in (13, 11, 9, 7)])
    if kind == 'low': return b''.join(drum(p, 0, TONE, w) for w in (8, 7, 6, 5, 4, 3))
    return b''.join(drum(p, 0, TONE, w) for w in v)


CHORDS = {'Am': ('A', 'A2', ('A4', 'C5', 'E5')), 'F': ('F', 'F2', ('A4', 'C5', 'F5')), 'G': ('G', 'G2', ('G4', 'B4', 'D5')),
          'E': ('E', 'E2', ('G#4', 'B4', 'E5')), 'C': ('C', 'C3', ('G4', 'C5', 'E5')), 'Dm': ('D', 'D3', ('A4', 'D5', 'F5'))}
SONG = [  # chord, melody as note:sixteenths
    ('Am', 'A4:3 C5:3 E5:2 D5:2 C5:2 B4:2 C5:2'), ('Am', 'A4:6 E4:2 A4:2 B4:2 C5:2 D5:2'),
    ('F', 'C5:3 A4:3 F5:2 E5:2 D5:2 C5:2 A4:2'), ('G', 'B4:6 G4:2 B4:2 C5:2 D5:2 B4:2'),
    ('Am', 'A4:3 C5:3 E5:2 D5:2 C5:2 B4:2 C5:2'), ('Am', 'A4:3 E5:3 A5:4 G5:2 E5:2 D5:2'),
    ('F', 'F5:3 E5:3 D5:2 C5:3 D5:3 C5:2'), ('E', 'B4:4 E5:4 G#4:4 B4:4'),
    ('C', 'E5:6 G5:4 E5:2 D5:2 C5:2'), ('G', 'D5:6 B4:4 G4:2 A4:2 B4:2'),
    ('Dm', 'F5:6 A5:4 F5:2 E5:2 D5:2'), ('Am', 'E5:8 C5:2 D5:2 E5:2 G5:2'),
    ('F', 'A5:4 G5:2 F5:2 E5:4 F5:4'), ('C', 'G5:4 E5:4 C5:4 E5:4'),
    ('Dm', 'D5:3 E5:3 F5:2 A5:3 F5:3 D5:2'), ('E', 'E5:4 D5:2 B4:2 G#4:2 B4:2 E5:4')]
BASS = ['kick', 'low', 'hat', 'low', 'snare', 'low', 'oct', 'hat', 'kick', 'low', 'kick', 'low', 'snare', 'low', 'oct', 'hat']
FILL = ['kick', 'low', 'hat', 'low', 'snare', 'low', 'oct', 'hat', 'kick', 'low', 'snare', 'low', 'snare', 'snare', 'snare', 'snare']
ARP = '# - . # - . # - # - . # - . # -'.split()       # loud, going down, almost gone


def lead(note, k, n):
    p = period(note)
    if k == 0: return b''.join((abc(period(note, -60), 11), abc(p, 14), abc(p, 14), abc(p, 13), abc(p, 13), abc(p, 12)))
    if k == n - 1 and n > 2: return b''.join(abc(p, v) for v in (9, 8, 7, 6, 5, 4))
    d = max(1, p // 110)                              # the held part swings a little
    return b''.join(abc(p + x * d, 12 - (i > 2)) for i, x in enumerate((0, 1, 1, 0, -1, -1)))


def arp(notes, how):
    v = {'#': (11, 11, 10, 10, 9, 9), '-': (8, 8, 7, 7, 6, 6), '.': (5, 5, 4, 4, 3, 3)}[how]
    return b''.join(abc(period(notes[i % 3]), v[i]) for i in range(FRAMES))


def compile_tune(put):
    """put(bytes) stores something and returns its address. Returns the addresses of the three
    channels' lists of bars, and the length."""
    known = {}
    def once(d):
        if d not in known: known[d] = put(d)
        return known[d]
    w = lambda v: bytes((v & 255, v >> 8))
    seq = [[], [], []]
    for bar, (ch, mel) in enumerate(SONG):
        _, root, notes = CHORDS[ch]
        kinds = FILL if bar % 8 == 7 else BASS
        rows = [[bass(up(root, 12) if k in ('oct', 'hat') else root, k) for k in kinds], [arp(notes, h) for h in ARP], []]
        for m in mel.split():
            note, n = m.split(':'); rows[2] += [lead(note, k, int(n)) for k in range(int(n))]
        assert len(rows[2]) == 16, (bar, len(rows[2]))
        for c in range(3): seq[c].append(once(b''.join(w(once(r)) for r in rows[c])))
    return [once(b''.join(w(a) for a in s) + b'\0\0') for s in seq]


if __name__ == '__main__':
    n = [0]
    def put(d): n[0] += len(d); return n[0]
    compile_tune(put); print('tune:', n[0], 'bytes,', len(SONG) * 16 * FRAMES / 50.02, 'seconds')
