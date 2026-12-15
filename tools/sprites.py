#!/usr/bin/env python3
"""Placeholder sprite sheets, generated rather than drawn.

python3 tools/sprites.py
"""

import json
import pathlib
import sys
import tempfile

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "client" / "public" / "sprites"
# Hand-drawn Aseprite exports, art/<name>/*.{png,json}.
ART = ROOT / "art"
# The largest texture every WebGL device is safe to assume.
MAX_TEXTURE = 4096
FRAME_MS = 1000 / 60

# The placeholder canvas, used until a character has a drawn export, whose own
# canvas then wins.
CELL = (230, 192)
# The feet, matching the simulation's coordinate origin.
ORIGIN = (77, 182)
# Screen px per placeholder px: the metrics below were written at 2 px per unit, the world is 2.4 (D140).
PX = 1.2

# Frames per animation, by category.
FRAMES = {
    "idle": 6, "walk": 6, "crouch": 4, "crouched": 1, "dash": 5, "jump": 5,
    "stun": 4, "block": 3, "thrown": 6, "down": 8,
    "normal": 6, "air": 4, "special": 8, "super": 12, "throw": 6,
}

# Game frames each placeholder drawing is held in the tags that loop.
HOLD = {"idle": 8, "walk": 5}

# The thirteen state tags, `crouch_loop`, which the view plays once `crouch` has (D148), and
# `crouch_end`, which opens idle after a crouch (D151), and `hitstun_air` for a hit above the
# floor (D153), `blockstun_crouch` for a block out of a crouch (D196), and `knockdown_floor`, a
# knockdown after a throw, which starts lying down (D155);
# `thrown` is the throw tech and any throw without its own victim tag.
STATE_TAGS = [
    ("idle", "idle"), ("walk_f", "walk"), ("walk_b", "walk"),
    ("crouch", "crouch"), ("crouch_loop", "crouched"), ("crouch_end", "crouched"),
    ("dash", "dash"), ("dash_b", "dash"),
    ("prejump", "crouch"), ("jump", "jump"), ("landing", "crouch"),
    ("hitstun", "stun"), ("hitstun_air", "stun"), ("blockstun", "block"), ("blockstun_crouch", "crouched"),
    ("thrown", "thrown"), ("knockdown", "down"), ("knockdown_floor", "down"),
]

# Silhouette metrics, in sim units at 1 px each, measured up from the feet.
BODIES = {
    # Relu carries a neck: the head clears the shoulders, so the outline is a
    # column with a notch.
    "relu": dict(
        height=96, head_r=9, head_y=86, shoulder_w=34, hip_w=24,
        torso_top=74, torso_bot=44, leg_w=9, arm_w=7,
        fill=(214, 206, 188), shade=(150, 142, 126), tails=True,
    ),
    "flap": dict(
        height=104, head_r=11, head_y=90, shoulder_w=58, hip_w=38,
        torso_top=84, torso_bot=48, leg_w=14, arm_w=12,
        fill=(196, 150, 118), shade=(134, 100, 78), tails=False,
    ),
}
# A character added to the roster before anyone gives it a silhouette.
DEFAULT_BODY = dict(BODIES["relu"], fill=(170, 170, 170), shade=(110, 110, 110), tails=False)


def thrown_tag(thrower, mv):
    """The victim's tag for one grab, named by the thrower too: both characters have an LPLK (D143)."""
    return f"thrown_{thrower}_{mv['id']}" if mv.get("throw") else ""


def move_category(mv):
    mid, motion = mv["id"], mv.get("input", {}).get("motion", "")
    if mv.get("super"):
        return "super"
    if mid.startswith("j"):
        return "air"
    if motion:
        return "special"
    if mid in ("LPLK",):
        return "throw"
    return "normal"


def tags_for(key, rosters):
    """Every tag this character's sheet must carry, in draw order: states, its moves and each grab's miss (D160), then being thrown by every grab in the roster."""
    moves = rosters[key]["moves"]
    tags = list(STATE_TAGS) + [(mv["id"], move_category(mv)) for mv in moves]
    tags += [(f"{mv['id']}_whiff", move_category(mv)) for mv in moves if mv.get("throw")]
    tags += [(thrown_tag(name, mv), "thrown") for name, c in rosters.items() for mv in c["moves"] if mv.get("throw")]
    return tags, [mv["id"] for mv in moves], [thrown_tag(key, mv) for mv in moves]


