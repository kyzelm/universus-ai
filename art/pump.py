#!/usr/bin/env python3
"""Flap's skin, recoloured in an installed clip in place, once per export.

python3 art/pump.py <name> <tag> <level per drawing, 0 to 1, as LEVELxCOUNT,...>    flushed red, for an EX move
python3 art/pump.py <name> <tag> even    a clip PixelLab drew a shade dark, brought to his standing skin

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


# His darker skin, tone by tone, and the standing tone each stands for.
EVEN = {(207, 146, 117): (215, 156, 125), (207, 145, 116): (215, 156, 125), (196, 135, 109): (207, 145, 116),
        (184, 125, 103): (196, 135, 109), (184, 124, 102): (196, 135, 109), (175, 116, 96): (184, 124, 102),
        (165, 109, 91): (173, 115, 95)}


def evened(c):
    return (*EVEN.get(c[:3], c[:3]), c[3])


def main():
    name, tag, spec = sys.argv[1:]
    file = ART / name / f"{tag.replace('>', '-')}.json"
    frames = json.loads(file.read_text())["frames"]
    levels = [None] * len(frames) if spec == "even" else [float(lv) for part in spec.split(",") for lv, n in [part.split("x")] for _ in range(int(n))]
    if len(levels) != len(frames):
        raise SystemExit(f"{len(levels)} levels for {len(frames)} drawings")
    sheet = Image.open(file.with_suffix(".png")).convert("RGBA")
    px = sheet.load()
    for f, level in zip(frames, levels):
        box = f["frame"]
        for y in range(box["y"], box["y"] + box["h"]):
            for x in range(box["x"], box["x"] + box["w"]):
                px[x, y] = evened(px[x, y]) if level is None else flushed(px[x, y], level)
    sheet.save(file.with_suffix(".png"))
    print(f"{file.relative_to(ART.parent)}: {len(frames)} drawings recoloured")


if __name__ == "__main__":
    main()
