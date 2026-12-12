# Kai's moveset: design

Status: approved by the user, 2026-12-10.
"User" marks what the user decided. "Call" marks what Claude filled in, open to correction.

## Intent

Kai's 28 moves are placeholders, and every one is about to get its own animation (D143). The
moveset is redesigned first, so that no animation is drawn for a move that does not earn it.

Kai is drawn after the user's friend: a clever student in a long coat, "not a magical being". The
user chose Ed from Street Fighter 6 as the model. The loop taken from Ed:

> long poke -> hold it to pull them in -> step in to attack, or step back and punish

- **Strong:** mid range, and making the opponent hesitate at the sight of a charge.
- **Weak:** up close without meter. Torv wants exactly that range.

### Goals
- Every button and special has one clear job, readable from its silhouette at 115 px.
- Fits the 32-move cap (`MaxMoves`) and the existing engine wherever it can.
- Sim changes stay small: each line is retyped by hand, and the code is due in the first days of
  January 2027.

### Non-goals
- Copying Ed. He has about 59 entries; Cobra Punch, Psycho Knuckle, the neutral Kill
  Rush and most of his target combos are left out.
- Torv. He gets his own session; his data does not change here, though rule 8 below reaches his super.
- Release-at-will charging, hold-a-direction charge motions (D71), air specials, stances.
- Final balance. Numbers below are starting points for playtesting; the jobs are the design.

### What would make it a failure
- He reads as magical: glow, auras, colour.
- The charge is never worth fearing, so he is a worse shoto.
- Sim work slips past the first days and eats the hand-port.

## Moves: 32 of 32 slots

Numbers: startup, reach in units, advantage on hit / on block. KD = knockdown or launch. The loader
refuses nothing here, but `data_test.go` caps block advantage at +3.

### Normals (15, user approved)

| Button | What it is | Job | Numbers |
|---|---|---|---|
| 5LP | jab | fastest button, stops pressure | 4, 34, +4/-1 |
| 5LK | quick hook, a nerve-fibre arc in front of it | light poke | 6, 40, +3/-3 |
| 5MP | hook | combo starter | 7, 36, +6/-1 |
| 5MK | standing body hook at belly height, the arc level with their stomach (D188) | far mid, cancels into Flicker | 9, 48, +1/-5 |
| 5HP | heavy body blow | big punish | 10, 44, +4/-4 |
| 5HK | lunging power hook, the arc at head height | slow high, cancels into specials (D189) | 20, 42, +2/-6 |
| 2LP | crouching body jab | fast check | 4, 34, +3/-2 |
| 2MP | short uppercut | close combo filler | 7, 38, +3/-4 |
| 2HP | rising uppercut | close anti-air | 8, 36, -3/-8 |
| 2LK | hooked calf kick | fast low | 5, 36, +2/-3 |
| 2MK | shin kick | low poke, cancels into Flicker | 8, 44, 0/-5 |
| 2HK | sweep | low knockdown | 10, 52, KD/-12 |
| jLP (LP or MP) | air jab | air to air | 5, 22 |
| jHP (HP) | downward hook with the arc | main jump-in | 8, 40 |
| jHK (any kick) | knee | hits behind him when jumping over | 9, 22 front, 17 behind |

- User: boxer on top, kicks down low. Standing buttons are all punches; the three crouching kicks are
  real kicks and are his lows, so a kick means "block low". One jumping attack is a knee.
- The overhead goes from 11 frames to 20, because 11 cannot be reacted to.
- Light and medium normals, and 2MK, keep their special and super cancels; heavies keep super only.

### Target combos (2, user)

| id | Job |
|---|---|
| `5LP>5MP` | stay close: jab into hook, cancels into specials and super |
| `5MP>5HP` | get off me: a large standing shove back to Flicker range, no knockdown, punishable on block |

Both need the previous hit to have connected, blocked included, as today.

### Flicker (5, user)

| Move | Input | Job | Numbers (call) |
|---|---|---|---|
| L | 236LK | short, quicker poke | 12 (D186), 52, +1/-5, 600 damage |
| M | 236MK | longest poke | 18, 70, +1/-6, 800 |
| H | 236HK | hits airborne opponents only | 14, 56, KD, 700 |
| Charged | hold LK or MK | slow, pulls them in | about 32 in total, 75, KD/+3, 900 |
| EX | 236KK, 1 bar | the pull without the long charge | 20, 75, KD/+3, 1000 |