def pose(cat, f, n):
    """Pose parameters for frame f of n."""
    t = f / max(n - 1, 1)
    if cat == "idle":
        return dict(bob=[0, 1, 1, 0, -1, -1][f % 6])
    if cat == "walk":
        return dict(bob=[0, 1, 0, -1][f % 4], split=[0, 6, 9, 6, 0, -6][f % 6])
    if cat == "crouch":
        return dict(squash=1 - 0.3 * min(t * 2, 1))
    if cat == "crouched":
        return dict(squash=0.7)
    if cat == "dash":
        return dict(lean=4 + 6 * t, split=8, squash=0.94)
    if cat == "jump":
        return dict(squash=0.92, tuck=0.45 + 0.2 * t, lean=2, bob=int(4 * t))
    if cat == "stun":
        return dict(lean=-13 + 4 * t, bob=-2, tuck=0.1)
    if cat == "block":
        return dict(lean=-3, reach=6, squash=0.97)
    if cat == "thrown":
        return dict(lean=-14 * (1 - t), squash=0.85, bob=int(8 * (1 - t)))
    if cat == "down":
        return dict(down=min(t * 2.2, 1.0))
    # Attacks: wind up, extend through the active frames, pull back.
    peak = 0.45
    ramp = t / peak if t < peak else max(0.0, 1 - (t - peak) / (1 - peak))
    depth = {"normal": 26, "air": 22, "special": 34, "super": 40, "throw": 20}[cat]
    return dict(reach=depth * ramp, lean=3 * ramp, squash=1 - 0.05 * ramp)


def draw(d, body, p, ox, oy):
    """One fighter into the cell whose origin is (ox, oy)."""
    bob = p.get("bob", 0)
    squash = p.get("squash", 1.0)
    lean = p.get("lean", 0)
    reach = p.get("reach", 0)
    split = p.get("split", 0)
    down = p.get("down", 0)
    tuck = p.get("tuck", 0)

    fill, shade = body["fill"], body["shade"]
    # A body laid flat is as long as it was tall, so it has to be pulled back
    # over the origin or half of it lands outside the cell.
    recentre = -down * body["height"] * 0.42

    def box(x0, y0, x1, y1, color):
        """Local coords: x forward from centre, y up from the feet."""
        pts = []
        for x, y in ((x0, y0), (x1, y1)):
            y = y * squash + bob
            # Lying down: rotate the whole body onto its back about the feet.
            if down:
                x, y = x + y * down * 0.95 + recentre, y * (1 - down * 0.86)
            pts.append((ox + PX * (x + lean * (y / body["height"])), oy - PX * y))
        d.rectangle([min(pts[0][0], pts[1][0]), min(pts[0][1], pts[1][1]),
                     max(pts[0][0], pts[1][0]), max(pts[0][1], pts[1][1])], fill=color)

    hw_s, hw_h = body["shoulder_w"] / 2, body["hip_w"] / 2
    top, bot, lw, aw = body["torso_top"], body["torso_bot"], body["leg_w"], body["arm_w"]

    # Tucked legs come up off the floor rather than shortening the body, which
    # is what makes a jump read as a jump and not as a shorter idle.
    foot = bot * tuck

    # Back leg and back arm first, in shade — two tones is the whole rendering.
    box(-hw_h - split / 2, foot, -hw_h + lw - split / 2, bot, shade)
    box(-hw_s, top - aw, -hw_s + aw, bot + 4, shade)

    # Torso: a tapered stack, which is where the two silhouettes diverge.
    steps = 6
    for i in range(steps):
        y0 = bot + (top - bot) * i / steps
        y1 = bot + (top - bot) * (i + 1) / steps
        w = hw_h + (hw_s - hw_h) * ((i + 1) / steps) ** 1.6
        box(-w, y0, w, y1, fill)

    # Front leg.
    box(hw_h - lw + split / 2, foot, hw_h + split / 2, bot, fill)
    # Front arm, which is the thing that extends on an attack.
    box(hw_s - aw, top - aw, hw_s + reach, top, fill)

    # Head: sunk between Flap's shoulders, clear of Relu's.
    hr, hy = body["head_r"], body["head_y"]
    box(-hr, hy - hr, hr, hy + hr, fill)

    # Relu's belt tails: asymmetry that reads at 96 px and costs two rectangles.
    if body["tails"]:
        box(-hw_h - 7, bot - 2, -hw_h, bot + 3, shade)
        box(-hw_h - 11, bot - 8, -hw_h - 4, bot - 3, shade)


