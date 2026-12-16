#!/usr/bin/env python3
"""Flap as the victim of every throw, installed on the clocks of the throws themselves.

python3 art/caught.py

The thrower's drawings are fixed by the clips with Relu (art/grabs.py), and Relu's outline is too small for
Flap (D218). So Flap was animated alone, at his own size, and each drawing is put where Relu was held in the
same one. The view draws a held victim in front, so he is cut here where the thrower's arms go round him.

Art tooling only (D137): not part of the engine, not ported.
"""

import json

from PIL import Image

import grabs
import pair
import pixellab
import pump

# PixelLab jobs by the letter their drawings go by below.
CLIPS = {
    "H": "d013af19-1b87-4c1e-88a0-9ddbb7d09f1b",  # hung by the collar
    "F": "5f3a07f9-109a-4c92-84c8-4f921924348f",  # tipped over backwards until upside down
    "G": "db40e053-d37e-4d29-a08f-398206926ad8",  # the same, slower
    "P": "d6ff9953-55dd-4ef8-89eb-034f62a4706e",  # laid flat in the air
    "C": "8195bab8-3cda-4a70-b78b-59ebed2b9b5e",  # carried
    "S": "fb1dcca4-29c4-4f13-b6ae-c6ce0df852b2",  # slammed on his back
    "T": "dc56eb7a-9dde-489b-bfca-6d94b3b0c16d",  # spun upside down
    "R": "b9dc6f3c-f575-4ed7-8283-2aa85960ab7f",  # whirled flat
}
# The thrower finished by inpaint_image_pro_flash where Relu hid him: four poses a job, on a 2 by 2 sheet.
WHOLE = {
    "fedcc16e-bf76-487d-876b-22ed405ef10c": "- - c9 c10",
    "4689e2f8-a781-4952-bae5-c696aedba6ef": "- - c6 c7",
    "26c00f70-7d14-4926-a002-62e4a5a1b355": "c8 - r4 -",
    "bf873f58-fd2a-47d6-b091-df0dddcd5469": "d3 d4 s4 s5",
    "b2bc38f3-e0fc-444b-83f1-834a939d5f94": "v0 v1 v2 v3",
    "573323da-bd19-4ac2-81bd-274a71cd47f2": "v4 v5 v6 v7",
    "16c0e136-ff70-4a10-b0d9-3b93bd10008c": "s6 d5 l2 l15",
    "3774ea2b-ea35-4e84-9a71-1dd807e70659": "w1 w2 w3 w4",
    "eec75e4a-0c38-42ac-b810-17e26a8e6835": "w5 l16 l17 -",
}
# Each pose's drawing, ~ if turned left to right, the edge it shares with Relu's in that pose (Top, Bottom
# or Middle) or S for where he stood when he was caught, and the px it is then moved by.
POSES = {
    "a2": "F0 S", "a3": "F0 S", "a4": "H3 S", "a5": "H3 S",
    "a6": "H8 T", "a7": "H9 T", "a8": "H10 T", "a9": "H11 T", "a10": "H12 T", "a11": "H7 T", "a12": "H8 T",
    "a13": "H7 T", "a14": "F2 M", "a15": "F3 M", "a16": "F4 M", "a17": "F6 M",
    "d3": "F1 S", "d4": "C3 M", "d5": "F5 M", "d6": "T0 B", "d8": "T0 B", "d10": "T0 B", "d11": "T0 B",
    "d13": "S4 B", "d14": "S6 B", "d15": "S7 B",
    "w1": "T0 B", "w2": "T1 B 12 0", "w3": "T3 B 6 0", "w4": "T4 B", "w5": "T5 B", "w14": "T6 B", "w15": "T7 B", "w16": "T0 B",
    "r3": "F1 S", "r4": "C0 M",
    **{f"c{i}": "C9 M" for i in range(6, 11)},  # one drawing, or the arm round him seems to flicker
    "v0": "C9 M", "v1": "F2 M -10 12", "v2": "G2 M -8 10", "v3": "G3 M -2 4", "v4": "F3 M -2 12", "v5": "F4 M", "v6": "F4 M",
    "v7": "F4 B 8 0",
    "s4": "F0 S", "s5": "F1 S", "s6": "P1 M", "s7": "P8 M", "s10": "P16 M", "s16": "P16 M", "s17": "F4 M",
    "s18": "S4 B", "s19": "S7 B",
    "l1": "P16 M", "l2": "G4 M", "l12": "S16 B", "l14": "S7 B", "l15": "F4 B", "l16": "G3 M", "l17": "F2 M",
    "l18": "C4 M", "l19": "~G3 M", "l20": "~P16 M",
    **{f"b{i}": "P16 M" for i in range(1, 8)},
    **{f"o{i}": f"R{i} M" for i in range(1, 16)},
    # Relu's own throw.
    "x0": "F0 B", "x1": "H0 B", "x2": "H0 B", "x3": "H3 B", "x4": "H3 B", "x5": "F1 B", "x6": "F1 B",
    "x7": "C0 B", "x8": "C2 B", "x9": "F2 B", "x10": "F3 B",
}
BEHIND = {"w14", "w15", *(f"x{i}" for i in range(11))}  # past the thrower's back, and in Relu's sleeves
# The thrower's limbs drawn in by hand, from a point to a point and a radius: a fist that went to Relu in the
# split, and the arm between the dive's elbow and Flap.
LIMB = {"r3": (106, 177, 106, 177, 8), "v0": (98, 143, 112, 120, 9), "v1": (88, 147, 102, 124, 9), "v2": (76, 153, 92, 132, 9)}
W, H = pair.SIZE + 2 * grabs.SIDE, pair.SIZE + grabs.LEAP  # the canvas grabs.placed lifts and turns on


