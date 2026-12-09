#!/usr/bin/env python3
"""A throw drawn as one animation of both fighters, split into the thrower's and the victim's exports.

Two clips generated apart never meet at the hands, so the pair is generated together (D157):

python3 art/pair.py start <base west png> <out png> [--gap PX]
    the base and, at --gap px in front of it, its mirror tinted green: the victim, told apart by colour
python3 art/pair.py split <job> <name> <thrower tag> <victim tag> --total N --connect N --hitstun N
                          [--grab I] [--hold N]
    animate_image_pixminimax on that image, split by colour back into two Aseprite-style exports on
    the sim's own clock: generated frame --grab on the connect, the rest --hold game frames apiece

Art tooling only (D137): not part of the engine, not ported.
"""

import argparse
import json
import pathlib

from PIL import Image

import pixellab

ART = pathlib.Path(__file__).resolve().parent
FRAME_MS = 1000 / 60


def tint(c):
    """The victim's colour for one of the base's: green, which the base never uses."""
    r, g, b = c[:3]
    return int(r * 0.35), min(255, g + 25), int(b * 0.35)


def start(base, out, gap):
    b = Image.open(base).convert("RGBA")
    v = b.transpose(Image.FLIP_LEFT_RIGHT)
    v.putdata([(*tint(p), p[3]) if p[3] else p for p in v.getdata()])
    # The thrower faces west with room behind it, and the victim stands to its left, facing it, with
    # room behind for the fall.
    fx = b.width - pixellab.feet(b.transpose(Image.FLIP_LEFT_RIGHT))[0]
    w, thrower = 256, 256 - 56
    img = Image.new("RGBA", (w, b.height))
    img.alpha_composite(v, (thrower - gap - (b.width - fx), 0))
    img.alpha_composite(b, (thrower - fx, 0))
    img.save(out)
    print(f"{out}: {w}x{b.height}, feet {gap} px apart ({gap / 2.4:.1f} units)")


def split(frame, palette):
    """frame as (thrower, victim): a pixel is the victim's if it is green, which none of the base's
    colours is (glasses, skin and blacks all have more red or blue than green) and every tinted one
    is, the darks included. Each is replaced by its nearest palette colour, so the victim comes back
    to the base's colours."""
    tinted = [tint(c) for c in palette]
    def nearest(c, pal):
        return palette[min(range(len(pal)), key=lambda i: sum((x - y) ** 2 for x, y in zip(c, pal[i])))]
    w, h = frame.size
    src = frame.load()
    who = {(x, y): 1 if src[x, y][1] - max(src[x, y][0], src[x, y][2]) > 15 else 0
           for y in range(h) for x in range(w) if src[x, y][3]}
    # The victim's outline is too dark to keep much tint: specks of it the thrower took go back.
    for blob in blobs({p for p, k in who.items() if k == 0}):
        if len(blob) < 12:
            who.update(dict.fromkeys(blob, 1))
    layers = [Image.new("RGBA", frame.size), Image.new("RGBA", frame.size)]
    out = [l.load() for l in layers]
    for (x, y), k in who.items():
        out[k][x, y] = (*nearest(src[x, y][:3], tinted if k else palette), 255)
    return layers


def blobs(pixels):
    """The 8-connected groups of a set of pixels."""
    left = set(pixels)
    while left:
        todo = [left.pop()]
        blob = list(todo)
        while todo:
            x, y = todo.pop()
            for n in ((x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                if n in left:
                    left.remove(n)
                    todo.append(n)
                    blob.append(n)
        yield blob


def export(frames, clock, name, tag, origin):
    """One export from a frame index per game frame; a run of one index is one frame held."""
    runs = []
    for i in clock:
        if runs and runs[-1][0] == i:
            runs[-1][1] += 1
        else:
            runs.append([i, 1])
    w, h = frames[0].size
    sheet = Image.new("RGBA", (w * len(runs), h))
    for k, (i, _) in enumerate(runs):
        sheet.paste(frames[i], (k * w, 0))
    out = ART / name
    sheet.save(out / f"{tag}.png")
    ox, oy = origin
    (out / f"{tag}.json").write_text(json.dumps({
        "frames": [{"frame": {"x": k * w, "y": 0, "w": w, "h": h}, "duration": round(n * FRAME_MS)}
                   for k, (_, n) in enumerate(runs)],
        "meta": {
            "image": f"{tag}.png",
            "frameTags": [{"name": tag, "from": 0, "to": len(runs) - 1, "direction": "forward"}],
            "slices": [{"name": "origin", "keys": [{"frame": 0, "bounds": {"x": ox, "y": oy - 1, "w": 1, "h": 1},
                                                    "pivot": {"x": 0, "y": 1}}]}],
        },
    }, indent=1) + "\n")
    print(f"{name}/{tag}.json: {len(runs)} drawings over {len(clock)} game frames, origin {origin}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("base")
    s.add_argument("out")
    s.add_argument("--gap", type=int, default=72, help="px between the two pairs of feet")
    t = sub.add_parser("split")
    t.add_argument("job")
    t.add_argument("name")
    t.add_argument("thrower")
    t.add_argument("victim")
    t.add_argument("--total", type=int, required=True, help="the throw move's startup + active + recovery")
    t.add_argument("--connect", type=int, required=True, help="the move's frame the throw lands on (its startup)")
    t.add_argument("--hitstun", type=int, required=True, help="the victim's frames in the thrown state")
    t.add_argument("--grab", type=int, default=1, help="the generated frame of the hands on the collar")
    t.add_argument("--hold", type=int, default=2, help="game frames each later generated frame is shown")
    a = p.parse_args()

    if a.cmd == "start":
        start(a.base, a.out, a.gap)
        return

    frames = pixellab.frames_of(a.job)
    base = Image.open(ART / a.name / "pixellab" / f"{a.name}_160_west.png").convert("RGBA")
    palette = sorted({c[:3] for c in base.getdata() if c[3]})
    layers = [split(f, palette) for f in frames]
    # The thrower faces west and is flipped like every other clip; the victim already faces east.
    thrower = [l[0].transpose(Image.FLIP_LEFT_RIGHT) for l in layers]
    victim = [l[1] for l in layers]

    # The game clock: the input frame until the reach, the grab on the connect, then the rest.
    clock = [min(a.grab, f * a.grab // max(a.connect - 1, 1)) if f < a.connect else
             min(len(frames) - 1, a.grab + 1 + (f - a.connect - 1) // a.hold) if f > a.connect else a.grab
             for f in range(a.total)]
    export(thrower, clock, a.name, a.thrower, pixellab.feet(thrower[0]))
    export(victim, [clock[min(a.connect + v, a.total - 1)] for v in range(a.hitstun)], a.name, a.victim,
           pixellab.feet(victim[0]))
    gap = pixellab.feet(thrower[0])[0], frames[0].width - pixellab.feet(victim[0])[0]
    print(f"feet {gap[1] - gap[0]} px apart: throwDistance {(gap[1] - gap[0]) / 2.4:.1f} units")


if __name__ == "__main__":
    main()