def read_export(src):
    """One Aseprite export: ({tag: [(cell, sim frames), ...]}, canvas, origin)."""
    sheet = json.loads(src.read_text())
    if not isinstance(sheet["frames"], list):
        raise SystemExit(f"{src}: export the sheet as JSON Array, not Hash")
    img = Image.open(src.parent / pathlib.Path(sheet["meta"]["image"]).name).convert("RGBA")

    # Untrimmed frames are the whole canvas, so every one is the same size.
    sizes = {(fr["frame"]["w"], fr["frame"]["h"]) for fr in sheet["frames"]}
    if len(sizes) != 1 or any(fr.get("trimmed") for fr in sheet["frames"]):
        raise SystemExit(f"{src}: frames are trimmed or differ in size ({sorted(sizes)}); "
                         "export untrimmed")
    cell = sizes.pop()

    # A slice keyed per frame is an origin that moves, which is the bug this
    # exists to prevent — the feet are the sim's position, and the boxes hang
    # off it.
    slices = [sl for sl in sheet["meta"].get("slices", []) if sl["name"] == "origin"]
    if slices and len(slices[0]["keys"]) > 1:
        frames = [k["frame"] for k in slices[0]["keys"]]
        raise SystemExit(f"{src}: slice 'origin' moves on frames {frames}; it must stay put — "
                         "the feet are the fighter's position. Undo the move, or delete the "
                         "slice and make it again on frame 1")
    key0 = slices[0]["keys"][0] if slices else {}
    if "pivot" not in key0:
        raise SystemExit(f"{src}: no slice named 'origin' with a pivot at the feet "
                         "(Slice tool, then set its pivot, and export with slices)")
    b, pv = key0["bounds"], key0["pivot"]
    origin = (b["x"] + pv["x"], b["y"] + pv["y"])
    if not (0 <= origin[0] < cell[0] and 0 <= origin[1] < cell[1]):
        raise SystemExit(f"{src}: origin {origin} is outside the {cell[0]}x{cell[1]} canvas")

    out = {}
    for t in sheet["meta"]["frameTags"]:
        # ponytail: forward only.
        if t.get("direction", "forward") != "forward":
            raise SystemExit(f"{src}: tag {t['name']} is {t['direction']}, only forward is read")
        cells = []
        for fr in sheet["frames"][t["from"]:t["to"] + 1]:
            r = fr["frame"]
            crop = img.crop((r["x"], r["y"], r["x"] + cell[0], r["y"] + cell[1]))
            cells.append((crop, max(1, round(fr["duration"] / FRAME_MS))))
        out[t["name"]] = cells
    return out, cell, origin


def drawn(key, art):
    """Every drawn tag for key, lined up in one cell: (tags, cell, origin)."""
    exports = []
    for src in sorted((art / key).glob("*.json")):
        exports.append((src, *read_export(src)))

    left, up = ORIGIN
    right, down = CELL[0] - ORIGIN[0], CELL[1] - ORIGIN[1]
    for _, _, (w, h), (ox, oy) in exports:
        left, right, up, down = max(left, ox), max(right, w - ox), max(up, oy), max(down, h - oy)
    cell, origin = (left + right, up + down), (left, up)

    tags, source = {}, {}
    for src, found, _, (ox, oy) in exports:
        for name, cells in found.items():
            if name in tags:
                raise SystemExit(f"{src}: tag {name!r} is also in {source[name]}; draw it once")
            padded = []
            for crop, reps in cells:
                c = Image.new("RGBA", cell, (0, 0, 0, 0))
                c.paste(crop, (left - ox, up - oy))
                padded.append((c, reps))
            tags[name], source[name] = padded, src.name
    return tags, cell, origin


