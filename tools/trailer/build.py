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
TITLE, END, TOTAL = 192, 1536, 1800  # frames: 3.2 s title, end card from 25.6 s (bar 16 at 150 BPM)
VIOLET, WHITE, BG = (180, 140, 255), (240, 240, 240), (14, 10, 20)
FONT = f"{REPO}/client/public/fonts/PressStart2P.ttf"
font = lambda size: ImageFont.truetype(FONT, size)

meta = json.load(open(f"{HERE}/kai.json"))
cues = {}
for c in meta["cues"]:
    cues.setdefault(c["frame"], []).append(c["clip"])

# (first, last, caption, {source frame: repeats}).
slow = {f: 2 for f in range(2384, 2434)}
SEGMENTS = [
    (1, 145, "JAB > HOOK > BLITZ", {}),
    (262, 380, "SPARK > SHOOT", {}),
    (410, 563, "FLICKER > EX BLITZ", {}),
    (2988, 3040, "LIGHT FLICKER", {}),
    (3060, 3145, "FLICKER STEP > PUNCH", {}),
    (3236, 3300, "HIGH FLICKER", {}),
    (676, 872, "JUMP-IN > BLITZ", {}),
    (945, 1045, "THROW", {}),
    (2274, 2640, "SUPER: DEEP NETWORK", slow),
]

# The game part of the timeline: (source frame, caption, first time this frame is shown).
game = []
for first, last, caption, rep in SEGMENTS:
    for f in range(first, last + 1):
        for k in range(rep.get(f, 1)):
            # The finale is uncaptioned until the super starts.
            game.append((f, caption if f >= 2388 or first != 2274 else "", k == 0))
need = END - TITLE
assert len(game) <= need, f"{len(game)} game frames, room for {need}"
# Hold the last frame (the round won) to fill up to the end card.
game += [(game[-1][0], game[-1][1], False)] * (need - len(game))

portrait = Image.open(f"{REPO}/client/public/portraits/kai.png").convert("RGBA")


def text(d, xy, s, size, fill, anchor="mm", stroke=0):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


def card(i, final):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    if not final:
        if i >= 24:
            text(d, (W // 2, 300), "A NEW CHALLENGER", 40, WHITE)
        if i >= 84:
            im.paste(p := portrait.resize((384, 384), Image.NEAREST), (W // 2 - 192, 380), p)
            text(d, (W // 2, 880), "KAI", 120, VIOLET)
        if 84 <= i < 88:
            im = Image.new("RGB", (W, H), (255, 255, 255))
        return im
    im.paste(p := portrait.resize((288, 288), Image.NEAREST), (W // 2 - 144, 200), p)
    text(d, (W // 2, 600), "KAI", 110, VIOLET)
    if i >= 30:
        text(d, (W // 2, 760), "UNIVERSUS", 48, WHITE)
    if i >= 60:
        text(d, (W // 2, 840), "A BROWSER 2D FIGHTING GAME", 24, (150, 150, 160))
    # Fade out over the last second.
    left = TOTAL - END - i
    if left < FPS:
        im = Image.blend(Image.new("RGB", (W, H)), im, left / FPS)
    return im


def shot(f, caption, since):
    src = Image.open(f"{HERE}/frames/{f:05d}.png").convert("RGB")
    im = src.resize((398 * 5, 224 * 5), Image.NEAREST).resize((W, H), Image.LANCZOS)
    if caption and since >= 6:
        text(ImageDraw.Draw(im), (W // 2, 1010), caption, 40, VIOLET, stroke=6)
    return im


os.makedirs(f"{HERE}/out", exist_ok=True)
times = []  # (seconds, clip)
since, prev = 0, None
for o in range(TOTAL):
    if o < TITLE:
        im = card(o, False)
    elif o >= END:
        im = card(o - END, True)
    else:
        f, caption, fresh = game[o - TITLE]
        since = since + 1 if caption == prev else 0
        prev = caption
        im = shot(f, caption, since)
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
print(len(times), "sounds;", sum(1 for g in game if g[2]), "source frames")
