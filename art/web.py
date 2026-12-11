"""Paints Kai's neural web into his PixelLab clips and writes them to art/kai/ (D179).

uv run --with pillow python art/web.py
"""

import json
import math
from functools import cache
from pathlib import Path

import pixellab as P
from PIL import Image

KAI = Path(__file__).parent.parent / "data/characters/00-shoto.json"
OUT, LINE, HOT, RIM, CORE = (
    (38, 14, 84, 255),
    (150, 84, 255, 255),
    (226, 206, 255, 255),
    (138, 62, 255, 255),
    (255, 255, 255, 255),
)
# Nerve cells: distance along the web, offset across it, radius. Threads join them by index.
SMALL = (
    [
        (0, 0, 2),
        (0.2, -0.6, 1),
        (0.26, 0.62, 2),
        (0.46, -0.05, 3),
        (0.56, -0.95, 1),
        (0.64, 0.85, 1),
        (0.78, -0.4, 2),
        (1, 0.2, 2),
    ],
    [(0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (1, 4), (3, 4), (2, 5), (3, 5), (3, 6), (4, 6), (5, 7), (6, 7), (3, 7)],
)
BIG = (
    [
        (0, 0, 3),
        (0.15, -0.5, 1),
        (0.2, 0.55, 2),
        (0.36, 0, 4),
        (0.38, -0.95, 2),
        (0.5, 0.85, 1),
        (0.58, -0.4, 2),
        (0.7, 0.3, 3),
        (0.76, -0.9, 1),
        (0.84, 0.9, 2),
        (0.9, -0.25, 2),
        (1, 0.35, 2),
    ],
    [
        (0, 1),
        (0, 2),
        (0, 3),
        (1, 3),
        (2, 3),
        (1, 4),
        (3, 4),
        (2, 5),
        (3, 5),
        (3, 6),
        (4, 6),
        (3, 7),
        (5, 7),
        (6, 7),
        (6, 8),
        (4, 8),
        (5, 9),
        (7, 9),
        (7, 10),
        (8, 10),
        (10, 11),
        (9, 11),
        (7, 11),
    ],
)
# tag: clip, body frames, frame the fist lands, (frames from, shift), fist x to clear from, web start, web end, half height, cells
T = {
    "5LK": (
        "aadd19b0-7c2e-4298-8ab2-c8f928a23e8e",
        "1 1 2 2 2 4|4 4 4|4 4 4 4 4 4 4 4 11 0 0",
        4,
        0,
        129,
        (134, 55),
        (181, 57),
        10,
        SMALL,
    ),
    "5MK": (
        "b3342c28-9ed8-43df-89c7-3ccd22a60c4c",
        "1 1 1 1 2 2 2 2 4|4 4 5|5 5 5 5 5 5 5 5 5 11 11 11 12 0 0",
        3,
        0,
        128,
        (143, 118),
        (200, 131),
        13,
        BIG,
    ),
    "5HK": (
        "9e9ce44c-7c10-4243-9b17-c276e534fa75",
        "1 1 1 1 2 2 2 3 3 2 2 3 3 2 2 3 3 4 4 5|6 6 7|8 8 8 8 8 8 8 8 8 8 11 11 11 11 12 0 0",
        5,
        14,
        104,
        (134, 58),
        (186, 49),
        18,
        BIG,
    ),
    "jHP": (
        "483a2436-a6b8-4d48-9a6b-85a88adbcae2",
        "1 1 1 2 2 2 2 3|4 4 5 5 5|5 5 5 5 5 5 12 12 12 12 12 12",
        3,
        0,
        95,
        (103, 110),
        (183, 88),
        17,
        BIG,
    ),
}


@cache
def clip(job):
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


def body(f, x0, clear, under):
    o = f.copy()
    p = o.load()
    for y in range(f.height):
        for x in range(f.width):
            if energy(p[x, y]):
                p[x, y] = violet(p[x, y]) if not clear or x < x0 else under.getpixel((x, y)) if under else (0, 0, 0, 0)
    return o


def web(f, a, b, h, cells, age, life):
    """One drawing of the web: it grows for one drawing, flashes, pulses, then its threads break and the cells die."""
    nodes, edges = cells
    step = age // 2
    left = (life - age - 1) // 2
    reach = 0.55 if age == 0 else 1
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    nx, ny = -dy / n, dx / n

    def wob(i, k):
        return ((i * 7 + k * 5) % 3) - 1

    def at(i):
        u, v, _ = nodes[i]
        s = 0 if i == 0 or age < 2 else 1
        d = v * h + s * wob(i, step) * 0.8
        e = s * wob(i + 3, step) * 0.8 + (0 if left > 1 else u * 5 * (2 - left))
        return a[0] + dx * u * reach + nx * d * reach + dx / n * e, a[1] + dy * u * reach + ny * d * reach + dy / n * e

    pulse = (step * 0.3) % 1.3
    flash = age in (1, 2)
    hot = lambda u: flash or abs(u - pulse) < 0.17
    thread = Image.new("RGBA", f.size)
    t = thread.load()
    w, hh = f.size

    def put(x, y, c):
        x, y = round(x), round(y)
        if 0 <= x < w and 0 <= y < hh:
            t[x, y] = c

    if left > 0:
        for k, (i, j) in enumerate(edges):
            if left == 1 and (k + step) % 2:
                continue
            (x1, y1), (x2, y2) = at(i), at(j)
            l = math.hypot(x2 - x1, y2 - y1) or 1
            bow = (0.16 if k % 2 else -0.16) * l
            cx, cy = (x1 + x2) / 2 - (y2 - y1) / l * bow, (y1 + y2) / 2 + (x2 - x1) / l * bow
            m = int(l * 2) + 2
            for q in range(m + 1):
                s = q / m
                u = nodes[i][0] * (1 - s) + nodes[j][0] * s
                if left == 1 and 0.35 < s < 0.65:
                    continue
                put(
                    (1 - s) ** 2 * x1 + 2 * s * (1 - s) * cx + s * s * x2,
                    (1 - s) ** 2 * y1 + 2 * s * (1 - s) * cy + s * s * y2,
                    HOT if hot(u) else LINE,
                )
    for i, (u, v, r) in enumerate(nodes):
        r = r + (1 if hot(u) and r < 4 else 0) if left > 0 else max(r - 1, 1)
        x, y = at(i)
        x, y = round(x), round(y)
        for yy in range(-r, r + 1):
            for xx in range(-r, r + 1):
                q = xx * xx + yy * yy
                if q <= r * r + 1:
                    put(x + xx, y + yy, RIM if q > (r - 1) ** 2 + 1 and r > 1 else CORE)
    o = f.copy()
    p = o.load()
    for y in range(hh):
        for x in range(w):
            if not t[x, y][3] and any(
                0 <= x + i < w and 0 <= y + j < hh and t[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ):
                p[x, y] = OUT
    o.alpha_composite(thread)
    return o


def struck(tag, f, x0, under):
    f = P.cleaned(body(f, x0, True, under))
    if tag == "5HK":  # this clip's energy hides the hand, so it borrows the fist of another take
        hand = body(clip("ac89cbad-83ab-4e1b-85da-42e159395ce9")[8], 139, True, None).crop((129, 50, 143, 68))
        f.paste((0, 0, 0, 0), (105, 50, 125, 68))
        f.alpha_composite(hand, (105, 50))
    return f


moves = {m["id"]: m for m in json.load(open(KAI))["moves"]}
for tag, (job, seq, land, shift, x0, a, b, h, cells) in T.items():
    m = moves[tag]
    parts = [list(map(int, q.split())) for q in seq.split("|")]
    s, ac, rc = m["startup"], m["active"], m["recovery"]
    assert [len(q) for q in parts] == [s, ac, rc], (tag, [len(q) for q in parts], (s, ac, rc))
    raw = lambda n: clip(job)[n]
    under = body(raw(12), 0, True, None) if tag == "jHP" else None
    bodies = {
        n: P.settled(struck(tag, raw(n), x0, under), shift, 0)
        if land <= n < 12
        else P.cleaned(body(raw(n), x0, True, None))
        if n == 12
        else body(raw(n), x0, False, None)
        for n in {n for q in parts for n in q}
    }
    life = ac + rc - 3 if rc > 11 else ac + rc - 2
    out = []
    for i, n in enumerate(n for q in parts for n in q):
        age = i - s + 1
        out.append(web(bodies[n], a, b, h, cells, age, life) if 0 <= age < life else bodies[n])
    P.export(out, "kai", tag, 1, (87, 145))
