"""Flap's theme: Brazilian phonk played by an arcade sound chip. E phrygian, 29 frames a beat (124 BPM).
usage: phonk.py out.wav

The bars follow build.py's cut of the Flap trailer: 0 title, 2 the fights, 10 the poke before the super,
11 the kebab, 12 the slams, 13 the K.O., 14 the end card, 16 the last hit. Bar 12 has six beats: three
slams, then the music holds its breath while he lifts Relu for the last one."""
import sys
import wave

import numpy as np

SR = 44100
BEAT = 29 / 60
STEP = BEAT / 4
BAR = 4 * BEAT
DROP, POKE, KEBAB, SLAMS, KO, LAST, BARS = 2, 10, 11, 12, 13, 16, 17
LENGTH = BARS * BAR + 2 * BEAT
rng = np.random.default_rng(11)

N = int(SR * LENGTH)
drums, bass, bells, voice = (np.zeros(N + SR) for _ in range(4))
kicks = []  # when the sidechain ducks


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def secs(dur):
    return np.arange(int(dur * SR)) / SR


def add(bus, at, w, gain):
    i = int(at * SR)
    w = w[: len(bus) - i]
    bus[i : i + len(w)] += w * gain


def crush(x, bits, hold):
    """Fewer bits and a held sample: the chip's converter."""
    x = np.repeat(x[::hold], hold)[: len(x)]
    return np.round(x * 2 ** (bits - 1)) / 2 ** (bits - 1)


def band(x, lo, hi):
    """A brick-wall bandpass."""
    f = np.fft.rfft(x)
    k = np.fft.rfftfreq(len(x), 1 / SR)
    f[(k < lo) | (k > hi)] = 0
    return np.fft.irfft(f, len(x))


def square(f, t, duty=0.5):
    return np.where(np.cumsum(np.broadcast_to(f, t.shape)) / SR % 1 < duty, 1.0, -1.0)


def cowbell(note, dur=0.32):
    """The 808's cowbell is two square waves a fifth apart: a chip could always play it."""
    t = secs(dur)
    w = square(hz(note), t) + 0.7 * square(hz(note) * 1.4983, t)
    w *= 0.75 * np.exp(-t * 9) + 0.6 * np.exp(-t * 60)
    return crush(np.tanh(1.6 * w), 5, 3)


def sub(note, dur, slide=0):
    """The overdriven 808: clipped until small speakers hear it."""
    t = secs(dur)
    f = hz(note) * (1 + 1.5 * np.exp(-t * 45)) * 2 ** (slide / 12 * np.clip(t / dur * 2 - 1, 0, 1))
    w = np.tanh(5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.5))
    return crush(w, 6, 4) * np.minimum(1, (dur - t) / 0.01)


def noise(dur, decay, hold=1):
    t = secs(dur)
    n = np.sign(rng.uniform(-1, 1, len(t) // hold + 1)).repeat(hold)[: len(t)]
    return n * np.exp(-t * decay)


def tom(f0, dur=0.18):
    t = secs(dur)
    return np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.8 * np.exp(-t * 30))) / SR) * np.exp(-t * 16)


def shout(note, dur, vowel):
    """A sampled voice as an arcade board plays it: a buzz through the vowel's formants, 6 bits at 8 kHz."""
    t = secs(dur)
    f = hz(note) * (1 + 0.12 * np.exp(-t * 25) - 0.1 * np.clip(t / dur * 2 - 1, 0, 1))
    buzz = square(f, t, 0.12) + square(f * 1.007, t, 0.12) + 0.12 * rng.uniform(-1, 1, len(t))
    w = sum(g * band(buzz, c * 0.86, c * 1.16) for c, g in zip(vowel, (1, 0.9, 0.5)))
    w *= np.minimum(1, t / 0.008) * np.minimum(1, (dur - t) / 0.05)
    return crush(w / np.abs(w).max(), 6, 5)


EH, AH = (530, 1840, 2480), (730, 1150, 2440)
_t = secs(0.3)
KICK = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(48 * (1 + 5 * np.exp(-_t * 45))) / SR) * np.exp(-_t * 11))
CLAP = crush(sum(np.roll(noise(0.2, 28, 2), int(d * SR)) * (np.arange(int(0.2 * SR)) >= d * SR) for d in (0, 0.011, 0.023)) / 2, 4, 3)
HAT, OPEN = np.diff(noise(0.03, 130), prepend=0), np.diff(noise(0.16, 20), prepend=0)
CRASH = np.diff(noise(1.6, 2.6, 2), prepend=0)

# The funk beat: 3-3-4-2-4. The bass and the bells walk on it, the claps answer.
CLAVE = [0, 3, 6, 10, 12]
ROOTS = [28, 28, 29, 26]  # E E F D
RIFF = [
    {0: 76, 3: 76, 6: 79, 10: 77, 12: 76, 14: 74},
    {0: 76, 3: 76, 6: 79, 10: 77, 12: 76, 14: 71},
    {0: 77, 3: 77, 6: 84, 10: 81, 12: 79, 14: 77},
    {0: 79, 3: 77, 6: 76, 10: 74, 12: 72, 14: 71},
]


def at(bar, step=0):
    return bar * BAR + (2 * BEAT if bar >= KO else 0) + step * STEP


def kick(t, gain=1.0):
    add(drums, t, KICK, gain)
    kicks.append(t)


def riff(bar, gain, up=0):
    for s, n in RIFF[bar % 4].items():
        add(bells, at(bar, s), cowbell(n + up), gain)


