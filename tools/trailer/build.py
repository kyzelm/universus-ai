"""Cuts the captured frames into the 30 s trailer. usage: build.py <work dir>

The frame numbers below are the segments gen/script.go prints."""
import json
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = sys.argv[1]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
W, H, FPS = 1920, 1080, 60
TITLE, END, TOTAL = 180, 1530, 1800  # frames: 3 s title, end card from 25.5 s (bars 2 and 17 at 160 BPM)
VIOLET, WHITE, BG = (180, 140, 255), (240, 240, 240), (14, 10, 20)
FONT = f"{REPO}/client/public/fonts/PressStart2P.ttf"
font = lambda size: ImageFont.truetype(FONT, size)

meta = json.load(open(f"{HERE}/relu.json"))
cues = {}
for c in meta["cues"]:
    cues.setdefault(c["frame"], []).append(c["clip"])

# (first, last, {source frame: repeats}); the super's flash plays at half speed.
slow = {f: 2 for f in range(2529, 2579)}
SEGMENTS = [
    (1, 145, {}),  # jab > hook > Blitz
    (270, 380, {}),  # Spark > Shoot
    (416, 563, {}),  # charged Flicker > EX Blitz
    (3270, 3322, {}),  # light Flicker
    (3340, 3428, {}),  # Flicker step > punch
    (3520, 3591, {}),  # High Flicker
    (676, 840, {}),  # jump-in kick > standing HP
    (3110, 3211, {}),  # throw
    (2456, 2870, slow),  # charged Flicker > super > Spark > 2HP > Blitz, K.O.
]

# The game part of the timeline: (source frame, first time this frame is shown).
game = []
for first, last, rep in SEGMENTS:
    for f in range(first, last + 1):
        for k in range(rep.get(f, 1)):
            game.append((f, k == 0))
need = END - TITLE
assert len(game) <= need, f"{len(game)} game frames, room for {need}"
# Hold the last frame (the round won) to fill up to the end card.
game += [(game[-1][0], False)] * (need - len(game))

portrait = Image.open(f"{REPO}/client/public/portraits/relu.png").convert("RGBA")


def text(d, xy, s, size, fill, anchor="mm", stroke=0):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


def card(i, final):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    if not final:
        if i >= 24:
            text(d, (W // 2, 300), "A NEW CHALLENGER", 40, WHITE)
        if i >= 90:
            im.paste(p := portrait.resize((384, 384), Image.NEAREST), (W // 2 - 192, 380), p)
            text(d, (W // 2, 880), "RELU", 120, VIOLET)
        if 90 <= i < 94:
            im = Image.new("RGB", (W, H), (255, 255, 255))
        return im
    im.paste(p := portrait.resize((288, 288), Image.NEAREST), (W // 2 - 144, 200), p)
    text(d, (W // 2, 600), "RELU", 110, VIOLET)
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
print(len(times), "sounds;", sum(1 for g in game if g[1]), "source frames;", need - sum(rep.get(f, 1) for a, b, rep in SEGMENTS for f in range(a, b + 1)), "held")
