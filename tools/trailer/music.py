"""A 30 s chiptune for the trailer: A minor, 150 BPM, i-VI-III-VII. usage: music.py out.wav drop_s end_s"""
import sys
import wave

import numpy as np

SR = 44100
BPM = 150
BEAT = 60 / BPM
BAR = 4 * BEAT
LENGTH = 30.0
out, DROP, END = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])

mix = np.zeros(int(SR * (LENGTH + 1)))
rng = np.random.default_rng(7)


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def env(n, a=0.005, r=0.08):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a)
    tail = int(r * SR)
    if n > tail:
        e[-tail:] *= np.linspace(1, 0, tail)
    return e


def add(at, wave_, gain):
    i = int(at * SR)
    if i >= len(mix):
        return
    w = wave_[: len(mix) - i]
    mix[i : i + len(w)] += w * gain


def pulse(note, dur, duty=0.25):
    n = int(dur * SR)
    ph = (np.arange(n) * hz(note) / SR) % 1
    return np.where(ph < duty, 1.0, -1.0) * env(n)


def tri(note, dur):
    n = int(dur * SR)
    ph = (np.arange(n) * hz(note) / SR) % 1
    return (4 * np.abs(ph - 0.5) - 1) * env(n, r=0.03)


def kick():
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    f = 150 * np.exp(-t * 30) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 18)


def noise(dur, decay):
    n = int(dur * SR)
    return rng.uniform(-1, 1, n) * np.exp(-np.arange(n) / SR * decay)


# Am, F, C, G as (root, chord tones).
CHORDS = [(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [55, 60, 64]), (43, [55, 59, 62])]
# Two-bar phrases, (beat offset, midi, beats), over the four chords.
LEAD = [
    [(0, 69, 1.5), (1.5, 72, 0.5), (2, 71, 1), (3, 69, 0.5), (3.5, 67, 0.5)],
    [(0, 65, 1.5), (1.5, 69, 0.5), (2, 72, 2)],
    [(0, 67, 1), (1, 72, 1), (2, 76, 1.5), (3.5, 74, 0.5)],
    [(0, 74, 2), (2, 71, 1), (3, 67, 1)],
]

bars = int(END / BAR) + 1
for b in range(bars):
    t0 = b * BAR
    root, tones = CHORDS[b % 4]
    loud = t0 >= DROP - 1e-6
    # Arpeggio in 16ths, from the start.
    for s in range(16):
        t = t0 + s * BEAT / 4
        if t >= END:
            break
        add(t, pulse(tones[s % 3] + 12, BEAT / 4 * 0.9, 0.125), 0.05 if loud else 0.07)
    if not loud:
        # Before the drop: a held bass note and a rising noise sweep into it.
        add(t0, tri(root, BAR), 0.25)
        continue
    for e in range(8):
        t = t0 + e * BEAT / 2
        if t >= END:
            break
        add(t, tri(root + (12 if e % 2 else 0), BEAT / 2 * 0.95), 0.32)
        add(t, noise(0.04, 120), 0.05)  # hat
    for k in (0, 1.5, 2):
        if t0 + k * BEAT < END:
            add(t0 + k * BEAT, kick(), 0.6)
    for sn in (1, 3):
        if t0 + sn * BEAT < END:
            add(t0 + sn * BEAT, noise(0.15, 25), 0.18)
    # The lead, an octave up in the second half.
    up = 12 if t0 >= DROP + 4 * BAR else 0
    for off, note, beats in LEAD[b % 4]:
        t = t0 + off * BEAT
        if t < END:
            add(t, pulse(note + up, beats * BEAT * 0.95, 0.25), 0.07)

# Build into the drop.
n = int(BAR * SR)
add(DROP - BAR, rng.uniform(-1, 1, n) * np.linspace(0, 1, n) ** 2, 0.12)

# The end card: crash and a held Am that fades out.
add(END, noise(2.5, 2), 0.15)
add(END, kick(), 0.7)
for note in (45, 57, 60, 64, 69):
    w = pulse(note, LENGTH - END, 0.5) if note > 50 else tri(note, LENGTH - END)
    add(END, w * np.linspace(1, 0, len(w)) ** 1.5, 0.06 if note > 50 else 0.3)

mix = mix[: int(SR * LENGTH)]
mix /= np.abs(mix).max() * 1.1
pcm = (mix * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
