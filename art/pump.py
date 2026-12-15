#!/usr/bin/env python3
"""Flap's EX moves: his skin flushes red. Recolours an installed clip in place, once per export.

python3 art/pump.py <name> <tag> <level per drawing, 0 to 1, as LEVELxCOUNT,...>

Art tooling only (D137): not part of the engine, not ported.
"""

import json
import pathlib
import sys

from PIL import Image

ART = pathlib.Path(__file__).resolve().parent


def flushed(c, level):
    """One pixel's colour with skin reddened; hair is as warm but darker, and shoe gum is yellower."""
    r, g, b, a = c
    if not a or r - g < 24 or g - b > 0.6 * (r - g) or (r < 150 and g - b > 0.4 * (r - g)):
        return c
    return min(255, round(r * (1 + 0.08 * level))), round(g * (1 - 0.24 * level)), round(b * (1 - 0.22 * level)), a


def main():
    name, tag, spec = sys.argv[1:]
    file = ART / name / f"{tag.replace('>', '-')}.json"
    frames = json.loads(file.read_text())["frames"]
    levels = [float(lv) for part in spec.split(",") for lv, n in [part.split("x")] for _ in range(int(n))]
    if len(levels) != len(frames):
        raise SystemExit(f"{len(levels)} levels for {len(frames)} drawings")
    sheet = Image.open(file.with_suffix(".png")).convert("RGBA")
    px = sheet.load()
    for f, level in zip(frames, levels):
        box = f["frame"]
        for y in range(box["y"], box["y"] + box["h"]):
            for x in range(box["x"], box["x"] + box["w"]):
                px[x, y] = flushed(px[x, y], level)
    sheet.save(file.with_suffix(".png"))
    print(f"{file.relative_to(ART.parent)}: {len(frames)} drawings flushed")


if __name__ == "__main__":
    main()
