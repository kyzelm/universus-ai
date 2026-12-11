"""Paints Kai's energy, the nerve-fibre trails and the neural webs, into his PixelLab clips and writes them to art/kai/ (D182, D184).

uv run --with pillow python art/arc.py
"""

import json
import math
from functools import cache
from pathlib import Path
from typing import NamedTuple

import pixellab as P
from PIL import Image
from web import CORE, DARK, HOT, LINE, TURN, lash, web

KAI = Path(__file__).parent.parent / "data/characters/00-shoto.json"

HOOK = "126d40ab-f95f-4322-8c9f-a5df9ded9339"
LOW = "912fe00f-c1ba-4554-8839-579ee8823b74"
POWER = "d66beb68-62e0-4008-adb9-d107a01afc68"
SWING = "b92104d9-87b0-411c-a5fc-361efc770693"  # drawn from the coil of POWER to its lunge
LUNGE = "a5a7877c-218b-42c2-b439-d4a6bff54dac"
AIR = "bdec6963-089f-4f91-bdb9-88d602ee35d5"
WHIP = "a2546f9d-8e80-4553-9dba-1fb3d0ca0876"  # its drawing 2 is the coil the medium and charged Flickers start from
UNCOIL = "57872761-9307-467c-9cff-a936c1676d67"
COCK = "5ae3fe5c-873e-4c54-a081-bea0de4a8976"  # the light Flicker's own wind-up: the rear fist beside the ear
FLICK = "236bd9f7-ed59-478d-978b-48c6da7109ef"  # the same fist thrown from there
SINK = "62085830-2740-4260-9fd2-851f9b9d76c5"  # or lowered to the coil of the charged one
RISE = "13b661d0-8f67-4e72-ad88-b6397781bba2"
RISING = "2a2c0fe5-fd52-430d-80d1-7be1d0c392e3"  # drawn from the crouch of RISE to its punch
PULL = "fbf871d8-5384-48e5-9198-89806d6ed71a"
YANK = "ef0dfb4f-e2fa-4073-861c-eb769fd5dfc1"  # between the lash of PULL and its end behind him
PULL_EX = "3b12c224-914a-41c2-8f0c-e46a73d91601"
SHOVE_EX = "5025142d-65b9-4dd8-9dc1-842fd4556e73"  # from the wind-up of PULL_EX to its push
YANK_EX = "39e1b01b-af9d-4e1c-9ecb-44b451dd93c7"  # and from there to its end behind him
SUPER = "5ba3a3f1-3ed2-4d1b-a7eb-ec98773c448a"
HURL = "2967ffd4-541d-4a85-aa6f-ec536f5c1215"  # from its arms overhead to its push
PALM = "8cbf7d4a-92f2-4d79-8ed9-94043974c2fb"
RAISE = "1dbf863a-2eec-4e8c-9b80-284a99894e11"  # between the wind-up and the braced palm of PALM
PUSH = "cff50bbf-68a0-4223-86e7-d645459d4ee8"
SHOVE = "8dc490ec-429a-44ff-9db9-76aad5156ffb"  # between the hip and the open palms of PUSH
SLING = "38a2fc5f-46a6-4554-98a2-f645976ecd46"
BLITZ = "64d69710-343d-44fd-95b5-a26c3ce13933"
BLITZ_EX = "df46ac27-3f05-4703-903a-f313549c5c19"
# The steps Blitz takes: before its punches, between them, and after the last one.
STRIDE = "b8fdc418-fad5-44af-a3d8-9c886e6baa1a"
PASS = "e2276dbe-815d-4052-b2ac-9a87ce283788"
DRIVE = "94aa9256-3152-4c7b-ada4-4125ba5518ed"
WALK = "01329604-7314-4b5b-8c4b-8b3798b05012"
STRIDE_EX = "88d47d4a-6bb6-4d40-8a92-540088e14b3b"
DRIVE_EX = "317ff8c1-1e82-4620-a76b-42ecffbf8cba"
WALK_EX = "7f4c46a9-6d1d-4c32-99f4-7f20fb1edaf0"
STEP = "4955d962-5af7-4bf7-8a10-e58e0f0ce597"
BACK = "e2a65c43-3d66-4a31-a9ac-a29f75991f79"
LIFT = "ba22bcdb-c9bc-4b7d-b8a1-6ed0af5d85c2"

ORIGIN = (87, 145)
# Added to the right of every PixelLab canvas and above it, for the energy that reaches further.
ROOM = (48, 112)


