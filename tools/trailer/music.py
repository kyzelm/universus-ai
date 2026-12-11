"""A 30 s fighting-game theme: A harmonic minor, 160 BPM, Am-F-G-E. usage: music.py out.wav drop_s end_s"""
import sys
import wave

import numpy as np

SR = 44100
BPM = 160
BEAT = 60 / BPM
BAR = 4 * BEAT
LENGTH = 30.0
out, DROP, END = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])

mix = np.zeros(int(SR * (LENGTH + 2)))
# Guitar and bass go through their own lowpass, applied once at the end.
gtr = np.zeros_like(mix)
low = np.zeros_like(mix)
rng = np.random.default_rng(7)


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def env(n, a=0.004, r=0.05):
    e = np.minimum(1, np.arange(n) / SR / a)
    tail = min(n, int(r * SR))
    e[n - tail :] *= np.linspace(1, 0, tail)
    return e


def lowpass(x, k):
    """One-pole lowpass; k near 1 is darker."""
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += (1 - k) * (v - acc)
        y[i] = acc
    return y


def add(at, w, gain, bus=None):
    bus = mix if bus is None else bus
    i = int(at * SR)
    if 0 <= i < len(bus):
        w = w[: len(bus) - i]
        bus[i : i + len(w)] += w * gain


def saw(note, dur, detune=0.0):
    n = int(dur * SR)
    t = np.arange(n)
    return 2 * ((t * hz(note) * (1 + detune) / SR) % 1) - 1


def pulse(note, dur, duty=0.5, vib=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Vibrato that comes in after the attack, like a held brass note.
    f = hz(note) * (1 + vib * np.minimum(1, t / 0.25) * np.sin(2 * np.pi * 5.5 * t))
    ph = np.cumsum(f) / SR % 1
    return np.where(ph < duty, 1.0, -1.0) * env(n, a=0.01, r=0.04)


def power(note, dur):
    """A distorted root-fifth-octave chord, the guitar of the track."""
    w = sum(saw(note + i, dur, d) for i, d in ((0, 0), (0, 0.004), (7, -0.003), (12, 0.002)))
    return np.tanh(2.5 * w) * env(len(w), r=0.02)


def bass(note, dur):
    w = saw(note, dur) + saw(note, dur, 0.006)
    return np.tanh(1.8 * w) * env(len(w), r=0.015)


def thump(f0, dur, decay):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 2 * np.exp(-t * 40))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * decay)


def noise(dur, decay):
    n = int(dur * SR)
    return rng.uniform(-1, 1, n) * np.exp(-np.arange(n) / SR * decay)


kick = thump(50, 0.25, 14)
snare = noise(0.22, 16) * 0.8 + thump(190, 0.22, 30) * 0.6
hat = np.diff(noise(0.035, 140), prepend=0)
crash = np.diff(noise(1.8, 2.2), prepend=0)
taiko = thump(70, 0.6, 7) + noise(0.6, 60) * 0.3

# Am, F, G, E: the E major is the harmonic minor's pull back home.
CHORDS = [45, 41, 43, 40]
GALLOP = [0, 0, 12, 0, 0, 12, 0, 12, 0, 0, 12, 0, 7, 12, 7, 12]
# Per bar, (beat, midi, beats): a call that climbs, an answer that falls back to the E.
LEAD = [
    [(0, 69, 1), (1, 72, 0.5), (1.5, 76, 0.5), (2, 81, 1.5), (3.5, 80, 0.5)],
    [(0, 77, 1.5), (1.5, 76, 0.5), (2, 74, 1), (3, 72, 1)],
    [(0, 71, 1), (1, 74, 0.5), (1.5, 79, 0.5), (2, 77, 1), (3, 76, 1)],
    [(0, 76, 1.5), (1.5, 74, 0.5), (2, 72, 0.5), (2.5, 71, 0.5), (3, 68, 1)],
]

# The intro: taiko hits that speed up, a swelling chord and a riser into the drop.
beats_in = int(round(DROP / BEAT))
for b in range(beats_in):
    add(b * BEAT, taiko, 0.55)
    if b >= beats_in - 4:
        add(b * BEAT + BEAT / 2, taiko, 0.45)
    if b >= beats_in - 2:
        for q in (0.25, 0.75):
            add(b * BEAT + q * BEAT, taiko, 0.4)
n = int(DROP * SR)
swell = power(45, DROP) * np.linspace(0, 1, n) ** 2
add(0, swell, 0.35, gtr)
add(DROP - BAR, rng.uniform(-1, 1, int(BAR * SR)) * np.linspace(0, 1, int(BAR * SR)) ** 3, 0.25)

bar = 0
t0 = DROP
while t0 < END - 1e-6:
    root = CHORDS[bar % 4]
    phrase = bar // 4
    # Gallop bass in 16ths.
    for s, off in enumerate(GALLOP):
        add(t0 + s * BEAT / 4, bass(root - 12 + off, BEAT / 4 * 0.85), 0.2, low)
    # Guitar chugs: accents on 1, the and of 2, and 4, muted eighths between.
    for e in range(8):
        accent = e in (0, 3, 6)
        dur = BEAT * (0.9 if accent else 0.22)
        add(t0 + e * BEAT / 2, power(root + 12, dur), 0.16 if accent else 0.08, gtr)
    # Drums: four on the floor, backbeat, sixteenth hats, crash on each phrase.
    for b in range(4):
        add(t0 + b * BEAT, kick, 0.75)
        for q in range(4):
            add(t0 + (b + q / 4) * BEAT, hat, 0.03 if q % 2 else 0.05)
    for b in (1, 3):
        add(t0 + b * BEAT, snare, 0.32)
    if bar % 4 == 0:
        add(t0, crash, 0.18)
    if bar % 4 == 3:
        # Snare roll into the next phrase.
        for q in range(8):
            add(t0 + 3 * BEAT + q * BEAT / 8, snare, 0.1 + q * 0.025)
    # The lead, an octave up and doubled from the third phrase on.
    up = 12 if phrase >= 2 else 0
    for off, note, beats in LEAD[bar % 4]:
        d = beats * BEAT * 0.95
        add(t0 + off * BEAT, pulse(note + up - 12, d, 0.5, 0.008), 0.1)
        if phrase >= 1:
            add(t0 + off * BEAT, pulse(note + up - 24, d, 0.25, 0.008), 0.05)
    bar += 1
    t0 += BAR

# The end card: one big hit on A minor, held and dying away.
hold = LENGTH - END
add(END, kick, 0.9)
add(END, crash, 0.3)
add(END, taiko, 0.6)
for note, g in ((33, 0.2), (45, 0.18), (57, 0.12)):
    w = power(note, hold)
    add(END, w * np.exp(-np.arange(len(w)) / SR * 1.1), g, gtr)
for note in (69, 72, 76):
    w = pulse(note, hold, 0.5, 0.01)
    add(END, w * np.exp(-np.arange(len(w)) / SR * 1.3), 0.035)

# About 2.5 kHz for the guitar and 1 kHz for the bass.
mix += lowpass(lowpass(gtr, 0.7), 0.7) + lowpass(lowpass(low, 0.87), 0.87)
mix = mix[: int(SR * LENGTH)]
mix = np.tanh(1.2 * mix / np.abs(mix).max()) / np.tanh(1.2)
pcm = (mix * 0.95 * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
