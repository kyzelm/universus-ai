#!/usr/bin/env python3
"""A throw drawn as one animation of both fighters, split into the thrower's and the victim's exports.

Two clips generated apart never meet at the hands, so the pair is generated together (D157):

python3 art/pair.py start <thrower> <victim> <out dir> [--gap PX]
    pair_start.png, the thrower's stance and, --gap px in front of it, the victim's tinted green, told
    apart by colour; and pair_end.png, the thrower's stance over the victim as `knockdown_floor` opens

animate_image_pixminimax runs between those two, and art/grabs.py splits the result by colour back into
two Aseprite-style exports on the sim's own clock.

Art tooling only (D137): not part of the engine, not ported.
"""

import argparse
import json
import pathlib

from PIL import Image


ART = pathlib.Path(__file__).resolve().parent
FRAME_MS = 1000 / 60


def tint(c):
    """The victim's colour for one of the base's: green, which the base never uses."""
    r, g, b = c[:3]
    return int(r * 0.35), min(255, g + 25), int(b * 0.35)


SIZE, FEET = 256, (202, 248)  # the pair's canvas, and the west-facing thrower's feet in it
GAP = 77  # throwDistance 32


def green(img):
    out = img.copy()
    out.putdata([(*tint(p), p[3]) if p[3] else p for p in img.getdata()])
    return out


def still(name, tag):
    """A character's drawing 0 of a tag, right-facing, and its feet."""
    meta = json.loads((ART / name / f"{tag}.json").read_text())
    r, o = meta["frames"][0]["frame"], meta["meta"]["slices"][0]["keys"][0]["bounds"]
    img = Image.open(ART / name / f"{tag}.png").convert("RGBA")
    return img.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])), (o["x"], o["y"] + 1)


def start(thrower, victim, out, gap):
    t, (tx, ty) = still(thrower, "idle")
    t, tx = t.transpose(Image.FLIP_LEFT_RIGHT), t.width - tx
    for file, tag in (("pair_start", "idle"), ("pair_end", "knockdown_floor")):
        v, (vx, vy) = still(victim, tag)
        # Pasted on a wider canvas and cut back, so an export's empty margin may hang over the edge.
        img = Image.new("RGBA", (3 * SIZE, 3 * SIZE))
        img.paste(green(v), (SIZE + FEET[0] - gap - vx, SIZE + FEET[1] - vy))
        img.alpha_composite(t, (SIZE + FEET[0] - tx, SIZE + FEET[1] - ty))
        img.crop((SIZE, SIZE, 2 * SIZE, 2 * SIZE)).save(pathlib.Path(out) / f"{file}.png")
    print(f"feet {gap} px apart: throwDistance {gap / 2.4:.1f} units")


def split(frame, palette, victims, head=(0, 0, 0, 0), hands=(0, 0, 0, 0), sleeves=False):
    """frame as (thrower, victim), of those two palettes: a pixel is the victim's if it is green, which no
    base colour is (glasses, skin and blacks all have more red or blue than green) and every tinted one
    is, the darks included. Each is replaced by its nearest palette colour, so the victim comes back
    to its own colours. PixelLab draws hair in the coat's greens and the coat's trim in skin's, so head, the
    victim's head as a box, is where hair is brown, and outside it the only warm colour is a hand.
    hands is a box whose warm pixels are all hand; sleeves darkens the arms of a drawing that bared them."""
    tinted = {tint(c): c for c in victims}
    cloth = {t: c for t, c in tinted.items() if c[0] - c[2] < 17}
    hair = {t: c for t, c in tinted.items() if c[0] < 90 and c[0] - c[2] >= 17}
    own = {c: c for c in palette}

    def nearest(c, pal):
        return pal[min(pal, key=lambda q: sum((x - y) ** 2 for x, y in zip(c, q)))]
    w, h = frame.size
    src = frame.load()
    # A streak or puff drawn apart from the bodies is an effect, not a fighter.
    solid = {p for blob in blobs({(x, y) for y in range(h) for x in range(w) if src[x, y][3]})
             if len(blob) >= 300 for p in blob}
    who = {p: 1 if src[p][1] - max(src[p][0], src[p][2]) > 15 else 0 for p in solid}
    # An outline is too dark to keep or refuse much tint: specks of it go back to the fighter around them.
    for k in (1, 0):
        for blob in blobs({p for p, o in who.items() if o == k}):
            if len(blob) < 12:
                who.update(dict.fromkeys(blob, 1 - k))
    # PixelLab gives him a white shirt under the coat: as white as the thrower's glasses, but with green around it.
    white = {p for p, o in who.items() if not o and min(src[p][:3]) > 150 and max(src[p][:3]) - min(src[p][:3]) < 30}
    shirt = set()
    for blob in blobs(white):
        edge = {(x + dx, y + dy) for x, y in blob for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - set(blob)
        if 2 * sum(who.get(p, 0) for p in edge) > len(edge):
            shirt |= set(blob)
            who.update(dict.fromkeys(blob, 1))
    layers = [Image.new("RGBA", frame.size), Image.new("RGBA", frame.size)]
    out = [l.load() for l in layers]
    for p, k in who.items():
        out[k][p] = (*nearest(src[p][:3], tinted if k else own), 255)
    body = {p for p, k in who.items() if k and not (head[0] <= p[0] < head[2] and head[1] <= p[1] < head[3])}
    for p, k in who.items():
        if k and p not in body and 54 < src[p][1] < 95:
            out[1][p] = (*nearest(src[p][:3], hair), 255)
    for p in shirt:
        out[1][p] = (*nearest([v * 0.14 for v in src[p][:3]], cloth), 255)  # his T-shirt is black
    body -= shirt
    body = {p for p in body if not (hands[0] <= p[0] < hands[2] and hands[1] <= p[1] < hands[3])}
    for p in body if sleeves else ():
        if src[p][1] > 110:
            out[1][p] = (*nearest([v * 0.55 for v in src[p][:3]], cloth), 255)
    around = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    for blob in blobs({p for p in body if out[1][p][0] - out[1][p][2] >= 50}):
        inside = set(blob)
        if any(all((x + dx, y + dy) in inside for dx, dy in around) for x, y in blob):
            body -= inside
    for p in body:
        if out[1][p][0] - out[1][p][2] >= 17:
            out[1][p] = (*nearest(src[p][:3], cloth), 255)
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
    p.add_argument("cmd", choices=["start"])
    p.add_argument("thrower")
    p.add_argument("victim")
    p.add_argument("out")
    p.add_argument("--gap", type=int, default=GAP, help="px between the two pairs of feet")
    a = p.parse_args()
    start(a.thrower, a.victim, a.out, a.gap)


if __name__ == "__main__":
    main()