def build(key, rosters, art=None, out=None):
    art, out = art or ART, out or OUT
    body = BODIES.get(key, DEFAULT_BODY)
    tags, move_tags, thrown_tags = tags_for(key, rosters)
    # Placeholders are drawn on the drawn canvas at the drawn feet, so the
    # two kinds of cell share one size and one anchor.
    have, (cw, ch), origin = drawn(key, art)

    # A projectile's `<move>_shot` or `<move>_left` has no placeholder: an undrawn one is simply not there (D184).
    shots = [f"{mv['id']}_{kind}" for mv in rosters[key]["moves"] if mv.get("projectile") for kind in ("shot", "left")]
    # Nor has `<from>_to_<move>`, how a follow-up opens when it comes out of that move (D187).
    opens = [f"{src}_to_{mv['id']}" for mv in rosters[key]["moves"] for src in mv.get("after", [])]
    # Nor has `<super>_freeze`, what a super plays while it freezes the match (D214).
    freezes = [f"{mv['id']}_freeze" for mv in rosters[key]["moves"] if mv.get("super")]
    tags += [(name, "special") for name in shots + opens + freezes if name in have]

    # A drawn tag the roster never asks for is almost always a typo, and a
    # typo'd tag is silently a placeholder forever.
    for name in sorted(set(have) - {n for n, _ in tags}):
        print(f"{key}: art tag {name!r} matches no state or move, ignored", file=sys.stderr)

    # Every drawing at its cell's size and anchor, then cut down to its own pixels.
    drawings, frame_tags, count = [], [], 0
    for name, cat in tags:
        first = count
        n = len(have[name]) if name in have else FRAMES[cat]
        for f in range(n):
            if name in have:
                cell, reps = have[name][f]
            else:
                cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                draw(ImageDraw.Draw(cell), body, pose(cat, f, n), *origin)
                reps = HOLD.get(cat, 1)
            box = cell.getbbox() or (0, 0, 1, 1)
            drawings.append((cell.crop(box), box, reps, name in have))
            count += reps
        frame_tags.append({"name": name, "from": first, "to": count - 1, "direction": "forward"})

    # Shelf packing, tallest first, a pixel apart so no drawing samples its neighbour.
    # ponytail: one page; a second texture page if a character outgrows 4096x4096.
    at, x, y, shelf, same = {}, 0, 0, 0, {}
    for i in sorted(range(len(drawings)), key=lambda i: -drawings[i][0].height):
        w, h = drawings[i][0].size
        # A drawing that comes back, in this tag or another, is on the sheet once.
        first = same.setdefault((w, h, drawings[i][0].tobytes()), i)
        if first != i:
            at[i] = at[first]
            continue
        if x + w > MAX_TEXTURE:
            x, y, shelf = 0, y + shelf + 1, 0
        at[i] = (x, y)
        x, shelf = x + w + 1, max(shelf, h)
    width = max(at[i][0] + d[0].width for i, d in enumerate(drawings))
    height = y + shelf
    if height > MAX_TEXTURE:
        raise SystemExit(f"{key}: {len(drawings)} drawings need a {width}x{height} sheet, over the "
                         f"{MAX_TEXTURE} px texture limit — a second texture page is the next step")

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    frames = []
    for i, (crop, box, reps, is_drawn) in enumerate(drawings):
        img.paste(crop, at[i])
        # A held pose is one drawing listed several times, not several drawings.
        frames += [{
            "filename": f"{key} {i}.aseprite",
            "frame": {"x": at[i][0], "y": at[i][1], "w": crop.width, "h": crop.height},
            "rotated": False, "trimmed": True,
            "spriteSourceSize": {"x": box[0], "y": box[1], "w": crop.width, "h": crop.height},
            "sourceSize": {"w": cw, "h": ch},
            "duration": round(FRAME_MS) if is_drawn else 100,
        }] * reps
    total = len(drawings)

    out.mkdir(parents=True, exist_ok=True)
    img.save(out / f"{key}.png")
    (out / f"{key}.json").write_text(json.dumps({
        "frames": frames,
        "meta": {
            "app": "tools/sprites.py", "version": "composite" if have else "placeholder",
            "image": f"{key}.png", "format": "RGBA8888",
            "size": {"w": img.width, "h": img.height}, "scale": "1",
            "origin": {"x": origin[0], "y": origin[1]},
            "frameTags": frame_tags,
            # Move index to tag, in roster order.
            "moveTags": move_tags,
            # Move index to the tag the other fighter plays while this move throws them, or "".
            "thrownTags": thrown_tags,
        },
    }, indent=2) + "\n")
    return len(tags), total, len(have), img.size


