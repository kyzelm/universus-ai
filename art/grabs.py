#!/usr/bin/env python3
"""Flap's grabs, installed for him and for Relu as the victim, on each move's own clock from its JSON.

python3 art/grabs.py

A grab is clips of both men on art/pair.py's canvas, split by colour (D157) and laid out from the catch on.
The floor is where the move's throwHits put it, and the leaps are drawn standing and lifted here, so
one drawing serves every height. Before the catch, and on a miss, the view plays the `_whiff` run
(D160): the reach by the first active frame, the miss after it.

Art tooling only (D137): not part of the engine, not ported.
"""

import json
import pathlib
import sys

from PIL import Image

import pair
import pixellab
import pump

ART = pathlib.Path(__file__).resolve().parent
DATA = ART.parent / "data/characters/01-grappler.json"

# PixelLab jobs by the letter their drawings go by below; a drawing is a letter and an index.
PAIRS = {
    "a": "6b1c3a99-050e-485e-8bfe-289ee043fdec",  # one-arm chokeslam
    "d": "f3324295-4e41-4134-8df6-aaf7fa434dfb",  # piledriver
    "w": "3b2ffe6a-4a4b-4285-acb6-a5f1cfed582b",  # the piledriver's spin
    "r": "bbf772ef-3fc9-4aed-b142-c04e5293e781",  # powerslam: the lift
    "c": "7ce948e3-2d9e-4501-9524-ba83ec1d6230",  # the run with him
    "v": "81994cb2-7de2-4551-af3f-f1e7c09dfcbf",  # the dive
    "p": "f0edf931-217f-495f-a111-22c5590dfe28",  # the rise from it
    "s": "34439ad7-822f-47ba-82ae-e3197fe5f0cf",  # overhead press
    "l": "e799b5f9-412e-4d6a-899e-eea464d88350",  # slammed on one side, heaved over to the other
    "b": "231d9e0a-0a22-4c18-a457-63b624af130d",  # pressed like a barbell
    "o": "4f5615c7-fa29-4227-8119-79e8ed32fd45",  # whirled overhead in the air
}
ALONE = {
    "t": ("d4569a78-1c6a-491f-b440-bf10188acbe6", 74),  # collar reach; the feet's x, right-facing
    "h": ("7a3d3311-cdd5-4ece-b7d9-a07b07f30306", 74),  # bear hug on air
    "g": ("18a78c51-a49c-4503-8095-89cb75410bb7", 98),  # run
    "m": ("5a7ccdde-0d90-4562-b7c7-560788a92d41", 98),  # stumble out of it
    "u": ("2f33e72c-c9ca-480f-84c1-c24d8c440987", 54),  # up from the super's slam, hands clapped clean
    "k": ("ce8af170-6eea-4046-92e7-52a4f9641d5a", 74),  # hug on air
    "q": ("3c190c39-1c9b-4578-a293-f898e8ed9949", 74),  # last bite, toss, mouth wiped, lunge
}
# Drawings with dust on a body: the drawing whose thrower has what it hid, and the victim's, or "".
DUSTY = {"d11": ("", ""), "d13": ("d15", ""),
         "d14": ("d16", ""), "s18": ("s19", "s19"), "s19": ("s20", "")}
# Boxes where everything warm on Relu is his hand, for the split.
HANDS = {"a6": (170, 80, 190, 106), "a8": (180, 80, 196, 100), "a9": (184, 77, 200, 97), "a10": (187, 73, 206, 94),
         "a12": (192, 72, 212, 92), "s18": (35, 178, 55, 200),
         "c4": (128, 112, 144, 128), "c5": (124, 109, 140, 126), "c6": (118, 110, 134, 127), "c7": (115, 113, 130, 130),
         "c8": (115, 114, 130, 131), "c9": (115, 110, 130, 127), "c10": (113, 106, 130, 125),
         "o1": (115, 30, 130, 44), "o4": (112, 14, 130, 32), "o13": (112, 14, 130, 32)}
