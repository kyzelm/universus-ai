"""Cuts the captured frames into a trailer. usage: build.py <work dir> relu|flap

The frame numbers below are the segments gen prints."""
import json
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE, NAME = sys.argv[1:3]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
W, H, FPS = 1920, 1080, 60
WHITE, BG = (240, 240, 240), (14, 10, 20)
FONT = f"{REPO}/client/public/fonts/PressStart2P.ttf"
font = lambda size: ImageFont.truetype(FONT, size)
BEAT = 29  # frames a beat of phonk.py, the gap between two slams of Flap's super


def on(hit, before, after):
    """A cut that puts source frame `hit` on a beat, with whole beats on either side."""
    return hit - before * BEAT, hit + after * BEAT, (before + after) * BEAT


# title and end: where the fights start and stop; name: when the fighter appears, all in frames.
# cuts: (first source frame, the one after the last, frames it is shown for).
TRAILERS = {
    "relu": dict(
        color=(180, 140, 255), title=180, name=90, end=1530, total=1800,  # bars 2 and 17 at 160 BPM
        cuts=[
            (1, 146, 145),  # jab > hook > Blitz
            (270, 381, 111),  # Spark > Shoot
            (413, 561, 148),  # charged Flicker > EX Blitz
            (3274, 3327, 53),  # light Flicker
            (3340, 3429, 89),  # Flicker step > punch
            (3518, 3590, 72),  # High Flicker
            (673, 838, 165),  # jump-in kick > standing HP
            (3140, 3242, 102),  # throw
            (2486, 2559, 73),  # charged Flicker >
            (2559, 2609, 100),  # the super's flash at half speed
            (2609, 2901, 292),  # > Spark > 2HP, K.O.
        ],
    ),
    "flap": dict(
        color=(255, 84, 60), title=8 * BEAT, name=4 * BEAT, end=58 * BEAT, total=70 * BEAT,
        cuts=[
            on(124, 3, 3),  # belly flop over a Spark > chop > lariat
            on(396, 3, 1),  # Leg Day Driver
            on(2381, 3, 3),  # Double Scoop
            on(3667, 1, 3),  # Rest-Pause through a punch > chop > lariat
            on(562, 1, 2),  # EX lariat against a jump
            on(1970, 3, 1),  # Pre-Workout Rush through a block
            on(1103, 2, 3),  # PR Attempt
            (4081, 4197, 4 * BEAT),  # a blocked kick, the walk in
            (4197, 4237, 80),  # the kebab at half speed
            (4237, 4270, 4 * BEAT - 80),  # the grab
            (4270, 4328, 2 * BEAT),  # the slams, one a beat
            (4328, 4419, 4 * BEAT),  # the lift, slowed
            (4419, 4419 + 4 * BEAT, 4 * BEAT),  # K.O.
        ],
    ),
}
T = TRAILERS[NAME]
TITLE, END, TOTAL, COLOR = T["title"], T["end"], T["total"], T["color"]

meta = json.load(open(f"{HERE}/{NAME}.json"))
cues = {}
for c in meta["cues"]:
    cues.setdefault(c["frame"], []).append(c["clip"])

# The game part of the timeline: (source frame, first time this frame is shown).
game = []
for first, stop, n in T["cuts"]:
    last = None
    for k in range(n):
        f = first + k * (stop - first) // n
        game.append((f, f != last))
        last = f
need = END - TITLE
assert len(game) <= need, f"{len(game)} game frames, room for {need}"
held = need - len(game)
# Hold the last frame (the round won) to fill up to the end card.
game += [(game[-1][0], False)] * held

sheet = json.load(open(f"{REPO}/client/public/sprites/{NAME}.json"))
atlas = Image.open(f"{REPO}/client/public/sprites/{NAME}.png").convert("RGBA")
tags = {t["name"]: (t["from"], t["to"]) for t in sheet["meta"]["frameTags"]}
feet = sheet["frames"][tags["idle"][0]]["spriteSourceSize"]


def sprite(d, im, tag, i, scale, y):
    """One frame of a tag, its feet at y and its idle stance centred; a tag loops at half speed."""
    a, b = tags[tag]
    fr = sheet["frames"][a + i // 2 % (b - a + 1)]
    f, at = fr["frame"], fr["spriteSourceSize"]
    s = atlas.crop((f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"])).resize((f["w"] * scale, f["h"] * scale), Image.NEAREST)
    x0, y0 = feet["x"] + feet["w"] // 2, feet["y"] + feet["h"]
    im.paste(s, (W // 2 + (at["x"] - x0) * scale, y + (at["y"] - y0) * scale), s)


def fighter(d, im, i, final):
    """Relu's portrait, or Flap in full: a lariat on the title, his kebab on the end card."""
    if NAME == "relu":
        p = Image.open(f"{REPO}/client/public/portraits/relu.png").convert("RGBA")
        size, y = (288, 200) if final else (384, 380)
        p = p.resize((size, size), Image.NEAREST)
        im.paste(p, (W // 2 - size // 2, y), p)
    elif final:
        sprite(d, im, "236236K_freeze", min(i, 33), 3, 520)
    else:
        sprite(d, im, "PP", min(i, 40), 4, 800)


def text(d, xy, s, size, fill, anchor="mm", stroke=0):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


def card(i, final):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    if not final:
        if i >= 24:
            text(d, (W // 2, 300 if NAME == "relu" else 160), "A NEW CHALLENGER", 40, WHITE)
        if i >= T["name"]:
            fighter(d, im, i - T["name"], False)
            text(d, (W // 2, 880 if NAME == "relu" else 920), NAME.upper(), 120, COLOR)
        if T["name"] <= i < T["name"] + 4:
            im = Image.new("RGB", (W, H), (255, 255, 255))
        return im
    fighter(d, im, i, True)
    text(d, (W // 2, 600), NAME.upper(), 110, COLOR)
    if i >= 30:
        text(d, (W // 2, 760), "UNIVERSUS", 48, WHITE)
    if i >= 60:
        text(d, (W // 2, 840), "A BROWSER 2D FIGHTING GAME", 24, (150, 150, 160))
    # Fade out over the last second.
    left = TOTAL - END - i
    if left < FPS:
        im = Image.blend(Image.new("RGB", (W, H)), im, left / FPS)
    return im


def shot(f):
    src = Image.open(f"{HERE}/frames/{f:05d}.png").convert("RGB")
    im = src.resize((398 * 5, 224 * 5), Image.NEAREST).resize((W, H), Image.LANCZOS)
    return im


os.makedirs(f"{HERE}/out", exist_ok=True)
times = []  # (seconds, clip)
for o in range(TOTAL):
    if o < TITLE:
        im = card(o, False)
    elif o >= END:
        im = card(o - END, True)
    else:
        f, fresh = game[o - TITLE]
        im = shot(f)
        if fresh:
            times += [(o / FPS, c) for c in cues.get(f, [])]
    im.save(f"{HERE}/out/{o:05d}.png", compress_level=1)

# Game sounds, at the times their frames appear.
SR = 44100
mix = np.zeros(SR * (TOTAL // FPS + 2))
clips = {}
for t, c in times:
    if c not in clips:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f"{REPO}/client/public/sounds/{c}.mp3",
                              "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        clips[c] = np.frombuffer(raw, np.int16) / 32768
    i = int(t * SR)
    w = clips[c][: len(mix) - i]
    mix[i : i + len(w)] += w
mix = np.clip(mix[: SR * TOTAL // FPS], -1, 1)
with wave.open(f"{HERE}/sfx.wav", "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print(len(times), "sounds;", len(game) - held, "game frames;", held, "held")
