"""Beeper effects. The wall's code sets the speaker 80 times, 456 T apart (7778 a second), for
10 of every 20 milliseconds. A frame of an effect is those 80 bits, stored as the PUSHes that
write them into the table the wall reads: 40 instructions of 11 T for two bits each."""
import math, random
RATE = 3546900 / 456
POINTS = 80
PUSH = {(0, 0): 0xE5, (1, 1): 0xD5, (1, 0): 0xC5, (0, 1): 0xF5}       # HL = 0, DE = both, BC and AF = one of two


def tone(freqs, duty=.5):
    """One frequency for each frame, gliding between them."""
    ph, out = 0, []
    for i, f in enumerate(freqs[:-1]):
        fr = []
        for k in range(POINTS):
            ph = (ph + f * (freqs[i + 1] / f) ** (k / POINTS) / RATE) % 1; fr.append(int(ph < duty))
        out.append(fr)
    return out


def noise(holds, duty, seed=5):
    """Noise that gets lower (longer holds) and, with shorter pulses, softer."""
    rnd = random.Random(seed); out = []
    for h, d in zip(holds, duty):
        fr = []
        while len(fr) < POINTS:
            n = max(1, round(h * rnd.uniform(.6, 1.4))); on = max(1, round(n * d))
            fr += [1] * on + [0] * (n - on) if rnd.random() < .7 else [0] * n
        out.append(fr[:POINTS])
    return out


EFFECTS = [('swing', noise([2, 3, 4], [.25, .3, .2], 3)),              # least important first
           ('jump', tone([260, 330, 420, 540, 700], .2)),
           ('spit', tone([1300, 900, 1100, 600, 800, 400], .3)),
           ('fire', noise([2, 4, 8, 13], [.8, .6, .4, .2], 9)),
           ('thud', noise([14, 18, 24], [.7, .5, .3], 7)),
           ('bonus', tone([700, 700, 930, 930, 1400, 1400, 1400], .25)),
           ('hit', noise([3, 6, 10], [.8, .7, .4], 4)),
           ('heavy', noise([2, 4, 7, 11, 16, 20], [.8, .8, .7, .6, .5, .3], 5))]


def code(bits, back):
    """PUSH works downwards, so the last pair comes first."""
    return bytes(PUSH[bits[i], bits[i + 1]] for i in range(POINTS - 2, -1, -2)) + b'\xC3' + bytes((back & 255, back >> 8))