# Relu's head in each drawing he is not lying in, for the split.
HEADS = {
    "a1": (118, 134, 140, 160), "a2": (106, 130, 129, 153), "a3": (117, 137, 139, 160),
    "a4": (134, 143, 158, 167), "a5": (133, 118, 157, 141), "a6": (151, 39, 173, 63), "a7": (151, 39, 173, 63),
    "a8": (151, 39, 173, 63), "a9": (151, 39, 173, 63), "a10": (150, 39, 174, 63), "a11": (150, 39, 173, 63),
    "a12": (166, 34, 188, 58), "a13": (170, 33, 193, 54), "a14": (166, 34, 189, 58), "a15": (134, 35, 158, 58),
    "a16": (88, 63, 112, 86), "a17": (55, 142, 79, 165), "a18": (16, 215, 39, 238), "w1": (103, 170, 125, 191),
    "w2": (109, 169, 132, 193), "w3": (123, 170, 145, 192), "w4": (135, 171, 157, 192),
    "w5": (151, 172, 159, 187), "w16": (106, 166, 125, 193), "c2": (99, 100, 121, 123),
    "c3": (88, 98, 112, 120), "c4": (81, 92, 105, 115), "c5": (76, 88, 99, 111), "c6": (71, 91, 94, 115),
    "c7": (67, 94, 90, 118), "c8": (67, 95, 90, 119), "c9": (67, 91, 90, 115), "c10": (66, 89, 90, 113),
    "v0": (86, 105, 111, 126), "v1": (75, 107, 97, 127), "v2": (59, 113, 81, 133), "v3": (50, 119, 72, 141),
    "v4": (42, 132, 62, 155), "v5": (36, 138, 57, 166), "v6": (34, 156, 51, 184), "v7": (30, 190, 51, 217),
    "l1": (63, 49, 85, 72), "l2": (51, 154, 72, 175), "l14": (42, 219, 64, 245), "l15": (37, 187, 58, 215),
    "l16": (32, 116, 54, 142), "l17": (60, 37, 85, 59), "l18": (113, 4, 137, 28), "l19": (170, 16, 193, 36),
    "l20": (202, 42, 223, 66), "b1": (87, 48, 109, 71), "b2": (83, 73, 105, 99), "b3": (83, 104, 104, 129),
    "b4": (82, 121, 104, 147), "b5": (84, 119, 105, 144), "b6": (83, 106, 105, 131), "b7": (83, 75, 105, 100),
    "w14": (0, 0, 0, 0), "w15": (0, 0, 0, 0), "l12": (42, 219, 64, 245), "l13": (42, 219, 64, 245),
    "d3": (115, 124, 139, 148), "d4": (91, 122, 115, 143), "d5": (84, 155, 109, 178), "d6": (104, 169, 127, 192),
    "d8": (104, 169, 127, 192), "d10": (99, 178, 126, 202), "d11": (87, 231, 110, 256), "d13": (28, 212, 52, 237),
    "d14": (17, 216, 40, 240), "d15": (12, 218, 35, 243), "r3": (106, 127, 129, 151), "r4": (123, 111, 147, 131),
    "r5": (106, 100, 129, 121), "s4": (131, 123, 153, 146), "s5": (122, 98, 144, 119), "s6": (102, 76, 126, 99),
    "s7": (96, 58, 118, 81), "s10": (86, 41, 108, 66), "s16": (61, 51, 84, 76), "s17": (35, 90, 59, 115),
    "o1": (92, 32, 114, 58), "o2": (0, 0, 0, 0), "o3": (138, 33, 154, 56), "o4": (151, 28, 173, 55),
    "o5": (155, 25, 178, 52), "o6": (140, 29, 165, 52), "o7": (0, 0, 0, 0), "o8": (176, 25, 195, 53),
    "o9": (80, 25, 100, 54), "o10": (88, 25, 108, 52), "o11": (0, 0, 0, 0), "o12": (137, 28, 155, 55),
    "o13": (152, 28, 174, 55), "o14": (158, 28, 180, 56), "o15": (150, 30, 170, 58),
    "s18": (12, 209, 38, 241), "s19": (12, 218, 34, 244),
}

LEAP, SIDE = 130, 60  # room over the pair's canvas for a leap, and beside it for a mirrored drawing
TURN = 154  # the feet's middle in the super, which a mirrored drawing ("~") turns about


def seq(text):
    """"a2*3 a4" as (drawing, height) per game frame."""
    return [(n.partition("*")[0], 0) for n in text.split() for _ in range(int(n.partition("*")[2] or 1))]