- The charge is decided at one fixed frame, about 10: button still held goes to the charged move,
  released carries on as the poke. L and M share one charged move.
- The charged and EX versions pull on hit and on block. Call: on hit they also launch a
  little, as Ed's do. The launch leads into a hook or an EX Blitz; the charged one also cancels into the super.
- "Airborne only" is data: the hitbox starts above every standing hurtbox (Torv's is 52 units tall).

### Steps out of the charge (3, user)

| Move | Input | Job |
|---|---|---|
| Step in | KK while charging | close the gap, then punch, throw or block |
| Step back | 4KK while charging | make their answer miss, then punish it |
| Step-in punch | P during the step in | launches on hit, about -12 on block |

- Only from the charged move, before its hitbox appears. Neutral already has the dash and backdash.
- In practice: holding LK and tapping another kick is two kicks down, which is what `KK` reads.
- Both steps about 18 frames and 40 to 45 units (call).

### Spark and Shoot (3, user)

| Move | Input | Job | Numbers (call) |
|---|---|---|---|
| Spark | 236P, any punch | point-blank burst of neurons (10 units wide), cancels enemy fireballs | 12, about -5 on block, 500 |
| Shoot | 6P after Spark, hit or not | sends the network across the screen | 13, speed 3.5, about -8, 600 |
| EX | 236PP, 1 bar | burst and shot in one press | 12, speed 4.5, 2 hits of 450 |

- Full screen is slow without meter on purpose: the Flicker owns mid range.
- Spark is a projectile that does not move and lives about 10 frames. A projectile's hit does not set
  `HasHit`, so **Spark does not cancel into the super**.
- The EX is one projectile that appears point-blank, travels, and hits twice through `rehit` below. It
  has two durability, so it clears a plain fireball and goes on.
- **Into the super:** normals, the step-in punch and the charged Flicker. No EX does: an EX costs one
  bar and the super all three, so the gauge can never hold both.

### Blitz (2, user, replaced the uppercut the same day)

| Move | Input | Job |
|---|---|---|
| Blitz | 214P, any punch | combo ender: three punches moving forward, 12 frames, 3 x 300, +1/-8, short reach, the last punch shoves; no limit of air hits, so it ends air combos |
| EX | 214PP, 1 bar | his only escape: 8 frames, 3 x 400, invincible until its first punch is out, the last punch launches, -15 on block |

The uppercut was the most generic move he had, flew off the screen, and lost its input to the dash. Blitz
is grounded and starts backwards. The EX kept the invincibility (user's pick over Ed's, which has none):
without it he has no way out against Torv. A charged Flicker leads into a hook, or the EX for a bar; the
plain Blitz is too slow for it. Anti-air is 2HP and the High Flicker.

### Super: the deep network (1, user)

236236P, three bars. A neural network floats slowly across the screen at waist height and bounces the
opponent every time they touch it. Two to four hits come by themselves; Kai earns up to five by keeping
them on it.

- Ball: 20 by 20 units at waist height, speed 0.8, at least 24 frames between hits, 600 damage a hit
  before scaling. 1 680 to 2 100 alone; Torv's super is 2 100.
- Launch: 4.6 up, 0.4 forward. Kai recovers in time to walk in. The best combo a person can time, charged
  medium Flicker, super, Spark, crouching HP, Blitz, is 11 hits and 3 660 (`testdata/kai-combo.inputs`); the hardest found, from a jump-in, is
  13 hits and 4 085 (`testdata/kai-combo-hard.inputs`).
- Invincible until the ball appears. The ball stays if Kai is hit. An enemy fireball costs it one hit.
- On block its hits leave small gaps (blockstun under the interval), so it is not a lock.

### Throw (1)

`LPLK`, unchanged, already drawn (D157, D160).

## Look

- User: neurons come from his fist, flat grey and white like a diagram. No glow.
- User (2026-12-11), replacing the line above: violet and white energy like Ed's, shaped as an arc of nerve fibres no bigger than the hitbox, like the trail of Ed's flickers,
  painted into the sprites. The standing kick buttons and the heavy air punch reach with it, not with a long arm.
- The specials have the same look (D184): three hooks with arcs for Blitz, stepping forward between them, and neuron webs for the rest:
  thrown from the fist on a bundle of fibres for the Flickers, free for Spark, Shoot, their EX and the super's ball. `art/arc.py` and `art/web.py` paint both; the view draws sprites only.
- User (2026-12-11): the light Flicker winds up differently from the medium one, so the opponent can tell them apart: upright, the glowing rear fist cocked beside his ear, the same arm the charged one uses. Held, he sinks from there into the coil of the charged one (D187).
- A projectile is its own sprite, `<move>_shot`, as big as its box. The snapshot carries each projectile's owner, move and
  facing for it. Spark's web is in Kai's own clip, because a Spark that hits at once never shows a box; its
  `<move>_left` sprite takes over when he goes into Shoot before the burst is gone.
- All of it only reads the snapshot and never feeds anything back.

## Sim and data changes

3 and 4 were confirmed in a throwaway copy of the repo; the rest follow from reading the code.

1. **Hold.** A follow-up may ask for its button to be still held instead of newly pressed. It has to
   count as a press on the current frame, or the "already used" check rejects it.
2. **Pull on block.** A move may carry its own block pushback, negative to pull. Today every block uses
   `knockbackBlock`.
3. **Ball that hits again.** A projectile with `rehit: N` hits only when its remaining life is a multiple
   of N, spends one durability a hit, and is gone at zero. No new field in `GameState`.
4. **Ball hits are not juggle hits.** Otherwise Kai's follow-ups refuse to connect.
5. **Any-of buttons in the loader**, for the shared jumping attacks. The sim already reads "any one of
   these"; the JSON spelling is missing, and so is the starter scaling, which compares the exact button
   and would score a shared light as a heavy.
6. **AI.** Its fireball plan presses 236LP and would now only Spark at full screen. Plans last 4 frames
   and Shoot's window opens later, so it needs a new rule: while its own Spark is out, press 6P.
   Its reversal is the EX Blitz, when it has a bar.
7. **Follow-ups of specials count as specials** (user). The charged Flicker, Shoot and the step-in punch
   chip on block and pay the flat special bonus, which today needs a motion of their own. Target combos
   do not.
8. **A super builds no meter for its attacker** (user), or the ball would hand back more than a bar. The
   rule is for every super, Torv's included; the defender still gains from being hit.

None of these may name a character: each is a data field or a rule for every fighter, so Torv or a third
character gets them from JSON alone. Only the neuron look is Kai's, and it lives in his sprites.

Works already, data only: pull on hit, KK and 4KK (the one with a direction listed first), the punch out
of a step, the step's movement.

Also touched: the fireball-strengths test in `data_test.go` (point it at the Flicker), the asserts in
`tools/sprites.py`, Kai's move list in `client/src/Menu.tsx`, the replay stamps in `testdata/`, the Polish
documentation (`docs/gen/gen.py` and its PDF), and the vault: new decisions from D161, plus the notes on
the roster. D21 (three strengths per special) and D121 (second fireball) are amended.

## Approaches

| | Trade-off |
|---|---|
| **A. Play first, draw second, with one early Flicker clip (chosen, user)** | animations are made once, against tuned timings; the finished Kai shows up late. The early clip tests the riskiest look after 1 animation instead of 31 |
| B. Flicker finished first, then the rest the same way | shows the look early; some redrawing when balance moves |
| C. One move at a time, data and art together | steady progress; every balance change can throw art away |

Order:
1. Sim changes with tests, then Kai's data, with placeholder art. First, so the hand-port can start.
2. The neuron drawing in the view, and one real Flicker clip to judge the look.
3. The user playtests and tunes.
4. The other 30 clips, through `art/pixellab.py`. A move without a clip keeps its placeholder.

## Done when

- Each sim change has a test that fails on the old code, and the determinism and rollback gates pass.
- In a real browser: a tap pokes and a hold pulls, on hit and on block; both steps come out of the
  charge; 236P then 6P reaches full screen; a launched opponent can be knocked back into the super.
- The user has played it and accepted the feel before step 4 starts.

## Left to the builder

Exact frame data and boxes within the jobs above, move ids, the names of new data fields, how the
neurons are drawn, and prompts for the clips.
