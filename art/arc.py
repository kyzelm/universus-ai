"""Paints the nerve-fibre trails of Kai's hooks into their PixelLab clips and writes them to art/kai/ (D182).

uv run --with pillow python art/arc.py
"""

import json
import math
from functools import cache
from pathlib import Path
from typing import NamedTuple

import pixellab as P
from PIL import Image

KAI = Path(__file__).parent.parent / "data/characters/00-shoto.json"
DARK, LINE, HOT, CORE = (92, 40, 190, 255), (150, 84, 255, 255), (214, 186, 255, 255), (255, 255, 255, 255)

HOOK = "126d40ab-f95f-4322-8c9f-a5df9ded9339"
LOW = "912fe00f-c1ba-4554-8839-579ee8823b74"
POWER = "d66beb68-62e0-4008-adb9-d107a01afc68"
SWING = "b92104d9-87b0-411c-a5fc-361efc770693"  # drawn from the coil of POWER to its lunge
LUNGE = "a5a7877c-218b-42c2-b439-d4a6bff54dac"
AIR = "bdec6963-089f-4f91-bdb9-88d602ee35d5"


class Trail(NamedTuple):
    """A flat loop seen nearly edge on, in pixels of the drawing; hold is how many frames each fading drawing lasts."""

    x: int
    y: int
    length: int
    height: int
    slope: float
    hold: int = 1


class Clip(NamedTuple):
    """Frames of one PixelLab job: where the fist still glows, or struck, with its painted swoosh taken out."""

    job: str
    struck: bool = False
    shift: int = 0
    fill: int | None = None  # the frame of the job that shows what its swoosh covers
    clear: int = 0  # glow left of this column is dropped


# Per move: its trail, its clips by letter, and one body drawing per game frame as startup | active | recovery.
MOVES = {
    "5LK": (
        Trail(131, 60, 52, 13, 0.16),
        {"w": Clip(HOOK), "s": Clip(HOOK, True)},
        "w1 w1 w2 w3 w3 s4|s4 s4 s5|s5 s6 s6 s7 s7 s8 s8 s10 s11 s11 s12",
    ),
    "5MK": (
        Trail(152, 101, 50, 11, 0.74),
        {"w": Clip(LOW), "s": Clip(LOW, True, fill=9)},
        "w1 w1 w2 w2 w2 w2 w3 w3 s4|s4 s4 s5|s5 s6 s6 s7 s7 s8 s8 s9 s9 s10 s10 s11 s11 s11 s12",
    ),
    "5HK": (
        Trail(137, 51, 52, 19, 0.06, 2),
        {
            "w": Clip(POWER),
            "g": Clip(POWER, clear=45),
            "m": Clip(SWING),
            "l": Clip(LUNGE),
            "s": Clip(POWER, True, -20, fill=8),
            "e": Clip(POWER, True, -12),
        },
        "w1 w1 w1 w2 w2 w2 w2 w3 w3 g3 g3 g3 g3 m1 m3 m5 m6 m7 m8 m10|m11 m12 l5|"
        "l6 l7 s6 s6 s7 s7 s7 s8 s8 s9 s9 s10 s10 e11 e11 e11 e12",
    ),
    "jHP": (
        Trail(130, 82, 54, 17, 0.3),
        {"w": Clip(AIR), "s": Clip(AIR, True, -8, fill=8)},
        "w1 w1 w2 w2 w2 w2 w2 s6|s6 s6 s7 s7 s8|s8 s9 s9 s10 s10 s11 s11 s12 s12 s12 s12 s12",
    ),
}

# Strands from the outer edge in: depth, start, end, the drawing it is gone by.
STRANDS = [
    (0, 0.98, -0.95, 9),
    (0.07, 0.9, -0.9, 9),
    (0.14, 0.8, -0.78, 8),
    (0.22, 0.86, -0.6, 7),
    (0.36, 0.7, -0.82, 8),
    (0.5, 0.78, -0.5, 6),
    (0.66, 0.6, -0.7, 7),
    (0.82, 0.66, -0.35, 5),
    (1, 0.45, -0.55, 6),
]
# Along the trail angle 1 is its tail by the near shoulder, 0 the far tip, -1 the end of the return.
# Each drawing of the trail: its tail, its head, how many strands still glow. The first is the last startup frame.
STEPS = [
    (1, 0.1, 3),
    (1, -0.9, 9),
    (1, -0.9, 5),
    (0.86, -0.82, 3),
    (0.72, -0.72, 2),
    (0.58, -0.6, 2),
    (0.44, -0.48, 1),
    (0.3, -0.36, 0),
    (0.16, -0.24, 0),
]
# Nerve cells on the trail (angle, depth), the threads joining them, and the forked twigs growing off the outer edge.
CELLS = [(0.7, 0.3), (0.46, 0.7), (0.3, 0.1), (0.13, 0.55), (-0.06, 0.05), (-0.24, 0.7), (-0.44, 0.2)]
LINKS = [(0, 1), (1, 2), (1, 3), (2, 3), (3, 4), (3, 5), (4, 5), (5, 6)]
TWIGS = [
    (0.5, (4, 3), [(8, 3), (6, 7)]),
    (0.16, (5, 3), [(9, 3), (7, 7)]),
    (-0.1, (4, -3), [(8, -2), (6, -7)]),
    (-0.45, (1, -4), [(5, -6), (-2, -7)]),
]


@cache
def frames(job):
    return [f.convert("RGBA").transpose(Image.Transpose.FLIP_LEFT_RIGHT) for f in P.frames_of(job)]