def groove(bar, hard):
    """One bar of the beat; hard is four on the floor with everything on top."""
    root = ROOTS[bar % 4]
    for s in (0, 4, 8, 12) if hard else (0, 8, 10):
        kick(at(bar, s))
    for s in (3, 6, 12):
        add(drums, at(bar, s), CLAP, 0.55)
    for s, f in ((7, 210), (10, 160), (14, 210), (15, 250)):
        add(drums, at(bar, s), tom(f), 0.4)
    for s in range(16):
        add(drums, at(bar, s), HAT, 0.1 if s % 2 else 0.16)
    for s in (2, 6, 10, 14):
        add(drums, at(bar, s), OPEN, 0.16 if hard else 0.07)
    for s, e in zip(CLAVE, CLAVE[1:] + [16]):
        add(bass, at(bar, s), sub(root + (12 if s == 10 else 0), (e - s) * STEP * 0.95, 5 if s == 12 else 0), 1)
    riff(bar, 1)
    if hard:
        riff(bar, 0.35, 12)
    add(voice, at(bar, 3), shout(52, 0.14, EH), 0.5)
    add(voice, at(bar, 6), shout(52, 0.2, EH), 0.6)
    if bar % 2:
        add(voice, at(bar, 14), shout(55, 0.12, AH), 0.5)
        add(voice, at(bar, 15), shout(57, 0.12, AH), 0.55)


def roll(bar, first, gain, stop=15):
    """Claps that build into the next bar."""
    steps = np.arange(first, stop, 0.5)
    for k, s in enumerate(steps):
        add(drums, at(bar, s), CLAP, gain * (0.3 + 0.7 * k / len(steps)))


# Title: the riff through a cabinet in the next room; the name lands on bar 1.
riff(0, 0.5)
riff(1, 0.6)
bells[:] = band(bells, 300, 2200)
add(drums, at(1), CRASH, 0.5)
for s in (0, 3, 6, 10):
    kick(at(1, s), 0.9)
    add(bass, at(1, s), sub(28, 2.5 * STEP), 0.8)
roll(1, 8, 0.4)
add(voice, at(1, 12), shout(52, 0.2, EH), 0.8)
add(voice, at(1, 14), shout(57, 0.2, AH), 0.8)

for bar in range(DROP, POKE):
    groove(bar, hard=bar >= DROP + 4)
groove(POKE, hard=False)
roll(POKE, 8, 0.35)
for bar in range(KO, LAST):
    groove(bar, hard=True)
for bar in (DROP, DROP + 4, KO, KO + 1):
    add(drums, at(bar), CRASH, 0.6)

# The kebab: two bites, a shout as he throws it away, then the riff alone and a roll into the slams.
for f in (10, 26):
    add(drums, at(KEBAB) + f / 60, crush(noise(0.12, 25, 9) + 0.6 * noise(0.12, 40, 3), 3, 6), 0.5)
add(voice, at(KEBAB) + 50 / 60, shout(45, 0.6, AH), 1.1)
for s in (8, 10, 12, 14):
    add(bells, at(KEBAB, s), cowbell(RIFF[3][14] + (s - 8) // 2), 0.8)
roll(KEBAB, 8, 0.6)

# Three slams, each one a kick, the 808 and the crowd; then a riser under the lift.
for b, n in enumerate((28, 28, 29)):
    kick(at(SLAMS, 4 * b), 1.3)
    add(drums, at(SLAMS, 4 * b), CRASH, 0.5)
    add(bass, at(SLAMS, 4 * b), sub(n, BEAT * 0.95), 1.2)
    add(voice, at(SLAMS, 4 * b), shout(52 + n - 28, 0.25, EH), 0.9)
t = secs(3 * BEAT)
rise = square(hz(64) * 2 ** (t / t[-1]), t, 0.25) * np.linspace(0, 1, len(t)) ** 2
add(bells, at(SLAMS, 12), crush(rise, 5, 4), 0.5)
roll(SLAMS, 14, 0.7, 23)

# The last hit rings out.
kick(at(LAST), 1.2)
add(drums, at(LAST), CRASH, 0.9)
add(bass, at(LAST), sub(28, BAR * 0.9), 1.1)
for n in (64, 76, 79):
    add(bells, at(LAST), cowbell(n, 1.2), 0.7)
add(voice, at(LAST), shout(45, 0.5, EH), 0.9)

# An echo on the bells and the voice, three sixteenths apart.
d = int(3 * STEP * SR)
for bus in (bells, voice):
    dry = bus.copy()
    bus[d:] += 0.28 * dry[:-d]
    bus[2 * d :] += 0.1 * dry[: -2 * d]

# The kick pushes everything else down: phonk's pump.
duck = np.ones_like(bells)
for t in kicks:
    i, w = int(t * SR), secs(0.22)
    duck[i : i + len(w)] = np.minimum(duck[i : i + len(w)], (0.35 + 0.65 * w / 0.22)[: len(duck) - i])
mix = 0.6 * drums + duck * (0.22 * bass + 0.42 * bells + 0.5 * voice)

# The tape stops when he bites: the first beat of the kebab bar is the bar before, slowing to nothing.
i, n = int(at(KEBAB) * SR), int(BEAT * SR * 0.9)
pos = np.cumsum(np.linspace(1, 0, n) ** 1.5)
tape = np.interp(pos, np.arange(n), mix[i - int(BAR * SR) :][:n]) * np.linspace(1, 0.3, n)
mix[i : i + n] = mix[i : i + n] + 0.8 * tape

mix = mix[:N]
mix = np.tanh(1.5 * mix)  # driven into the red on purpose
mix = 0.75 * mix + 0.25 * crush(mix, 8, 2)
mix /= np.abs(mix).max()
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 0.95 * 32767).astype(np.int16).tobytes())