class Trail(NamedTuple):
    """A flat loop seen nearly edge on, in pixels of the drawing; hold is how many frames each fading drawing lasts."""

    x: int
    y: int
    length: int
    height: int
    slope: float
    hold: int = 1
    turn: float = 0  # degrees it is tipped up
    delay: int = 0  # frames after the first active one, for a later hit of the move


class Web(NamedTuple):
    """A neural web round a point of the drawing: it gathers from frame start to end, or bursts at start."""

    x: int
    y: int
    rx: int
    ry: int
    start: int
    end: int
    burst: bool = False


class Lash(NamedTuple):
    """A neural web thrown from the hand to a point: it flies on the last startup frame and comes apart after the active ones."""

    hand: tuple[int, int]
    x: int
    y: int
    rx: int
    ry: int
    reel: tuple = ()  # where the hand is on each frame after the active ones, for a web pulled back in
    throw: tuple = ()  # where it is on the last startup frame, if not there yet


class Held(NamedTuple):
    """The super's ball in his hands: where its middle is on each frame until the projectile takes over."""

    path: tuple


class Clip(NamedTuple):
    """Frames of one PixelLab job: where the fist still glows, or struck, with its painted swoosh taken out."""

    job: str
    struck: bool = False
    shift: int | dict = 0  # how far the drawings are moved, or that of each, to keep a walking body in place
    fill: int | None = None  # the frame of the job that shows what its swoosh covers
    clear: int = 0  # glow left of this column is dropped