def victims():
    """Relu's victim drawings with the thrower's over them, west-facing on the pair's canvas."""
    out = {n: (t, v) for n, (t, v) in grabs.pairs().items() if v.getbbox()}
    # Relu's own throw: his half opens a drawing earlier and faces the other way.
    halves = []
    for tag in "LPLK", "thrown_relu_LPLK":
        meta = json.loads((grabs.ART / f"relu/{tag}.json").read_text())
        sheet = Image.open(grabs.ART / f"relu/{tag}.png").convert("RGBA")
        halves.append([sheet.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])) for r in (f["frame"] for f in meta["frames"])])
    for i, (t, v) in enumerate(zip(halves[0][1:], halves[1])):
        out[f"x{i}"] = t.transpose(Image.FLIP_LEFT_RIGHT), v
    return out


COLOURS = sorted({c[:3] for c in pair.still("flap", "idle")[0].get_flattened_data() if c[3]})
SKIN, RIM = (207, 145, 116), (89, 62, 55)  # his lit skin, and its outline
SEEN = {}


def nearest(c):
    if c not in SEEN:
        SEEN[c] = min(COLOURS, key=lambda q: sum((a - b) ** 2 for a, b in zip(c, q)))
    return SEEN[c]


def opaque(img):
    px = img.load()
    return {(x, y) for y in range(img.height) for x in range(img.width) if px[x, y][3] > 128}


def patched(img, holes):
    """Each hole filled with the drawing's nearest pixel."""
    px, body = img.load(), opaque(img) - holes
    for x, y in holes:
        near = [(abs(dx) + abs(dy), (x + dx, y + dy)) for dx in range(-9, 10) for dy in range(-9, 10)
                if (x + dx, y + dy) in body]
        px[x, y] = px[min(near)[1]] if near else (0, 0, 0, 0)


def drawing(name):
    """One of Flap's drawings, trimmed, in his colours and free of dust."""
    img = pixellab.frames_of(CLIPS[name[0]])[int(name[1:])]
    px, body = img.load(), opaque(img)
    puffs = {p for p in body if min(px[p][:3]) > 165 and max(px[p][:3]) - min(px[p][:3]) < 30} if name[0] == "S" else set()
    dust = {p for blob in pair.blobs(puffs) if len(blob) > 14 for p in blob}
    man = set(max(pair.blobs(body - dust), key=len))
    # Dust with the man on both sides of it lies over him.
    over = {(x, y) for x, y in dust if any((x - d, y) in man for d in range(1, 15)) and any((x + d, y) in man for d in range(1, 15))}
    for p in body - man - over:
        px[p] = (0, 0, 0, 0)
    patched(img, over)
    for p in man | over:
        px[p] = (*nearest(px[p][:3]), 255) if px[p][3] else px[p]
    return img


