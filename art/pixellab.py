#!/usr/bin/env python3
"""One PixelLab animation as an Aseprite-style export in art/<name>/, ready for tools/sprites.py.

python3 art/pixellab.py <animate_image_pixminimax job id> <name> <tag> [--hold N] [--keep-first] [--frames A:B|i,j,k] [--settle] [--shift N] [--clean] [--center] [--reverse] [--origin X,Y] [--palette PNG]

Art tooling only (D137): not part of the engine, not ported.
"""

import argparse
import io
import json
import pathlib
import urllib.error
import urllib.request

from PIL import Image

ART = pathlib.Path(__file__).resolve().parent
FRAME_MS = 1000 / 60


def frames_of(job):
    """The frames of one animation job, fetched by index until PixelLab answers 404."""
    frames = []
    while True:
        url = f"https://api.pixellab.ai/mcp/images/{job}/download?index={len(frames)}"
        try:
            with urllib.request.urlopen(url) as r:
                frames.append(Image.open(io.BytesIO(r.read())).convert("RGBA"))
        except urllib.error.HTTPError as e:
            if e.code == 404 and frames:
                return frames
            raise


def feet(img):
    """The middle of the stance, and a floor line halfway between the near foot and the far one."""
    a = img.getchannel("A")
    w, h = img.size
    rows = [y for y in range(h) if any(a.getpixel((x, y)) for x in range(w))]
    bottom = rows[-1]
    # The 3/4 view draws the far foot higher; each leg column's lowest pixel finds both feet.
    lows = sorted(max(y for y in range(bottom - 20, bottom + 1) if a.getpixel((x, y)))
                  for x in range(w) if any(a.getpixel((x, y)) for y in range(bottom - 20, bottom + 1)))
    far = lows[len(lows) // 2]
    xs = [x for y in range(far - 3, bottom + 1) for x in range(w) if a.getpixel((x, y))]
    return (min(xs) + max(xs)) // 2, (bottom + far) // 2 + 1


def snapped(img, palette_png):
    """img with every opaque pixel moved to the nearest colour of palette_png."""
    pal = {p[:3] for p in Image.open(palette_png).convert("RGBA").get_flattened_data() if p[3] == 255}
    near, out = {}, img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            c = px[x, y]
            if c[3]:
                if c[:3] not in near:
                    near[c[:3]] = min(pal, key=lambda q: sum((u - v) ** 2 for u, v in zip(q, c)))
                px[x, y] = near[c[:3]] + (c[3],)
    return out


def cleaned(img):
    """img with only its largest 8-connected blob: drops a drawn streak, flash or stray hand floating beside the body."""
    w, h = img.size
    a = img.getchannel("A").load()
    seen, best = set(), []
    for start in ((x, y) for y in range(h) for x in range(w)):
        if start in seen or not a[start]:
            continue
        blob, todo = [], [start]
        seen.add(start)
        while todo:
            x, y = todo.pop()
            blob.append((x, y))
            for nx in (x - 1, x, x + 1):
                for ny in (y - 1, y, y + 1):
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and a[nx, ny]:
                        seen.add((nx, ny))
                        todo.append((nx, ny))
        best = max(best, blob, key=len)
    out = Image.new("RGBA", img.size)
    px, src = out.load(), img.load()
    for p in best:
        px[p] = src[p]
    return out


def settled(img, dx, dy):
    """img moved by (dx, dy) in its canvas, refusing to cut any of it off."""
    out = Image.new("RGBA", img.size)
    out.paste(img, (dx, dy))
    if out.getchannel("A").histogram()[0] != img.getchannel("A").histogram()[0]:
        raise SystemExit(f"moving the frame by ({dx}, {dy}) pushes it out of its canvas")
    return out


def export(frames, name, tag, hold, origin):
    w, h = frames[0].size
    sheet = Image.new("RGBA", (w * len(frames), h))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * w, 0))
    ox, oy = origin
    out = ART / name
    out.mkdir(exist_ok=True)
    file = tag.replace(">", "-")
    sheet.save(out / f"{file}.png")
    (out / f"{file}.json").write_text(json.dumps({
        "frames": [{"frame": {"x": i * w, "y": 0, "w": w, "h": h}, "duration": round(hold * FRAME_MS)}
                   for i in range(len(frames))],
        "meta": {
            "image": f"{file}.png",
            "frameTags": [{"name": tag, "from": 0, "to": len(frames) - 1, "direction": "forward"}],
            # The pivot is the feet; bounds are one pixel so the pivot is the point itself.
            "slices": [{"name": "origin", "keys": [{"frame": 0, "bounds": {"x": ox, "y": oy - 1, "w": 1, "h": 1},
                                                    "pivot": {"x": 0, "y": 1}}]}],
        },
    }, indent=1) + "\n")
    return out / f"{file}.json", (ox, oy)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("job", help="animate_image_pixminimax job id")
    p.add_argument("name", help="art/<name>/, the character's sprite key")
    p.add_argument("tag", help="move id or state name (D113)")
    p.add_argument("--hold", type=int, default=8, help="game frames each drawn frame is shown")
    p.add_argument("--keep-first", action="store_true", help="keep frame 0, the input image")
    p.add_argument("--frames", default=":", help="A:B, a Python slice of the generated frames, or a list like "
                   "0,2,5: drops a start that repeats the input, a tail that leaves the pose, or a drawn effect")
    p.add_argument("--origin", help="X,Y feet to use instead of the input's: for a clip that starts from another "
                   "clip's frame, such as a crouch loop from the crouch pose")
    p.add_argument("--reverse", action="store_true",
                   help="play the frames backwards: a forward walk played back is a walk backwards")
    p.add_argument("--center", action="store_true",
                   help="move every frame sideways so its middle sits over the base's: for a clip whose body "
                        "travels away from the fighter's position (a fall onto the back)")
    p.add_argument("--clean", action="store_true",
                   help="keep only each frame's largest blob, dropping effects drawn apart from the body")
    p.add_argument("--shift", type=int, default=0,
                   help="move every frame this many pixels forward, after --center: a throw's victim drawn "
                        "nearer the thrower than its own position (D156)")
    p.add_argument("--travel", type=int, default=0,
                   help="pixels the sim slides the fighter over the clip at constant speed, negative for back "
                        "(a backdash): drawings on the floor keep their feet planted and the rest fly the distance")
    p.add_argument("--before", default="",
                   help="TAG:FRAMES of the character's installed art played first, comma-separated: a prejump's "
                        "squat as the load of a hop")
    p.add_argument("--settle", action="store_true",
                   help="move every frame so the first kept one's feet sit on the base's: for a clip that "
                        "travels in its canvas (jump), as the sim already moves the fighter")
    p.add_argument("--palette", help="PNG whose colours every pixel snaps to: the base, for a clip built on a "
                                     "redrawn pose whose palette drifted")
    a = p.parse_args()

    frames = frames_of(a.job)
    # Every clip starts from the same base, so the base's feet register them all on one point.
    base = frames[0]
    if not a.keep_first:
        frames = frames[1:]
    if ":" in a.frames:
        frames = frames[slice(*(int(n) if n else None for n in a.frames.split(":")))]
    else:
        frames = [frames[int(n)] for n in a.frames.split(",")]
    if a.reverse:
        frames.reverse()
    if a.clean:
        frames = [cleaned(f) for f in frames]
    if a.palette:
        frames = [snapped(f, a.palette) for f in frames]
    # PixelLab's west view is the better pose; the game wants right-facing art and mirrors it.
    frames = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in frames]
    if a.before:
        tag, picks = a.before.split(":")
        sheet = Image.open(ART / a.name / f"{tag}.png").convert("RGBA")
        h = sheet.height
        frames = [sheet.crop((int(n) * h, 0, int(n) * h + h, h)) for n in picks.split(",")] + frames
    if not frames:
        raise SystemExit(f"--frames {a.frames} keeps no frame")
    origin = (tuple(map(int, a.origin.split(","))) if a.origin
              else feet(base.transpose(Image.FLIP_LEFT_RIGHT)))
    if a.settle:
        own = feet(frames[0])
        frames = [settled(f, origin[0] - own[0], origin[1] - own[1]) for f in frames]
    if a.center:
        mid = sum(base.transpose(Image.FLIP_LEFT_RIGHT).getbbox()[0::2]) // 2
        # 64 px more canvas on the right for a lying heavyweight; tools/sprites.py trims it.
        frames = [settled(f.crop((0, 0, f.width + 64, f.height)), mid - sum(f.getbbox()[0::2]) // 2, 0)
                  for f in frames]
    # Moving the feet back is moving every frame forward, and it cannot run out of canvas.
    origin = (origin[0] - a.shift, origin[1])
    if a.travel:
        # One drawing per game frame, each moved by where it should be less where the sim has put it.
        frames, hold, pad = [f for f in frames for _ in range(a.hold)], a.hold, abs(a.travel)
        a.hold, n = 1, len(frames)
        air = [t for t, f in enumerate(frames) if f.getbbox()[3] < origin[1] - 2]
        lo, hi = air[0], air[-1]
        want = [0 if t < lo else a.travel if t > hi else a.travel * (t - lo + 1) // (hi - lo + 2) for t in range(n)]
        frames = [settled(f.crop((-pad, 0, f.width + pad, f.height)), want[t] - a.travel * t // n, 0)
                  for t, f in enumerate(frames)]
        origin = (origin[0] + pad, origin[1])
    path, origin = export(frames, a.name, a.tag, a.hold, origin)
    print(f"{path.relative_to(ART.parent)}: {len(frames)} frames, {frames[0].size[0]}x{frames[0].size[1]}, "
          f"origin {origin}, {a.hold} game frames each")


if __name__ == "__main__":
    main()
