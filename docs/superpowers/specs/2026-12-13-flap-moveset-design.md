# Flap's moveset: design

Status: approved by the user, 2026-12-13.
"User" marks what the user decided. "Call" marks what Claude filled in, open to correction.

## Intent

Torv, the grappler, is renamed **Flap** (user) and gets his real design. Like Relu, he is drawn after
one of the user's friends, and he is the opposite of Relu: Relu owns mid range, Flap wins up close
and has to get there. The user chose Zangief and Hugo from Street Fighter as models: **Zangief at the
core, Hugo for extras** (user).

> walk in behind armour or run in with a grab -> make them guess grab or block -> slam

- **Strong:** point blank, where every guess the opponent makes can lose half a bar to a slam.
- **Weak:** far away. His only tools for closing the gap are the running grab, the held 5HP and the
  jump.

### Goals
- A grappler that reads as one from his silhouette at 125 px: a big, stocky lifter.
- Fits the 32-move cap and the existing engine; the only sim or loader work is the four small rules
  under *Sim and data changes*, none naming a character.
- Each clip is drawn once, against tuned timings.

### Non-goals
- Copying Zangief or Hugo. Their 360 inputs, air grabs, anti-air grabs, Siberian Express, Tundra
  Storm, Borscht Dynamite, Shootdown Backbreaker and Giant Palm Bomber are left out.
- A 360 motion (user): the command grab keeps the half-circle, the substitution D103 already
  documents.
- Grabs on an airborne opponent (user). The lariat is his anti-air.
- Energy effects (user): pure muscle.
- A win pose: the view has no win-pose tag, and none is added.
- Final balance. Numbers below are starting points for playtesting; the jobs are the design.

### What would make it a failure
- He is just a slow shoto: the grab threat is never felt.
- Grab range so long that blocking up close is pointless.
- The sim or art work eats the hand-port or the measurements. Cut art, never measurements.

## Look (user)

From the friend's photos (`~/Pictures/942856604_…jpg`, `image.png`, `swappy-20261213-145653.png`):