def energy(c):
    r, g, b, a = c
    return a and (min(r, b) - g > 12 or min(r, g, b) > 215)


def violet(c):
    r, g, b, a = c
    if min(r, b) - g <= 12:
        return c
    v, t = max(r, b) / 255, g / max(r, b)
    return tuple(round(v * (q + (255 - q) * t)) for q in (138, 62, 255)) + (a,)


def streaks(x, y, c):
    """The flat glow behind the moving fist of drawing 3, broken into strands with ragged ends."""
    c = violet(c)
    if x >= 82 or not (c[2] > 230 and c[0] < 210):
        return c
    return ((CORE, LINE, HOT, DARK, LINE) if x > 73 - y * 7 % 11 else (LINE, DARK, (0, 0, 0, 0), DARK, LINE))[y % 5]


def body(clip, n):
    """Frame n of a clip with its energy recoloured violet, or painted over where the fist has struck."""
    f = frames(clip.job)[n].copy()
    p = f.load()
    under = frames(clip.job)[clip.fill].load() if clip.fill else None
    for y in range(f.height):
        for x in range(f.width):
            c = p[x, y]
            if not energy(c):
                continue
            if x < clip.clear:
                p[x, y] = (0, 0, 0, 0)
            elif not clip.struck:
                p[x, y] = streaks(x, y, c) if (clip.job, n) == (HOOK, 3) else violet(c)
            else:
                p[x, y] = under[x, y] if under and not energy(under[x, y]) else (0, 0, 0, 0)
    if (clip.job, n) == (LOW, 3):  # PixelLab turned the hair grey in this drawing
        for y in range(38, 47):
            for x in range(84, 105):
                if p[x, y][3] and p[x, y][0] > 30 and max(p[x, y][:3]) - min(p[x, y][:3]) < 8:
                    p[x, y] = (63, 42, 35, 255)
    if clip.struck or clip.clear:
        f = P.cleaned(f)
    return P.settled(f, clip.shift, 0)


def trail(size, shape, age):
    """One drawing of the trail in two layers: the return edge goes behind Kai and the near edge in front."""
    tail, head, hot = STEPS[age]
    layers = Image.new("RGBA", size), Image.new("RGBA", size)
    px = [layer.load() for layer in layers]

    def at(t, v):
        """The point of the trail at angle t and depth v (0 the outer edge, 1 the inner one)."""
        a = t * math.radians(105)
        w = v * max(0, math.cos((t - 0.12) * 1.35)) ** 0.8
        x = shape.length * (1 - 0.26 * w) * math.cos(a)
        y = shape.height * math.copysign(abs(math.sin(a)) ** 0.85, a) * (1 - 0.62 * w)
        return shape.x + x - y * shape.slope, shape.y + y + x * shape.slope

    def put(t, at, c):
        px[t > 0][round(at[0]), round(at[1])] = c

    def line(t, a, b, c):
        n = int(math.dist(a, b) * 2) + 1
        for j in range(n + 1):
            put(t, (a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n), c)

    def live(t):
        return head <= t <= tail

    if age in (1, 2):
        for i in range(700):
            for j in range(30):
                t = 0.7 - i / 700 * 1.3
                put(t, at(t, j / 30 / age), LINE if age == 1 else DARK)
    for k, (v, start, end, gone) in reversed(list(enumerate(STRANDS))):
        start, end = min(start, tail - 0.05 * (k % 3) if tail < 1 else 1), max(end, head + 0.06 * (k % 3) * (age > 2))
        if age >= gone or start < end:
            continue
        for i in range(700):
            t = start + (end - start) * i / 699
            thick = abs(t - 0.1) < 0.45
            c = CORE if k < hot and (thick or age == 1 and k < 4) else HOT if k < hot or k < 2 and thick else LINE
            put(t, at(t, v), DARK if c == LINE and k > 5 else c)
    if age == 0:
        return layers
    for i, j in LINKS:
        if age < 7 and live(CELLS[i][0]) and live(CELLS[j][0]):
            line(CELLS[i][0], at(*CELLS[i]), at(*CELLS[j]), HOT if age < 4 else LINE)
    for t, stem, forks in TWIGS:
        if age < 6 and live(t):
            x, y = at(t, 0)
            fork = x + stem[0], y + stem[1]
            line(t, (x, y), fork, LINE)
            for dx, dy in forks if age > 1 else []:
                line(t, fork, (x + dx, y + dy), LINE)
                put(t, (x + dx, y + dy), CORE)
    for t, v in CELLS:
        x, y = at(t, v)
        if live(t) and age < 7:
            for dx, dy in (1, 0), (-1, 0), (0, 1), (0, -1), (0, 0):
                put(t, (x + dx, y + dy), CORE)
        elif t < tail + 0.45:
            put(t, (x, y), HOT)
    return layers


if __name__ == "__main__":
    moves = {m["id"]: m for m in json.loads(KAI.read_text())["moves"]}
    for tag, (shape, clips, drawings) in MOVES.items():
        startup = moves[tag]["startup"]
        assert [len(p.split()) for p in drawings.split("|")] == [startup, moves[tag]["active"], moves[tag]["recovery"]]
        out = []
        for i, d in enumerate(drawings.replace("|", " ").split()):
            f = body(clips[d[0]], int(d[1:]))
            age = i - startup + 1
            age = age if age < 4 else 4 + (age - 4) // shape.hold
            if 0 <= age < len(STEPS):
                behind, front = trail(f.size, shape, age)
                behind.alpha_composite(f)
                behind.alpha_composite(front)
                f = behind
            out.append(f)
        P.export(out, "kai", tag, 1, (87, 145))