def check_composite(rosters):
    """Drawn tags replace their placeholders, durations become sim frames, and two exports with different canvases land in one cell lined up on their feet — asserted on two tiny exports in a temp dir."""

    def export(d, name, w, h, origin, tag, durations):
        Image.new("RGBA", (len(durations) * w, h), (255, 0, 0, 255)).save(d / f"{name}.png")
        (d / f"{name}.json").write_text(json.dumps({
            "frames": [{"frame": {"x": i * w, "y": 0, "w": w, "h": h}, "duration": ms}
                       for i, ms in enumerate(durations)],
            "meta": {"image": f"{name}.png", "frameTags": [{"name": tag, "from": 0,
                                                             "to": len(durations) - 1}],
                     "slices": [{"name": "origin", "keys": [{"frame": 0,
                                 "bounds": {"x": origin[0] - 5, "y": origin[1] - 5, "w": 10, "h": 10},
                                 "pivot": {"x": 5, "y": 5}}]}]},
        }))

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        (tmp / "relu").mkdir()
        # Wider behind the feet and taller than the placeholder canvas...
        export(tmp / "relu", "idle", 260, 200, (90, 190), "idle", [100, 17])
        # ...and one that is small, but deeper below its feet than either.
        export(tmp / "relu", "walk", 100, 100, (50, 80), "walk_f", [100])
        build("relu", rosters, art=tmp, out=tmp / "out")
        sheet = json.loads((tmp / "out/relu.json").read_text())
        img = Image.open(tmp / "out/relu.png")

        tags = {t["name"]: t for t in sheet["meta"]["frameTags"]}
        assert (tags["idle"]["from"], tags["idle"]["to"]) == (0, 6), tags["idle"]  # 100 ms = 6, + 1
        assert tags["walk_f"]["to"] - tags["walk_f"]["from"] + 1 == 6
        assert tags["walk_b"]["to"] - tags["walk_b"]["from"] + 1 == FRAMES["walk"] * HOLD["walk"]
        assert len(tags) == len(tags_for("relu", rosters)[0]) and sheet["meta"]["moveTags"]

        # Behind: 90 and above: 190 (idle), below: 20 (walk).
        assert {(f["sourceSize"]["w"], f["sourceSize"]["h"]) for f in sheet["frames"]} == {(260, 210)}
        assert sheet["meta"]["origin"] == {"x": 90, "y": 190}, sheet["meta"]["origin"]
        # The walk drawing is cut to its 100x100 canvas, which sits at (90-50, 190-80) in its cell,
        # and the sheet holds exactly those pixels at its frame.
        fr = sheet["frames"][tags["walk_f"]["from"]]
        assert fr["trimmed"] and fr["spriteSourceSize"] == {"x": 40, "y": 110, "w": 100, "h": 100}, fr
        r = fr["frame"]
        assert (r["w"], r["h"]) == (100, 100)
        assert img.getpixel((r["x"], r["y"]))[3] == 255 and img.getpixel((r["x"] + 99, r["y"] + 99))[3] == 255
        # No two drawings overlap on the sheet.
        rects = {(f["frame"]["x"], f["frame"]["y"], f["frame"]["w"], f["frame"]["h"]) for f in sheet["frames"]}
        for a in rects:
            for b in rects:
                assert a == b or a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] \
                    or b[1] + b[3] <= a[1], (a, b)
    print("composite ok")