- Stocky lifter build, big arms, round face, buzz cut, dark rectangular glasses.
- Black tank top, silver chain, big black wristwatch.
- Grey joggers and white sneakers (user; not in the photos, chosen so the legs separate from the
  black top and differ from Relu's black jeans).
- Pure muscle: no glow, no energy, no trails.
- The super's freeze pose is Flap biting a kebab (photo 3). He tosses it on the first frame after the
  freeze and lunges for the grab. The freeze shows StateFrame 1's drawing, as with Relu's super, so
  that drawing is the bite.
- Size: Torv's boxes stay (28×52 hurtbox), so he is 125 px tall against Relu's 115 (D140).
- Call: the same PixelLab pipeline as Relu (`art/pixellab.py`, pixminimax, west view flipped), canvas
  padded for his reach. The base sprite is approved by the user, ideally by the friend, before any
  clip is drawn.

## Moves: about 29 of 32 slots

Numbers: startup, reach in units, damage. All numbers are calls for the first playtest.

### Movement (user: keep Torv's)

11 000 health, walk 1.1 forward / 0.9 back, Torv's dash, jump and pushboxes. Unchanged.

### Normals (15, user approved the table)

| Button | What it is | Job | Numbers (call) |
|---|---|---|---|
| 5LP | short jab | fastest button, sets up the grab | 4, 30, 350 |
| 5MP | chop | combo filler, cancels into the lariat | 7, 36, 700 |
| 5HP | haymaker; held = armoured (below) | punish, or walking through a poke | 12, 44, 1100 |
| 5LK | knee | quick check up close | 5, 28, 320 |
| 5MK | front kick, Hugo-long | far poke | 10, 50, 750 |
| 5HK | big boot | longest, slowest button | 15, 56, 1000 |
| 2LP | crouching jab | fast check | 4, 30, 300 |
| 2MP | crouching elbow | close filler | 7, 32, 680 |
| 2HP | rising headbutt | backup anti-air | 9, 30 tall, 1000 |
| 2LK | shin kick | fast low | 6, 34, 280 |
| 2MK | low stomp | low poke | 9, 42, 700 |
| 2HK | sweep | low knockdown | 12, 50, 950 |
| jLP (LP or MP) | air chop | air to air | 6, 24, 350 |
| jHP | belly-flop body splash | main jump-in; hits on both sides (cross-up, user) | 9, 24 front, 16 behind, 900 |
| jHK (any kick) | knee drop | steep jump-in | 10, 24, 950 |

- Call, after Relu: standing buttons are punches and two kicks; the crouching kicks are his lows.
  Lights and mediums cancel into specials and the super; heavies cancel into the super only.
- No target combo (user): Torv's `5HP>5HP` is removed.

### Held 5HP (1, user)

A tap is the plain 5HP. Still held at frame 8, it becomes `5HP>HP`, a follow-up with `hold`
(Relu's charged-Flicker mechanism, D162) and `needsHit: false`. It absorbs one hit (`armor: 1`)
during its wind-up and then throws the punch: about 26 frames in all, 1300 damage, pushback on
block, about −6.

User: the wind-up is a fixed length, decided at one frame like Relu's charge, so it is data only;
no release-at-will. Armour starts with the follow-up at frame 8: armour belongs to a move and resets
when one starts (`enterMove`), so plain 5HP's first 8 frames have none. A jab in that window beats
it, which is the counter (user). A tap of 5HP has no armour.

### Command grab: Leg Day Driver (4, user)

Half-circle + P (`41236P`), can't be broken (D103), punishable on whiff (`_whiff` clip, D160).

| Move | Job | Numbers (call) |
|---|---|---|
| L | reaches furthest, least damage | 5, 40, 1400 |
| M | in between | 6, 34, 1700 |
| H | point blank, most damage | 7, 28, 2000 |
| EX `41236PP`, 1 bar | fastest, far and hard | 4, 40, 2200 |

User: the light reaches far, the heavy hits hard.

### Running grab: Pre-Workout Rush (4, user)

Half-circle + K (`41236K`), modelled on Hugo's Meat Squasher. He runs forward and grabs anyone
grounded and throwable in front of him. On a miss he stumbles: a slow recovery drawn as the
`_whiff` clip.

| Move | Job | Numbers (call) |
|---|---|---|
| L | short run | 12 to the grab, travels about 40, 1200 |
| M | medium run | about 60, 1400 |
| H | long run, absorbs 1 hit (user) | about 80, 1600 |
| EX `41236KK`, 1 bar | fast long run, absorbs 1 hit (user) | about 80, 1800 |

- A throw with `launch`, its throw box active for most of the run. A grounded move keeps the
  launch speed it got in `enterMove` through its recovery with no decay, and `applyThrow` never
  touches the thrower's speed, so two sim changes stop him (user; *Sim and data changes* 2 and 3).
  On a connect the victim snaps to `throwDistance` (D156).
- It grabs a blocking opponent, as Hugo's does and as every throw here does (user). What beats it:
  jumping, a backdash, or hitting him during the run (L and M have no armour). An opponent already
  in blockstun or hitstun cannot be grabbed, so it is not a blockstring ender.

### Lariat: Arm Day (2, user)

| Move | Input | Job | Numbers (call) |
|---|---|---|---|
| Lariat | 2 punches, no motion (`PP`) | spinning double lariat: wide arms that beat jump-ins | 6, 40 each side, 2 hits × 450, about −10 on block |
| EX: Pump Cover Off | 3 punches (`PPP`), 1 bar | his only reversal: invincible until the arms are out | 5, invulnerable 0–7, 3 hits × 400, knockdown |

- Two punches with no motion is a tier-0 move, the same tier as the single-punch normals, and
  selection breaks a tie by list order (`moveFor`, `sim/fighter.go`). So the lariat is listed
  before the punches in the JSON. Through the existing two-button leniency (`pairLate`,
  `PairFrames`), MP then HP inside the window becomes the lariat, not 5HP: the genre's rule, the
  same one the throw has.
- Lights and mediums cancel into it (user). A move with no motion is a chain move today
  (`Move.Category`), so a rule change makes it a special (*Sim and data changes* 4).
- The arms hit on both sides; the hitbox covers his head height, which is what makes it anti-air.
- Zangief's lariat also passes under fireballs. That needs projectile-only invulnerability, which the
  sim lacks; left out. The EX's full invulnerability covers it with a bar.

### Super: Where Is My Protein?! (1, user)

`236236K`, three bars, a command grab (`throw`), so it can't be broken. The longest reach of his grabs (46, D220),
invincible through its startup, 6 000 damage (D217): the biggest single hit in the game (user). Freeze
pose: biting the kebab. One big slam. It cannot grab an airborne or stunned opponent, so it is not a
combo ender: it is a read, or a punish.

### Throw (1)

`LPLK`, unchanged.

### Display names (user, set B)

Leg Day Driver (EX: PR Attempt) · Pre-Workout Rush (EX: Double Scoop) · Arm Day (EX: Pump Cover
Off) · Rest-Pause (held 5HP) · Where Is My Protein?! (super). Display only (`client/src/Menu.tsx`,
D190); they never touch `Version()`.

## Grab victims (user: one paired clip per slam type)

Every grab needs the victim drawn in it (D143: `thrown_flap_<id>`). Drawn with `art/pair.py`
(D157), one pair per slam type, reused across strengths:

1. `LPLK`: the plain throw.
2. Command grab, L/M/H/EX: one slam.
3. Running grab, L/M/H/EX: one slam.
4. Super: one slam.

Call: the four strengths of each grab share the victim clip under their own tags, so D143's
one-tag-per-grab holds while the drawings are shared. That amends D143 for victims only; it is
written as a new decision. Pairs are drawn with Relu as the victim (he is the only other fighter). Flap
as the victim of his own grabs (the mirror match) and of Relu's `LPLK` is the same work again, about
4 more pairs. Call: Relu's `thrown_relu_LPLK` on Flap's sheet is drawn with the batch, and Flap's
mirror victims stay placeholders, the first thing cut if time runs short.

## Sim and data changes

1. **"PPP" in the loader** (`parseButtons`, `data/data.go`): any three punches, `Need` 3. The
   test in `data_test.go` that an EX is "any two of a kind" accepts three. A test: PPP with a bar is
   the EX lariat, PPP with no bar falls through to the plain lariat, and PP is the lariat.
2. **A throw that connects stops its thrower** (user): `applyThrow` zeroes the attacker's `VX`. For
   every throw; today's throws have no launch, so nothing else changes. Test: a running throw ends
   with the thrower in front of his victim, not past him.
3. **`stop` data field** (user): the move frame from which a grounded move's speed is zero, so the
   running grab's whiff stumble ends where the art says. Absent means never, so every existing move
   is unchanged. One field, one check in step 2 (`advanceState`), a loader read, a test.
4. **Two-button moves count as specials** (user): in `Move.Category`, a move with no motion that
   needs two or more buttons and is not a throw is `CancelSpecial`. Follow-ups are checked first, so
   Relu's `KK` steps stay targets, and `LPLK` stays a chain move. Test: 5MP cancels into the lariat.
5. **Rename** Torv → Flap: the `name` field, the sprite names (`client/public/sprites/flap.*`,
   `art/flap/`), the victim tags (`thrown_flap_*`), `tools/sprites.py`, `Menu.tsx`/`Menu.test.tsx`,
   `docs/gen/gen.py` and its PDF. The file stays `01-grappler.json`. Torv's `63214*` ids named
   the wrong half-circle; the engine's `hcf` is 41236, so the ids become `41236*`.
6. **Flap's data** replaces Torv's 26 moves. `Version()` moves: re-stamp `m0-10k` and `botmatch`,
   then run the determinism gate on the whole corpus.
7. **AI** (call): today it presses fixed inputs (`sim/ai.go`), never used Torv's specials, and its
   reversal is a hard-coded `214PP`. It gets one new plan: up close, the half-circle + P grab. The
   lariat against jumps and the EX lariat as a reversal are added only if they fit a plan each;
   the plan decides.

No rule may name a character. Armour needs no loader change: the D103 rule that armour must be
paid for no longer exists in the loader.

Vault: Decision Log from D194 (rename, moveset, PPP, shared victim clips), Roster Plan's grappler
section, Open Questions Q5/Q7.

## Approaches

| | Trade-off |
|---|---|
| **A. Look first, then play, then draw (chosen, user)** | The base sprite is approved first, so the face and hurtbox heights are settled early; then sim + data on placeholders, playtest, clips in batches. The finished Flap shows up last. |
| B. Play first, look last | Data slightly sooner, but the boxes get re-measured once the base exists. |
| C. One move at a time, data and art together | Steady progress; every balance change can throw away art (cost Relu many redraws). |

Order:
1. **Base sprite** in PixelLab, 2–5 generations, user and friend approve.
2. **Sim and data**: the four rules with their tests, the rename, Flap's data, AI, re-stamped
   logs, docs. The code part lands early so it can go into the hand-port.
3. **User playtests** and tunes.
4. **Clips, in batches the user reviews**: base moves and reactions (idle, walks, crouch, jump, dash,
   hitstun, blockstun, knockdown), normals, specials and super, then the four grab pairs.

If January closes in, cut in this order: EX clips reuse their plain version's drawings, then Flap's
mirror victims, then Relu's victim clips stay placeholders. Measurements never move.

## Done when

- PPP, the throw stop, `stop` and the two-button category each have a test that fails on the old
  code; the determinism and rollback gates pass.
- In a real browser: a half-circle + P grabs at the stated ranges; a half-circle + K runs and grabs,
  and stumbles on a miss; PP spins and beats a jump-in; PPP with a bar is invincible; a held 5HP
  absorbs a jab and punches; the super grabs with the kebab freeze.
- The user has played it and accepted the feel before step 4.

## Left to the builder

Exact frame data and boxes within the jobs above, move ids, prompts for the clips, which pair base
images to use.