def whole(poses):
    """The finished thrower of each pose in WHOLE, on the pair's canvas."""
    out = {}
    for job, names in WHOLE.items():
        sheet = pixellab.frames_of(job)[0]
        for k, n in enumerate(names.split()):
            if n == "-":  # not held in it, or finished with a head or a limb too many
                continue
            both = poses[n][0].copy()
            both.alpha_composite(poses[n][1])
            x0, y0, x1, y1 = both.getbbox()
            # Each was laid in its cell by the side Relu hid.
            x = {"v": 2 - x0, "l": 126 - x1}.get(n[0], 64 - (x0 + x1) // 2)
            y = 126 - y1 if n == "s5" or n[0] == "w" else 64 - (y0 + y1) // 2 if y1 - y0 < 126 else 2 - y0
            left, top = k % 2 * 128, k // 2 * 128
            out[n] = Image.new("RGBA", both.size)
            out[n].paste(sheet.crop((left, top, left + 128, top + 128)), (-x, -y))
    return out


def arms(thrower, near):
    """The thrower's skin and its outline: what goes round the man he holds, or of that only the near arm."""
    px, body = thrower.load(), opaque(thrower)
    skin = {p for p in body if px[p][0] > 80 and px[p][0] - px[p][2] > 25}
    blobs = [b for b in pair.blobs(skin) if len(b) > 30]
    skin = {p for b in ([max(blobs, key=lambda b: max(y for _, y in b))] if near else blobs) for p in b}
    return {q for x, y in skin for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (q := (x + dx, y + dy)) in body}


def drawn(x0, y0, x1, y1, r):
    """A limb's pixels: lit skin with an outline, open on the right, where it runs into the arm."""
    out = {}
    for x in range(min(x0, x1) - r, max(x0, x1) + r + 1):
        for y in range(min(y0, y1) - r, max(y0, y1) + r + 1):
            dx, dy = x1 - x0, y1 - y0
            t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy or 1)))
            far = ((x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2) ** 0.5
            if far <= r + 0.2:
                out[x, y] = (*(RIM if far > r - 1 and x < x1 + 3 else SKIN), 255)
    return out


def held(pose, thrower, relu, full=None):
    """Flap in a pose on the wide canvas, cut where the thrower's arms go round him, and the pixels of it that
    are the thrower's: what Relu hid of him and Flap does not."""
    name, edge, *move = POSES[pose].split()
    man, (dx, dy) = drawing(name.strip("~")), map(int, move or (0, 0))
    bx, by, *_ = man.getbbox()
    man = man.crop(man.getbbox())
    if name[0] == "~":
        man = man.transpose(Image.FLIP_LEFT_RIGHT)
    x0, y0, x1, y1 = relu.getbbox()
    x = (x0 + x1 - man.width) // 2
    if edge == "S":  # the clips start with his feet at 128, 200
        x, y = bx - 128 + pair.FEET[0] - pair.GAP, by - 200 + pair.FEET[1]
    else:
        y = {"T": y0, "B": y1 - man.height, "M": (y0 + y1 - man.height) // 2}[edge]
    out = wide(man, x + dx, y + dy)
    over, was = wide(thrower), opaque(wide(relu))
    px = out.load()
    for p in opaque(over) if pose in BEHIND else arms(over, pose[0] == "v" or pose == "a13"):
        px[p] = (0, 0, 0, 0)
    limb = {(x + grabs.SIDE, y + grabs.LEAP): c for (x, y), c in drawn(*LIMB[pose]).items()} if pose in LIMB else {}
    for p, c in limb.items():
        if pose == "r3" or not px[p][3] and not over.getpixel(p)[3]:
            px[p] = c
    both = out.copy()
    both.alpha_composite(over)
    here = opaque(both)
    if full:
        # Relu's head was never in front of him, and was sometimes finished as a second one of his.
        f, (hx0, hy0, hx1, hy1) = wide(full), grabs.HEADS[pose]
        fill = {(x, y) for x, y in opaque(f) & was - here
                if pose[0] not in "crv" or not (hx0 <= x - grabs.SIDE < hx1 and hy0 <= y - grabs.LEAP < hy1)}
        fill = {p for blob in pair.blobs(fill) if len(blob) > 12 for p in blob}
        if pose[0] == "v":  # the finished heads and arms of the dive would stick out from behind Flap
            fill = {p for p in fill if f.getpixel(p)[0] - f.getpixel(p)[2] < 17}
        for p in fill:
            px[p] = (*nearest(f.getpixel(p)[:3]), 255)
        if pose[0] == "c":
            # His forearm ends where it goes behind Flap's back: no hand, only an outline.
            skin = {p for p in arms(over, False) if p[0] < 200 and over.getpixel(p)[0] > 150 and p[1] < 300}
            for x, y in {p for p in fill if p[1] < max(y for _, y in skin) or px[p][0] - px[p][2] > 25}:
                px[x, y] = (0, 0, 0, 0)
            edge = {q for x, y in skin for q in ((x - 1, y), (x, y - 1), (x, y + 1)) if q in was and not px[q][3] and not over.getpixel(q)[3]}
            for p in edge:
                px[p] = (*RIM, 255)
            fill |= edge
        return out, fill | limb.keys()
    gap = {(x, y) for x in range(W) for y in range(H)} - here
    fill = {p for blob in pair.blobs(gap) if all(0 < x < W - 1 and 0 < y < H - 1 for x, y in blob) for p in blob if p in was}
    patched(both, fill)
    for p in fill:
        px[p] = both.getpixel(p)
    return out, fill | limb.keys()


def wide(img, x=0, y=0):
    out = Image.new("RGBA", (W, H))
    out.paste(img, (grabs.SIDE + x, grabs.LEAP + y))
    return out


def install(poses):
    full = whole(poses)
    flap = {n: held(n, *poses[n], full.get(n)) for n in POSES}
    lying, (ox, oy) = pair.still("flap", "knockdown_floor")
    lying = wide(lying, pair.FEET[0] - pair.GAP - ox, pair.FEET[1] - oy)
    feet = grabs.SIDE + pair.FEET[0] - pair.GAP, grabs.LEAP + pair.FEET[1]

    def lifted(at, ex):
        name, height = at
        bare = name.strip("~")
        # Let go, he lies as his own knockdown opens (D155), under whatever the thrower has over him.
        img = (flap[bare][0] if bare in flap else lying).copy()
        for p in flap[bare][1] if ex and bare in flap else ():
            img.putpixel(p, pump.flushed(img.getpixel(p), 1))  # the thrower is red in an EX (D210)
        if bare not in flap:
            for p in opaque(wide(poses[bare][0])):
                img.putpixel(p, (0, 0, 0, 0))
        out, x = Image.new("RGBA", (W, H)), 0
        if name[0] == "~":
            img, x = img.transpose(Image.FLIP_LEFT_RIGHT), 2 * grabs.TURN - pair.SIZE + 1
        out.paste(img, (x, -height))
        return out
    for mv in json.loads(grabs.DATA.read_text())["moves"]:
        if mv["id"] in grabs.GRABS:
            clock, n = grabs.landed(mv["id"], mv)
            ex = mv["input"]["button"] in ("PP", "KK")
            grabs.install(lambda at: lifted(at, ex), clock[:n], "flap", f"thrown_flap_{mv['id']}", feet)
    meta = json.loads((grabs.ART / "relu/thrown_relu_LPLK.json").read_text())
    clock = [f"x{i}" for i, f in enumerate(meta["frames"]) for _ in range(round(f["duration"] / pair.FRAME_MS))]
    o = meta["meta"]["slices"][0]["keys"][0]["bounds"]
    grabs.install(lambda n: flap[n][0], clock, "flap", "thrown_relu_LPLK", (grabs.SIDE + o["x"], grabs.LEAP + o["y"] + 1))


if __name__ == "__main__":
    install(victims())
