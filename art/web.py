"""Relu's neural web as pixels: the energy of Spark, Shoot and the super, and what gathers round a charged fist (D184)."""

import math

DARK, LINE, HOT, CORE = (92, 40, 190, 255), (150, 84, 255, 255), (214, 186, 255, 255), (255, 255, 255, 255)

# Dendrites of the middle cell: angle in turns, length to the cell on it and to its end, bend, the size of that cell.
ARMS = [
    (0.00, 0.62, 1.00, 0.22, 2),
    (0.11, 0.40, 0.74, -0.20, 1),
    (0.27, 0.56, 1.02, 0.16, 1),
    (0.40, 0.66, 0.92, -0.24, 2),
    (0.50, 0.36, 0.80, 0.18, 1),
    (0.66, 0.50, 1.04, -0.16, 1),
    (0.77, 0.64, 0.90, 0.24, 2),
    (0.90, 0.42, 0.84, -0.18, 1),
]
# Drawings in one full roll, which is also the loop of everything that moves in the web.
TURN = 24


def web(img, at, radii, step, grow=1.0, flash=False, broken=0, tail=0):
    """Draws the web round a point: grow is its size from 0 to 1, broken how far it has come apart, tail how long its wake is."""
    px = img.load()
    rx, ry = radii
    spin = step / TURN

    def put(p, c):
        x, y = round(p[0]), round(p[1])
        if 0 <= x < img.width and 0 <= y < img.height:
            px[x, y] = c

    def place(turn, r):
        a = 2 * math.pi * turn
        r *= grow * (1 + 0.05 * math.sin(2 * math.pi * (2 * spin + 3 * turn))) * (1 + 0.16 * broken)
        return at[0] + rx * r * math.cos(a), at[1] + ry * r * math.sin(a)

    def curve(a, b, bend, colour):
        """A thread bowed by bend of its length; colour gets how far along it a pixel is."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = int(math.hypot(dx, dy) * 2) + 1
        for i in range(n + 1):
            t = i / n
            if broken and abs(t - 0.5) < 0.16 * broken:
                continue
            s = 4 * bend * t * (1 - t)
            put((a[0] + dx * t - dy * s, a[1] + dy * t + dx * s), colour(t))

    def cell(p, r, core=CORE):
        for x in range(-r, r + 1):
            for y in range(-r, r + 1):
                if x * x + y * y <= r * r + 1:
                    put((p[0] + x, p[1] + y), core if x * x + y * y < r * r or r == 1 else HOT)

    inner = [place(turn + spin, r) for turn, r, _, _, _ in ARMS]
    outer = [place(turn + spin, r) for turn, _, r, _, _ in ARMS]
    n = len(ARMS)

    # The wake: axons left hanging behind it, waving, with beads on them.
    for k in range(4 if tail else 0):
        x0, y0 = at[0] - rx * 0.4, at[1] + ry * (k - 1.5) * 0.42
        long = tail * (1, 0.72, 0.9, 0.6)[k]
        for i in range(int(long * 2)):
            t = i / (long * 2)
            y = y0 + (at[1] - y0) * 0.3 * t + 3 * t * math.sin(2 * math.pi * (1.1 * t + 2 * spin + k * 0.3))
            p = x0 - long * t, y
            put(p, HOT if t < 0.3 else LINE if t < 0.75 else DARK)
            if i % 14 == 9 and t < 0.9:
                put(p, CORE)
                put((p[0], p[1] + 1), HOT)

    # The web between the dendrites: two rings of threads sagging towards the middle.
    for k in range(n):
        j = (k + 1) % n
        if broken < 2:
            curve(outer[k], outer[j], 0.2, lambda t: HOT if flash else DARK if abs(t - 0.5) < 0.2 else LINE)
        curve(inner[k], inner[j], 0.14, lambda t: HOT if flash else LINE)
        if k % 2 == 0 and broken < 2:
            curve(inner[k], outer[j], -0.08, lambda t: LINE if flash else DARK)

    core = max(1, round(min(rx, ry) * 0.17 * grow))
    for k, (turn, _, long, bend, size) in enumerate(ARMS):
        # A pulse runs out along every dendrite, each at its own moment.
        beat = (4 * spin + k * 0.37) % 1
        curve(at, inner[k], bend, lambda t: CORE if flash or abs(t - 2 * beat) < 0.25 else HOT)
        curve(inner[k], outer[k], -bend, lambda t: CORE if flash or abs(t + 1 - 2 * beat) < 0.25 else LINE)
        # Its thick root, which gives the middle cell its star shape.
        if core > 2 and broken < 2:
            dx, dy = inner[k][0] - at[0], inner[k][1] - at[1]
            for d in (1, 0), (0, 1), (-1, 0), (0, -1):
                for t in (0.2, 0.3, 0.4, 0.5):
                    put((at[0] + dx * t + d[0] * (1 - t), at[1] + dy * t + d[1] * (1 - t)), HOT)
            curve(at, (at[0] + dx * 0.5, at[1] + dy * 0.5), bend / 2, lambda t: CORE)
        # The forked end of the dendrite.
        for fork, more in ((-0.045, 0.2), (0.03, 0.26)) if k % 2 else ((-0.02, 0.24), (0.05, 0.14)):
            curve(outer[k], place(turn + spin + fork, long + more), 0, lambda t: HOT if flash else LINE)
        cell(inner[k], size if core > 2 else 1)
        put(outer[k], CORE)
        put((outer[k][0], outer[k][1] + 1), HOT)
    if broken < 2:
        cell(at, core)


# The bundle of a lash: where each fibre leaves the fist and joins the web, across it, and how far it bows.
FIBRES = [(-0.9, -0.85, -0.16), (-0.4, -0.3, 0.1), (0.1, 0.25, -0.08), (0.5, 0.6, 0.12), (1, 1, 0.2)]
# The small cells on it: which fibre, how far along, size; and the threads between them.
KNOTS = [
    (0, 0.2, 1),
    (2, 0.14, 1),
    (4, 0.28, 1),
    (1, 0.36, 2),
    (3, 0.46, 1),
    (0, 0.54, 2),
    (4, 0.62, 2),
    (2, 0.68, 1),
    (1, 0.82, 1),
    (3, 0.86, 1),
]
THREADS = [
    (0, 1),
    (1, 2),
    (0, 3),
    (1, 3),
    (2, 4),
    (3, 4),
    (3, 5),
    (4, 6),
    (4, 7),
    (5, 7),
    (6, 7),
    (5, 8),
    (7, 8),
    (6, 9),
    (7, 9),
]


def lash(img, hand, at, radii, step, flash=False, broken=0):
    """Draws a web thrown from the hand: the web itself, strung to the fist by linked nerve fibres."""
    px = img.load()
    far = math.dist(hand, at)
    ux, uy = (at[0] - hand[0]) / far, (at[1] - hand[1]) / far
    end = far - min(radii) * 0.5
    wide = min(radii) * 0.75

    def put(p, c):
        x, y = round(p[0]), round(p[1])
        if 0 <= x < img.width and 0 <= y < img.height:
            px[x, y] = c

    def on(k, t):
        """The point of fibre k at t of its length; the bundle is narrow at the fist and trembles in the middle."""
        near, to, bow = FIBRES[k]
        across = (near * 0.35 * (1 - t) + to * t) * wide + 4 * bow * t * (1 - t) * wide
        across += 1.4 * math.sin(math.pi * t) * math.sin(2 * math.pi * (step / 8 + 1.5 * t + k * 0.23))
        return hand[0] + ux * end * t - uy * across, hand[1] + uy * end * t + ux * across

    def gone(t):
        """Whether the bundle has already come apart here: it goes from the fist outwards."""
        return broken and t < 0.3 * broken

    n = int(end * 2)
    for i, j in THREADS:
        (a, ta, _), (b, tb, _) = KNOTS[i], KNOTS[j]
        if gone(min(ta, tb)) or broken > 1:
            continue
        p, q = on(a, ta), on(b, tb)
        m = int(math.dist(p, q) * 2) + 1
        for s in range(m + 1):
            t = s / m
            sag = 4 * 0.14 * t * (1 - t)
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            put(
                (x - (q[1] - p[1]) * sag, y + (q[0] - p[0]) * sag),
                HOT if flash else DARK if abs(t - 0.5) < 0.2 else LINE,
            )
    for k in range(len(FIBRES)):
        beat = (step / 6 + k * 0.37) % 1
        for i in range(n + 1):
            t = i / n
            if gone(t) or broken and (t * 7 + k * 0.4) % 1 < 0.2 * broken:
                continue
            put(on(k, t), CORE if flash or abs(t - beat) < 0.1 else HOT if k in (1, 2) else LINE)
    for k, t, r in KNOTS:
        if gone(t):
            continue
        x, y = on(k, t)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if abs(dx) + abs(dy) <= r:
                    put((x + dx, y + dy), CORE)
        # Two short dendrites of its own, outwards from the bundle.
        side = -1 if FIBRES[k][1] < 0 else 1
        for along, out in ((3, 4), (-2, 5)) if k in (0, 4) else ():
            for s in range(r, 6):
                put(
                    (
                        x + ux * along * s / 5 - uy * side * out * s / 5,
                        y + uy * along * s / 5 + ux * side * out * s / 5,
                    ),
                    LINE,
                )
    web(img, at, radii, step, flash=flash, broken=broken)