# Per move: its energy, its clips by letter, and one body drawing per game frame as startup | active | recovery.
MOVES = {
    "5LK": (
        [Trail(131, 60, 52, 13, 0.16)],
        {"w": Clip(HOOK), "s": Clip(HOOK, True)},
        "w1 w1 w2 w3 w3 s4|s4 s4 s5|s5 s6 s6 s7 s7 s8 s8 s10 s11 s11 s12",
    ),
    "5MK": (
        [Trail(152, 101, 50, 11, 0.74)],
        {"w": Clip(LOW), "s": Clip(LOW, True, fill=9)},
        "w1 w1 w2 w2 w2 w2 w3 w3 s4|s4 s4 s5|s5 s6 s6 s7 s7 s8 s8 s9 s9 s10 s10 s11 s11 s11 s12",
    ),
    "5HK": (
        [Trail(137, 51, 52, 19, 0.06, 2)],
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
        [Trail(130, 82, 54, 17, 0.3)],
        {"w": Clip(AIR), "s": Clip(AIR, True, -8, fill=8)},
        "w1 w1 w2 w2 w2 w2 w2 s6|s6 s6 s7 s7 s8|s8 s9 s9 s10 s10 s11 s11 s12 s12 s12 s12 s12",
    ),
    "236LK": (
        [Web(65, 35, 12, 11, 4, 10), Lash((133, 57), 186, 61, 24, 15, throw=(146, 54))],
        {"c": Clip(COCK), "f": Clip(FLICK), "w": Clip(WHIP)},
        "c1*2 c2*2 c3*2 c4 c5 c6 c7 c8 f3|f7*3|f7*4 f8*4 c11*4 c12*4 w12*4",
    ),
    "236MK": (
        [Lash((135, 57), 226, 61, 27, 16)],
        {"c": Clip(WHIP), "m": Clip(UNCOIL), "s": Clip(WHIP, True)},
        "c1 c1 c2*9 m3 m5 m6 m7 m8 m9 m11|m12*2 s5|s5*2 s6*3 s7*4 s8*3 s9*3 s10*2 s11*3 s12*2",
    ),
    "236HK": (
        [Lash((112, 14), 191, -40, 28, 28)],
        {"w": Clip(RISE), "m": Clip(RISING), "s": Clip(RISE, True)},
        "w1*3 w2*4 m3 m4 m5 m6 m7 m8 m9|m10 m11 m12 s5|s5 s6*3 s7*3 s8*3 s9*3 s10*3 s11*4 s12*2",
    ),
    "236K": (
        [Web(40, 64, 13, 13, 0, 13), Lash((169, 58), 236, 61, 29, 19, ((151, 70), (145, 80), (144, 85), (116, 88)))],
        {"c": Clip(WHIP), "m": Clip(UNCOIL), "s": Clip(PULL, True), "y": Clip(YANK, True)},
        "c2*13 m3 m4 m5 m6 m7 m8 m9 m11 s7|s7*3 s8|s8 y4 y5 y6 y7 s11*2 s12*4 s14*3 s15*2 s16*2",
    ),
    "236KK": (
        [
            Web(46, 86, 14, 14, 3, 14),
            Lash((164, 72), 235, 62, 30, 21, ((163, 72), (156, 72), (141, 74), (122, 84), (87, 92))),
        ],
        {"e": Clip(PULL_EX), "v": Clip(SHOVE_EX), "y": Clip(YANK_EX)},
        "e1*2 e2*3 e3*9 v1 v2 v3 v4*2 e6|e6 e7*3|e8 y1 y2 y3 y4 y5 y6 e12*5 e14*4 e15*2 e16*2",
    ),
    "236K>4KK": (
        [],
        {"b": Clip(BACK, shift={1: 15, 2: 26, 3: 26, 4: 26, 5: 16, 6: 16, 7: 5, 8: 5})},
        "b1*2 b2*2 b3*2|b3|b4*2 b5*2 b6*2 b7*3 b8*2",
    ),
    "236K>KK": (
        [],
        {"a": Clip(STEP, shift={1: -12, 2: -38, 3: -56, 4: -76, 5: -90, 8: -90})},
        "a1*2 a2*2 a3*2|a3|a3*2 a4*4 a5*2 a8*3",
    ),
    "236K>KK>P": (
        [Trail(136, 74, 58, 15, 0, turn=35)],
        {"w": Clip(LIFT), "s": Clip(LIFT, True, fill=4)},
        "w0*2 w1*4 w2*2 s3|s3 s4*2|s4*2 s5*3 s6*3 s7*2 s8*2 s9*2 s10*3 s11*3 s12*2",
    ),
    "236P": (
        [Web(57, 76, 9, 9, 1, 4), Web(144, 72, 17, 30, 11, 26, True)],
        {"w": Clip(PALM), "m": Clip(RAISE), "s": Clip(PALM, True)},
        "w1 w2*3 m1 m2 m3 m4 m5 m6 m7 s5|s5*2 s6|s6*4 s7*4 s8*4 s9*3 s10*3 s11*3 s12",
    ),
    "236P>6P": (
        [Web(47, 72, 13, 13, 2, 5)],
        {"w": Clip(PUSH), "m": Clip(SHOVE), "s": Clip(PUSH, True)},
        "w1 w2 w3*4 m1 m2 m3 m4 m6 m7 s6|s6 s7*2|s7*8 s8*9 s11*6 s12*3",
    ),
    "236PP": (
        [Web(40, 68, 15, 15, 1, 9)],
        {"w": Clip(SLING), "s": Clip(SLING, True)},
        "w1*3 w2*3 w3*3 w4*2 w5|w5 s6*2|s6*2 s7*3 s8*4 s9*4 s10*4 s11*5 s12*2",
    ),
    "236236P": (
        [Held(((71, 8), (71, 8), (73, 11), (80, 16), (95, 36), (113, 61), (127, 81), (135, 92)))],
        {"p": Clip(SUPER), "m": Clip(HURL), "s": Clip(SUPER, True)},
        "p2*2 m1 m2 m3 m4 m5 m6|m7 s8*2|s9*2 s10*2 s12*4 s14*3 s15*3 s16*2",
    ),
    "214P": (
        [Trail(125, 58, 40, 10, 0.1), Trail(125, 52, 40, 10, -0.1, delay=6), Trail(124, 46, 41, 15, 0.1, delay=12)],
        {
            "a": Clip(STRIDE, shift={1: -7, 2: -21, 3: -33, 4: -46, 5: -55, 8: -15}),
            "w": Clip(BLITZ),
            "b": Clip(PASS, shift={1: -7, 2: -19, 4: -41, 6: -59}),
            "c": Clip(DRIVE, True, shift={1: 0, 2: 0, 3: 0, 5: -10, 6: -10, 7: -10}),
            "d": Clip(WALK, shift=dict(enumerate((-3, -6, -9, -13, -16, -19, -22, -26, -31, -36, -39, -40), 1))),
        },
        "a1 a2 a3*2 a4*2 a5 a8*2 w2*2 w3|w4 b1 b2 b4 b6 w7*2 w8 c1 c2 c3 w10 c5 c6|"
        "c7*2 d1 d2 d3*2 d4*2 d5 d6 d7 d8*2 d9*2 d10*2 d11*2 d12",
    ),
    "214PP": (
        [
            Trail(125, 72, 40, 10, 0.1),
            Trail(125, 58, 40, 11, 0, delay=5),
            Trail(132, 42, 50, 16, 0, turn=55, delay=10),
        ],
        {
            "a": Clip(STRIDE_EX, shift={1: 0, 3: 0, 4: -5, 5: -9, 7: -12}),
            "w": Clip(BLITZ_EX),
            "c": Clip(DRIVE_EX, shift={1: 0, 2: -12, 3: -14, 4: -14, 7: -14, 8: -14}),
            "d": Clip(WALK_EX, shift=dict(enumerate((0, -10, -21, -37, -48, -57, -64, -70, -72, -73, -74), 1))),
        },
        "a1 a3 a4 a5 a7*2 w2*2|w3 w4 w5 c1 c2 c3 c4 c7 c8 w9 w10*2|"
        "w10*3 d1*2 d2*3 d3*3 d4*3 d5*3 d6*3 d7*3 d8*2 d9*2 d10*2 d11",
    ),
}
# The streaks behind his coat that PixelLab drew: the top and bottom end of the edge they start from.
STREAKS = {(HURL, 5): (50, 67, 38, 87), (HURL, 6): (60, 75, 48, 98), (HURL, 7): (66, 80, 58, 108)}
# Gritted teeth and lit glasses that are white but no energy: a box round them.
FACE = {(PULL, 11): (50, 60, 54, 63), (YANK, 6): (125, 63, 132, 70), (YANK, 7): (82, 61, 89, 69)}
# The drawings with grey in the hair.
GREYED = {WHIP: (1, 2), RISE: (2,), RISING: range(3, 10), STEP: range(1, 9), LIFT: range(12)}
HAIR = (63, 42, 35, 255)
# Hands PixelLab left without a glow where the energy has to be gathering: centre and radius.
HANDS = {
    (COCK, 1): (68, 52, 9),
    **{(COCK, n): (65, 35, 9) for n in range(2, 9)},
    (FLICK, 3): (146, 54, 9),
    (SINK, 1): (52, 47, 9),
    (SINK, 2): (44, 61, 9),
    **{(SINK, n): (40, 70, 9) for n in range(3, 8)},
    (RISE, 1): (74, 95, 10),
    (RISE, 2): (55, 115, 11),
    (RISING, 3): (88, 109, 10),
    (RISING, 4): (112, 97, 10),
    (RISING, 5): (125, 84, 9),
    (RISING, 6): (133, 66, 8),
    (RISING, 7): (128, 55, 9),
    (RISING, 8): (125, 38, 8),
    (RISING, 9): (118, 27, 9),
    (PULL_EX, 2): (48, 84, 13),
    (PULL_EX, 3): (46, 88, 13),
    (SHOVE_EX, 1): (48, 87, 13),
    (SHOVE_EX, 2): (60, 92, 14),
    (SHOVE_EX, 3): (98, 94, 17),
    (SHOVE_EX, 4): (120, 81, 13),
    (RAISE, 1): (62, 77, 9),
    (RAISE, 2): (79, 81, 10),
    (RAISE, 3): (96, 81, 10),
    (RAISE, 4): (108, 79, 10),
    (RAISE, 5): (116, 75, 10),
    (RAISE, 6): (116, 62, 12),
    (RAISE, 7): (122, 57, 11),
    (SHOVE, 1): (53, 80, 14),
    (SHOVE, 2): (81, 90, 16),
    (SHOVE, 3): (119, 88, 12),
    (SHOVE, 4): (120, 79, 12),
    (SHOVE, 6): (120, 71, 12),
    (SHOVE, 7): (125, 71, 12),
    (PUSH, 3): (45, 72, 13),
    (PUSH, 4): (48, 70, 13),
}
# How a move opens when it comes out of another one whose pose is not its first: those first frames (D187).
OPENINGS = {("236LK", "236K"): ({"b": Clip(SINK)}, "b1*2 b2*2 b3 b4 b5 b6")}
# The projectiles: the half axes of the web and the length of its wake. Spark's is in his own clip, so it is
# only drawn as a projectile once he has left the move.
SHOTS = {
    "236P_left": (17, 30, 0),
    "236P>6P_shot": (24, 18, 28),
    "236PP_shot": (29, 22, 32),
    "236236P_shot": (25, 25, 0),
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


def glowing(f, x, y, r):
    """The skin round a point turned to energy, with a bright edge."""
    p = f.load()
    near = [(i, j) for i in range(x - r, x + r + 1) for j in range(y - r, y + r + 1) if math.dist((i, j), (x, y)) <= r]
    hand = [q for q in near if p[q][3] and p[q][0] > p[q][1] > p[q][2] and p[q][0] - p[q][2] > 25]
    for q in hand:
        p[q] = CORE if p[q][0] > 200 else HOT if p[q][0] > 140 else LINE
    for i, j in hand:
        for q in (i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1):
            if q not in hand:
                p[q] = LINE


def brown(f):
    """PixelLab greyed the hair in some drawings: brown spreads from what is left of it through the grey above the glasses."""
    p, mask = f.load(), Image.new("RGBA", f.size)
    for x in range(f.width):
        for y in range(f.height):
            if p[x, y][3] and tinted(p[x, y]):
                mask.paste(HAIR, (x - 2, y - 2, x + 3, y + 3))  # wide enough to bridge the grey between
    left, top, right, bottom = (v + d for v, d in zip(P.cleaned(mask).getbbox(), (2, 2, -2, -2)))
    glass = next(
        y for y in range(top + 6, bottom + 9) if sum(min(p[x, y][:3]) > 120 for x in range(left + 3, right)) > 2
    )
    todo = [(x, y) for x in range(left, right) for y in range(top, glass - 1) if p[x, y][3] and tinted(p[x, y])]
    hair = set(todo)
    while todo:
        x, y = todo.pop()
        for q in (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1):
            c = p[q]
            if q in hair or not (left <= q[0] < right and top <= q[1] < glass - 1) or not c[3]:
                continue
            if max(c[:3]) > 34 and max(c[:3]) - min(c[:3]) < 12:
                hair.add(q)
                todo.append(q)
    for x in range(left, right):  # and the black patches inside it
        for y in range(top, glass - 1):
            row = [i for i, j in hair if j == y]
            if p[x, y][3] and max(p[x, y][:3]) <= 34 and row and min(row) < x < max(row) and (x, y - 1) in hair:
                hair.add((x, y))
    for q in hair:
        p[q] = HAIR


def tinted(c):
    """Whether c is the brown of his hair."""
    return c[0] > c[2] + 12 and 45 < c[0] < 80 and c[1] < 60


def body(clip, n):
    """Frame n of a clip with its energy recoloured violet, or painted over where the fist has struck."""
    f = frames(clip.job)[n].copy()
    p = f.load()
    under = frames(clip.job)[clip.fill].load() if clip.fill else None
    x0, y0, x1, y1 = FACE.get((clip.job, n), (0, 0, -1, -1))
    for y in range(f.height):
        for x in range(f.width):
            c = p[x, y]
            if not energy(c) or x0 <= x <= x1 and y0 <= y <= y1:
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
                    p[x, y] = HAIR
    if (clip.job, n) in STREAKS:
        x0, y0, x1, y1 = STREAKS[clip.job, n]
        for y in range(y0 - 14, y1 + 1):
            for x in range(round(x0 + (x1 - x0) * (y - y0) / (y1 - y0))):
                p[x, y] = (0, 0, 0, 0)
    if n in GREYED.get(clip.job, ()):
        brown(f)
    if clip.struck or clip.clear or (clip.job, n) in STREAKS:
        f = P.cleaned(f)
    if (clip.job, n) in HANDS:
        glowing(f, *HANDS[clip.job, n])
    f = P.settled(f, clip.shift[n] if isinstance(clip.shift, dict) else clip.shift, 0)
    wide = Image.new("RGBA", (f.width + ROOM[0], f.height + ROOM[1]))
    wide.paste(f, (0, ROOM[1]))
    return wide


def trail(size, shape, age):
    """One drawing of the trail in two layers: the return edge goes behind Kai and the near edge in front."""
    tail, head, hot = STEPS[age]
    layers = Image.new("RGBA", size), Image.new("RGBA", size)
    up, along = math.sin(math.radians(shape.turn)), math.cos(math.radians(shape.turn))
    px = [layer.load() for layer in layers]

    def at(t, v):
        """The point of the trail at angle t and depth v (0 the outer edge, 1 the inner one)."""
        a = t * math.radians(105)
        w = v * max(0, math.cos((t - 0.12) * 1.35)) ** 0.8
        x = shape.length * (1 - 0.26 * w) * math.cos(a)
        y = shape.height * math.copysign(abs(math.sin(a)) ** 0.85, a) * (1 - 0.62 * w)
        x, y = x - y * shape.slope, y + x * shape.slope
        return shape.x + x * along + y * up, ROOM[1] + shape.y + y * along - x * up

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


def effect(f, e, i, startup, active):
    """f with one piece of the move's energy as it looks on game frame i."""
    if isinstance(e, Trail):
        age = i - startup - e.delay + 1
        age = age if age < 4 else 4 + (age - 4) // e.hold
        if not 0 <= age < len(STEPS):
            return f
        behind, front = trail(f.size, e, age)
        behind.alpha_composite(f)
        behind.alpha_composite(front)
        return behind
    if isinstance(e, Held):
        if i < len(e.path):
            web(f, (e.path[i][0], ROOM[1] + e.path[i][1]), SHOTS["236236P_shot"][:2], i)
        return f
    if isinstance(e, Lash):
        age, after = i - startup, i - startup - active
        (hx, hy), out = e.throw if age < 0 and e.throw else e.hand, 0.55 if age < 0 else 1
        if after >= 0 and e.reel:
            if after >= len(e.reel):
                return f
            (hx, hy), out = e.reel[after], 1 - (after + 1) / (len(e.reel) + 1)
        if not -1 <= age or after >= 8:
            return f
        size = 0.4 + 0.6 * out
        at = hx + (e.x - hx) * out, ROOM[1] + hy + (e.y - hy) * out
        lash(
            f, (hx, hy + ROOM[1]), at, (e.rx * size, e.ry * size), i, abs(age) < 2, 0 if e.reel else max(0, after) // 2
        )
        return f
    if not e.start <= i <= e.end:
        return f
    age, at = i - e.start, (e.x, e.y + ROOM[1])
    if e.burst:
        web(f, at, (e.rx, e.ry), age, 0.5 if age == 0 else 1, age < 3, max(0, age - 10) // 2)
    else:
        web(f, at, (e.rx, e.ry), i, 0.45 + 0.55 * age / (e.end - e.start))
    return f


def drawn(drawings):
    """The drawing of every game frame, per part of the move: "w2*3" is drawing 2 of clip w for three frames."""
    return [
        [d for w in part.split() for d in [w.split("*")[0]] * int((w + "*1").split("*")[1])]
        for part in drawings.split("|")
    ]


if __name__ == "__main__":
    moves = {m["id"]: m for m in json.loads(KAI.read_text())["moves"]}
    for tag, (energy_of, clips, drawings) in MOVES.items():
        parts, mv = drawn(drawings), moves[tag]
        assert [len(p) for p in parts] == [mv["startup"], mv["active"], mv["recovery"]], (tag, [len(p) for p in parts])
        for source in mv.get("after", []) if mv.get("hold") else []:
            if (source, tag) in OPENINGS:
                continue
            into = sum(drawn(MOVES[source][2]), [])[mv["window"][0]]
            assert into == parts[0][0], f"{source} jumps from {into} to {parts[0][0]} as it turns into {tag}"
        out = []
        for i, d in enumerate(sum(parts, [])):
            f = body(clips[d[0]], int(d[1:]))
            for e in energy_of:
                f = effect(f, e, i, mv["startup"], mv["active"])
            out.append(f)
        P.export(out, "kai", tag, 1, (ORIGIN[0], ORIGIN[1] + ROOM[1]))
    for (source, tag), (clips, drawings) in OPENINGS.items():
        out = []
        for i, d in enumerate(drawn(drawings)[0]):
            f = body(clips[d[0]], int(d[1:]))
            for e in MOVES[tag][0] if i > 3 else []:  # its fist is back by then
                f = effect(f, e, i, moves[tag]["startup"], moves[tag]["active"])
            out.append(f)
        P.export(out, "kai", f"{source}_to_{tag}", 1, (ORIGIN[0], ORIGIN[1] + ROOM[1]))
    for tag, (rx, ry, tail) in SHOTS.items():
        at = rx * 3 // 2 + tail, ry * 3 // 2
        out = [Image.new("RGBA", (at[0] + rx * 3 // 2, 2 * at[1])) for _ in range(TURN)]
        for step, f in enumerate(out):
            web(f, at, (rx, ry), step, tail=tail)
        P.export(out, "kai", tag, 2, at)