def check(rosters):
    """The tag rules, asserted on the real roster."""
    tags, moves, thrown = tags_for("relu", rosters)
    names = [n for n, _ in tags]
    assert len(names) == len(set(names)), "a tag is listed twice"

    # Every strength of a special draws from its own tag (D143).
    assert {"236LK", "236MK", "236HK", "236K", "214P", "prejump", "landing"} <= set(names)

    # Relu is thrown differently by each grab in the roster, his own included.
    assert {"thrown_relu_LPLK", "thrown_flap_LPLK", "thrown_flap_63214HP"} <= set(names)
    assert "LPLK_whiff" in names and "5LP_whiff" not in names
    assert thrown[moves.index("LPLK")] == "thrown_relu_LPLK" and thrown[moves.index("5LP")] == ""

    print("tag rules ok")


# A stage background covers the whole stage at one image pixel per view pixel.
# 1536 is the 320-unit stage at 2.4 px per unit; 300 px above the feet is sky for a zoomed-out view (D141).
STAGE = (1536, 320)
STAGE_FLOOR = 300
# The floor's back edge: fighters stand in front of it, not on it.
FLOOR_BACK = STAGE_FLOOR - 12
# Placeholder stages by name: sky colour and how much it brightens per band, pillar, floor.
PLACEHOLDER_STAGES = {
    "hall": ((18, 20, 28), (1, 2, 3), (30, 36, 50), (42, 47, 56)),
    "dusk": ((40, 18, 30), (4, 2, 1), (52, 30, 40), (58, 44, 40)),
}


def placeholder_stage(sky, step, pillar, floor):
    w, h = STAGE
    img = Image.new("RGB", STAGE)
    d = ImageDraw.Draw(img)
    for i in range(FLOOR_BACK // 10 + 1):
        d.rectangle([0, i * 10, w, i * 10 + 10], fill=tuple(c + i * s for c, s in zip(sky, step)))
    for x in range(40, w, 160):
        top = FLOOR_BACK - 122
        d.rectangle([x, top, x + 56, FLOOR_BACK], fill=pillar)
        d.rectangle([x - 8, top, x + 64, top + 8], fill=tuple(c + 8 for c in pillar))
    d.rectangle([0, FLOOR_BACK, w, h], fill=floor)
    d.line([0, FLOOR_BACK, w, FLOOR_BACK], fill=tuple(c + 28 for c in floor), width=2)
    return img


def build_stages():
    """Every art/stages/<name>.png plus the placeholders, a drawn one winning its name; returns the names."""
    out = OUT.parent / "stages"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    drawn = {p.stem: p for p in (ART / "stages").glob("*.png")}
    for name, palette in PLACEHOLDER_STAGES.items():
        if name not in drawn:
            placeholder_stage(*palette).save(out / f"{name}.png")
    for name, src in drawn.items():
        img = Image.open(src)
        assert img.size == STAGE, f"{src}: {img.size}, a stage is {STAGE}"
        img.save(out / f"{name}.png")
    # Placeholders first, in table order, so the default stage never moves when one is drawn.
    names = list(PLACEHOLDER_STAGES) + sorted(n for n in drawn if n not in PLACEHOLDER_STAGES)
    (ROOT / "client" / "src" / "stages.ts").write_text(
        "// Generated by tools/sprites.py from art/stages/: do not edit.\n"
        f"export const STAGES = {json.dumps(names)}\n"
    )
    return f"{len(names)} ({len(drawn)} drawn)"


if __name__ == "__main__":
    # The whole roster, keyed by the name the client lowercases to find a sheet.
    rosters = {}
    for p in sorted((ROOT / "data" / "characters").glob("*.json")):
        c = json.loads(p.read_text())
        rosters[c["name"].lower()] = c
    check(rosters)
    check_composite(rosters)
    for key in rosters:
        tags, total, art, size = build(key, rosters)
        print(f"{key:5} {tags:3} tags ({art} drawn) {total:4} drawings  {size[0]}x{size[1]}")
    print(f"stages {build_stages()}")