def spread(seq, n):
    """seq stretched evenly over n game frames."""
    return [seq[i * len(seq) // n] for i in range(n)]


def leap(text, frames, height):
    """The drawings spread over a jump of that many frames and px; the height steps every second frame."""
    at = [2 * (i // 2) + 1 for i in range(frames)]
    return [(n, round(height * 4 * t * (frames - t) / frames ** 2)) for (n, _), t in zip(spread(seq(text), frames), at)]


SPIN = " w1 w2 w3 w4 w5 w14 w15 w16"
HOIST = seq("d3*2 d4*2 d5*2 d6*3 d8*3")
SCOOP = seq("r3*4 r4*4 c7*2 c8*2 c9*2 c10*2")
STRIDE = seq("c6*2 c7*2 c8*2 c9*2 c10*2")
DIVE = "v0 v1 v2 v3 v4 v5 v6 v7"
SIDES = "l1*2 l2*2 ", "l12*4 l14 l15*2 l16*2 l17*2 l18*2 l19*2 l20*2 ", "~l1*2 ~l2*2 ", \
    "~l12*4 ~l14 ~l15*2 ~l16*2 ~l17*2 ~l18*2 ~l19*2 s10*2 "

# The catch up to each time the victim meets the floor, one clip a throwHit; then what follows the last.
THROW = [seq("a2*2 a3*2 a4*4 a5*2 a6*2 a7*2 a8*2 a9*2 a10*2 a11*2 a12*2 a13*2 a14*2 a15*2 a16*2 a17*2")]


def piledriver(frames, height):
    return [HOIST + leap(SPIN * 2 + " d10", frames, height)]


def powerslam(frames, height):
    return [SCOOP + STRIDE * 2 + leap(DIVE, frames, height)]


EX_P = [HOIST + leap(SPIN + " d10", 24, 50), seq("d11*4") + leap("d10" + SPIN * 3 + " d10", 44, 90)]
EX_K = [SCOOP + STRIDE + leap(DIVE, 16, 50), seq("v14*4") + leap("v7 v6 v5 v4 v3 v3 v4 v5 v6 v7", 32, 100)]
SUPER = [seq("s4*2 s5*2 s6*2 s7*2 s10*2 " + SIDES[0]), seq(SIDES[1] + SIDES[2]), seq(SIDES[3] + SIDES[0]),
         seq("l12*5 l2*2 l1*2 s10*2" + " b1*2 b2*2 b3*2 b4*2 b5*2 b6*2 b7*2" * 2 + " b1 b2 b3*2 b5*4")
         + leap("o1 o2 o3 o4 o5 o6 o7 o8 o9 o10 o11 o12 o13 o14 o15 s10 s16 s17", 36, 28)]

FLAT_P, RISE_P = "d11*8 d13*3 d14*3 d15*4", "d16 d17 d18 d19 d20"
FLAT_K, RISE_K = "v14*10", "p14 p15 p16 p17 p18 p19 p20"
HUG = "h1 h2", "h2 h3", "h4 h5 h6 h7 h8 h9 h10 h11 h12 h13 h14 h15 h16"
RUN = "g1 g2 g3 g4 g5", "g6 g7 g8 g9 g10", "m1 m2 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15 m16"

# move: clips, on the floor, rise, and the whiff's startup, reach and miss.
GRABS = {
    "LPLK": (THROW, "a20*6", "a21 a22 a23 a24", "t1 t2", "t3 t4", "t5 t6 t7 t8 t9 t10 t11 t12"),
    "63214LP": (piledriver(32, 60), FLAT_P, RISE_P, *HUG),
    "63214MP": (piledriver(36, 70), FLAT_P, RISE_P, *HUG),
    "63214HP": (piledriver(40, 80), FLAT_P, RISE_P, *HUG),
    "63214PP": (EX_P, FLAT_P, RISE_P, *HUG),
    "63214LK": (powerslam(18, 40), FLAT_K, RISE_K, *RUN),
    "63214MK": (powerslam(20, 50), FLAT_K, RISE_K, *RUN),
    "63214HK": (powerslam(22, 60), FLAT_K, RISE_K, *RUN),
    "63214KK": (EX_K, FLAT_K, RISE_K, *RUN),
    "236236K": (SUPER, "s18*4 s19*5", "u5 u6 u8 u9 u10 u11 u14 u15 u16", "q0 q0 q16 q16", "k5",
                "k6 k7 k8 k9 k10 k11 k12 k13 k14 k15 k16"),
}
# The super freeze, a frame of it each: the bite, the toss, the mouth wiped, the lunge.
FREEZE = seq("q0*5 q1*2 q2*2 q3*2 q4*3 q5*3 q6*2 q7*2 q8*2 q9*2 q10*2 q11*2 q12*3 q13*2 q14*2 q15*2 q16*2")


def undust(frame, least, dark=140, tint=26):
    """The pixels of frame's dust: light neutral blobs near the floor, of at least that many pixels."""
    src = frame.load()
    light = {(x, y) for y in range(205, frame.height) for x in range(frame.width)
             if src[x, y][3] and min(src[x, y][:3]) > dark and max(src[x, y][:3]) - min(src[x, y][:3]) < tint}
    return {p for blob in pair.blobs(light) if len(blob) >= least for p in blob}


def loose(*layers):
    """Clears what touches neither body: what is left of a puff."""
    both = {(x, y) for l in layers for y in range(l.height) for x in range(l.width) if l.getpixel((x, y))[3]}
    for blob in pair.blobs(both):
        if len(blob) < 300:
            for l in layers:
                for p in blob:
                    l.putpixel(p, (0, 0, 0, 0))


def pairs():
    """Every pair drawing as (thrower, victim), west-facing, free of dust."""
    colours = [sorted({c[:3] for c in pair.still(n, "idle")[0].get_flattened_data() if c[3]}) for n in ("flap", "relu")]
    out, hidden = {}, {}
    for letter, job in PAIRS.items():
        for i, f in enumerate(pixellab.frames_of(job)):
            name = f"{letter}{i}"
            if name in DUSTY:
                hidden[name] = undust(f, 5 if DUSTY[name][0] else 14)
                for p in hidden[name]:
                    f.putpixel(p, (0, 0, 0, 0))
            # The chokeslam's dust is shaded pink, and lies on a victim who is replaced below.
            for p in undust(f, 1, 100, 75) if letter == "a" and i > 18 else ():
                if p[0] < (150 if i == 20 else 130):
                    f.putpixel(p, (0, 0, 0, 0))
            # The spins bare his arms to the wrist, and the soles of his boots.
            hands = (0, 188, pair.SIZE, 212) if letter == "w" else HANDS.get(name, (0, 0, 0, 0))
            out[name] = pair.split(f, *colours, HEADS.get(name, (0, 0, 0, 0)), hands, letter in "wo")
    for name, donors in reversed(DUSTY.items()):
        for layer, donor, k in zip(out[name], donors, (0, 1)):
            for p in hidden[name] if donor else ():
                c, (x0, y0, x1, y1) = out[donor][k].getpixel(p), HEADS.get(name, (0, 0, 0, 0))
                if c[3] and not (x0 <= p[0] < x1 and y0 <= p[1] < y1):
                    layer.putpixel(p, c)
        loose(*out[name])
    # A speck of the thrower that only Relu joins to him goes with Relu: no other victim would hold it (D218).
    for name in HEADS.keys() & out.keys():
        thrower, victim = out[name]
        for blob in pair.blobs({(x, y) for y in range(pair.SIZE) for x in range(pair.SIZE) if thrower.getpixel((x, y))[3]}):
            if len(blob) < 40:
                for p in blob:
                    victim.putpixel(p, thrower.getpixel(p))
                    thrower.putpixel(p, (0, 0, 0, 0))
    # Flat on the floor he is the drawing `knockdown_floor` opens on, so the two states meet unseen.
    lying, (x, y) = pair.still("relu", "knockdown_floor")
    floor = Image.new("RGBA", (pair.SIZE, pair.SIZE))
    floor.paste(lying, (pair.FEET[0] - pair.GAP - x, pair.FEET[1] - y))
    for name in out:
        if name not in HEADS:
            out[name] = out[name][0], floor
    # The super's rise was drawn alone, on a canvas cut from the pair's.
    for i, f in enumerate(pixellab.frames_of(ALONE["u"][0])):
        thrower = Image.new("RGBA", (pair.SIZE, pair.SIZE))
        thrower.paste(pixellab.cleaned(f), (90, 100))
        out[f"u{i}"] = thrower, out["s19"][1] if i < 5 else floor
    return out


def placed(img, name, height):
    """A pair drawing lifted off the floor on the wide canvas, turned about the feet if its name starts with ~."""
    out = Image.new("RGBA", (pair.SIZE + 2 * SIDE, pair.SIZE + LEAP))
    x = SIDE
    if name[0] == "~":
        img, x = img.transpose(Image.FLIP_LEFT_RIGHT), SIDE + 2 * TURN - pair.SIZE + 1
    out.paste(img, (x, LEAP - height))
    return out


def install(images, clock, *where):
    """One export of the drawings a clock names."""
    names = sorted(set(clock))
    pair.export([images(n) for n in names], [names.index(n) for n in clock], *where)


def landed(move, mv):
    """A landed grab from the catch on: the drawing and its height per game frame, and how many of them hold the victim."""
    clips, flat, rise, *_ = GRABS[move]
    held = mv["hitstun"] + mv["throwTime"]
    clock, hits = [], []
    for clip in clips:
        clock += clip
        hits.append(len(clock))
    if hits != mv["throwHits"] or round(mv["throwDistance"] * 2.4) != pair.GAP:
        raise SystemExit(f"{move}: throwHits {mv['throwHits']} but the clip lands on {hits}, or throwDistance is off")
    clock += seq(flat)
    clock += spread(seq(rise), mv["active"] + mv["recovery"] + mv["throwTime"] - len(clock))
    if clock[held - 1][0] in HEADS:
        raise SystemExit(f"{move}: the victim is let go in {clock[held - 1]}, which is not lying down")
    return clock, held


def main():
    drawn, moves = pairs(), {m["id"]: m for m in json.loads(DATA.read_text())["moves"]}
    flip = lambda f: f.transpose(Image.FLIP_LEFT_RIGHT)
    # Cleaning takes the kebab in flight for a speck.
    alone = {f"{k}{i}": flip(f if k == "q" and 7 < i < 12 else pixellab.cleaned(f))
             for k, (job, _) in ALONE.items() for i, f in enumerate(pixellab.frames_of(job))}
    # The kebab's drawings came back a shade dark, the lunge's last one aside (D218).
    for i in range(16):
        alone[f"q{i}"].putdata([pump.evened(c) for c in alone[f"q{i}"].get_flattened_data()])
    rules = json.loads((DATA.parents[1] / "balance.json").read_text())
    hop = rules["knockdownFrames"] - rules["throwAdvantage"] - json.loads(DATA.read_text())["backdashFrames"] - 2
    for move, (_, _, _, startup, reach, miss) in GRABS.items():
        mv = moves[move]
        before, (clock, held) = mv["startup"], landed(move, mv)
        ex = mv["input"]["button"] in ("PP", "KK")

        def half(k):
            return lambda at: placed(drawn[at[0].strip("~")][k], *at)

        def red(images, clock, end):
            """An EX flushes red over its startup and pales again by its last frame (D210, D218)."""
            levels = [ex * min(6, 1 + 6 * i // min(before, 8), (end - i) // 3) / 6 for i in range(len(clock))]
            return lambda at: flushed(images(at[0]), max(at[1], 0)), list(zip(clock, levels))
        feet = SIDE + pair.FEET[0], LEAP + pair.FEET[1]
        install(*red(lambda at: flip(half(0)(at)), clock[:1] * before + clock, before + held + hop), "flap", move,
                (pair.SIZE + 2 * SIDE - feet[0], feet[1]))
        install(half(1), clock[:held], "relu", f"thrown_flap_{move}", (feet[0] - pair.GAP, feet[1]))
        clock = (spread(startup.split(), before) + spread(reach.split(), mv["active"])
                 + spread(miss.split(), mv["recovery"]))
        origin = ALONE[clock[-1][0]][1], 145
        install(*red(alone.get, clock, len(clock)), "flap", f"{move}_whiff", origin)
    install(lambda at: alone[at[0]], FREEZE, "flap", "236236K_freeze", (ALONE["q"][1], 145))


def flushed(img, level):
    if not level:
        return img
    out = img.copy()
    out.putdata([pump.flushed(c, level) for c in img.get_flattened_data()])
    return out


if __name__ == "__main__":
    main()
