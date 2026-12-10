# Kai's Moveset Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kai plays as designed, with placeholder art, neuron effects and one real Flicker clip, ready for the user to playtest.

**Architecture:** Small generic rules in `sim/`, each a data field or a rule for every fighter, then Kai's JSON on top. The view draws neurons from the snapshot plus reach data that `tools/sprites.py` writes into the sheet JSON, so the snapshot does not grow. Order: sim, AI, loader, data, view, clip, records.

**Tech Stack:** Go 1.26 (sim, data), TypeScript + PixiJS 8 + vitest (client), Python + Pillow (sprites), reportlab (docs PDF).

**Spec:** `docs/superpowers/specs/2026-12-10-kai-moveset-design.md`

**Not in this plan:** the other 30 clips. They get their own plan after the user's playtest fixes the timings.

## Global Constraints

- No sim change may name a character. Only the neuron look is Kai's, in the view.
- No floats, maps, goroutines, clock or I/O in `sim/`. No new field in `GameState`, `PlayerState` or `Projectile`.
- 32 moves per character (`MaxMoves`); Kai uses all 32. At most 8 box keyframes a move.
- `+3` is the most any move may have on block (`data_test.go`).
- Every line in `sim/`, `data/` and `client/src/` is retyped by hand later: shortest version that works, one-sentence comments, reasons go to the Decision Log.
- Neurons: flat grey and white, no glow.
- Never edit `~/Dev/universus`.
- Work on `main`, as the repo does. Every commit that changes code also updates the matching text in `docs/gen/gen.py` (in Polish) and rebuilds the PDF: `python docs/gen/gen.py . docs/universus-dokumentacja.pdf`, from a venv with `reportlab` made in the scratchpad.
- Test browsers: headless with the GPU flags from `CLAUDE.md`, `--mute-audio`, killed by profile directory afterwards.

## Review Focus

1. **Still holding down-forward when the charge is decided** (normal after a 236): the charged move must come out, not be refused as "crouching". Tasks 1, 7.
2. **Kai on the right side, facing left:** pull, steps and Shoot go the correct way. Task 7.
3. **A defender pulled off the wall on block:** Kai is not shoved, and nobody leaves the stage. Task 7.
4. **EX Spark at any distance:** it is fast and hits on an interval, so it must not pass through without hitting. Tasks 4, 7.
5. **Kick still held after the charged move ends:** no second move comes out. Task 7.

---

### Task 1: Follow-ups of specials count as specials

**Files:** Modify `sim/character.go`, `sim/fighter.go:304-330`, `sim/state.go:425,461`, `sim/damage.go:31`. Test `sim/state_test.go`, `sim/resource_test.go`.

**Interfaces:**
- Produces: `Move.Special int32`; `func (m *Move) IsSpecial() bool`, true for a motion or `Special != 0`.

- [ ] **Step 1: Failing tests**

```go
// resource_test.go: the jab marked special chips; restore the fixture in t.Cleanup.
func TestASpecialFollowUpChips(t *testing.T) {
	c := char(); saved := *c; t.Cleanup(func() { *c = saved })
	c.Moves[0].Special = 1
	s := facing(30)
	full := s.Players[1].Health
	blocked(t, &s)
	if got := full - s.Players[1].Health; got != 10 { // 100 damage, 10% chip
		t.Errorf("chip = %d, want 10", got)
	}
}

// state_test.go: a special's follow-up comes out while crouching, a plain one does not.
func TestASpecialFollowUpIgnoresStance(t *testing.T) {
	for _, special := range []int32{0, 1} {
		f := withSecondStage(t)
		char().Moves[f].Dir, char().Moves[f].Special = 0, special
		s := fireballRecovery(t)
		s.Advance([2]uint16{InDown | InLP, 0})
		if got := s.Players[0].MoveIndex == f; got != (special == 1) {
			t.Errorf("special %d: follow-up out = %v", special, got)
		}
	}
}
```

- [ ] **Step 2:** `go test ./sim -run SpecialFollowUp` fails to compile: no field `Special`.
- [ ] **Step 3: Implement.** Use `IsSpecial()` in the chip check, the flat meter bonus, `starterScale`, and the stance gate in `moveFor`. Keep `Motion != MotionNone` for the motion check itself, `tierOf` and `Category`: a follow-up has no motion to match and stays `CancelTarget`.
- [ ] **Step 4:** `go test ./sim` passes.
- [ ] **Step 5:** Update gen.py (chip, section 4.8), rebuild, commit `feat: follow-ups of specials count as specials`.

### Task 2: A follow-up can ask for a held button

**Files:** Modify `sim/character.go`, `sim/fighter.go` (`moveFor`). Test `sim/state_test.go`.

**Interfaces:**
- Produces: `Move.Hold int32`. A follow-up with it comes out on a frame of its window if its buttons (mask and `presses()`) are down on that frame.

- [ ] **Step 1: Failing test**

```go
func TestAHeldButtonBranchesTheMove(t *testing.T) {
	f := withTargetCombo(t)
	mv := &char().Moves[f]
	mv.Hold, mv.Whiff, mv.WindowStart, mv.WindowEnd = 1, 1, 3, 4
	for _, held := range []bool{false, true} {
		s := facing(200)
		for i := range 6 {
			in := uint16(0)
			if i == 0 || held { in = InLP }
			s.Advance([2]uint16{in, 0})
		}
		if got := s.Players[0].MoveIndex == f; got != held {
			t.Errorf("held %v: branched %v", held, got)
		}
	}
}
```

- [ ] **Step 2:** Run it; fails to compile.
- [ ] **Step 3: Implement** in `moveFor`: for a `Hold` move the press frame is `now` if `held(mv.Button, mv.presses(), p.at(now, 0))`, else the move is skipped. It must be `now`, not the original press: that one is already in `Eaten` and would be rejected.
- [ ] **Step 4:** `go test ./sim` passes, including `TestOnePressFiresOneMove`.
- [ ] **Step 5:** gen.py (4.7), rebuild, commit `feat: a follow-up can come out of a held button`.

### Task 3: A move can set its block push, and supers build no meter

**Files:** Modify `sim/character.go`, `sim/knockback.go:7`, `sim/state.go` (`applyHit`, `absorbHit`, `cleanHit`). Test `sim/knockback_test.go`, `sim/super_test.go`.

**Interfaces:**
- Produces: `Move.BlockPush Fix`, forward-relative, negative pulls, 0 means `balance.KnockbackBlock`.

- [ ] **Step 1: Failing tests**

```go
func TestABlockCanPull(t *testing.T) {
	c := char(); saved := *c; t.Cleanup(func() { *c = saved })
	c.Moves[0].BlockPush = -FromInt(2)
	s := strike(t, 40, InLP, InRight)
	if s.Players[1].State != StateBlockstun { t.Fatal("setup: not blocked") }
	if got := pushStep(t, &s); got != -FromInt(2) {
		t.Errorf("first frame moved %v, want 2 units toward the attacker", got)
	}
}

func TestASuperBuildsNoMeterForItsAttacker(t *testing.T) {
	s := facing(30)
	s.Players[0].Super = BarUnits
	qcfx2(&s, InLP)
	for range 120 { s.Advance([2]uint16{0, 0}) }
	if s.Players[1].Super == 0 { t.Fatal("the super never hit, or the defender gained nothing") }
	if got := s.Players[0].Super; got != 0 { t.Errorf("attacker meter = %d, want 0", got) }
}
```

- [ ] **Step 2:** Run both; first fails to compile, then the second fails on a positive meter.
- [ ] **Step 3: Implement.** Attacker meter is 0 for `mv.Super != 0` in all three places: damage on a clean hit, damage on an absorbed hit, and the flat special bonus. The defender's gain is untouched.
- [ ] **Step 4:** `go test ./sim` passes.
- [ ] **Step 5:** gen.py (4.8, 4.9), rebuild, commit `feat: pull on block; supers build no meter`.

### Task 4: Projectiles that hit again

**Files:** Modify `sim/character.go` (`ProjectileSpec`), `sim/projectile.go:147-180`, `sim/state.go` (`cleanHit`). Test `sim/projectile_test.go`.

**Interfaces:**
- Produces: `ProjectileSpec.Rehit int32`, frames between hits, 0 = hits once. Uses `Projectile.Hits` as the hits left.

- [ ] **Step 1: Failing test.** Fixture move 2 with `Speed: One, Rehit: 10, Durability: 3`, `KnockbackVY: FromInt(3)`; player 1 placed 60 units ahead of player 0 after `fireball(t)`. Record the frame of every health drop for 200 frames. Assert:
  - 3 hits, then `live(&s) == 0`;
  - the first lands on the same frame as with `Rehit: 0` (it hits on contact, it does not wait for the interval);
  - the hits are exactly `10 + Hitstop` frames apart;
  - `s.Players[1].Juggle == 0` after the third hit, though the defender was airborne for the last two.

  Name it `TestAProjectileHitsAgainOnItsInterval`.
- [ ] **Step 2:** Run it; fails to compile.
- [ ] **Step 3: Implement** in `resolveProjectiles`. No state is added, so the interval lives in `Life`:

```go
if n := mv.Proj.Rehit; n > 0 && pr.Hits < mv.Proj.Durability && pr.Life%n != 0 {
	break // between hits
}
s.applyHit(int(pr.Owner), defender, mv, in[defender])
pr.Hits--
if n := mv.Proj.Rehit; n == 0 || pr.Hits <= 0 {
	pr.Active = 0
} else {
	pr.Life -= pr.Life % n // the first hit starts the interval
}
break
```

  `pr.Life` must stay above 0 after the subtraction, or the next frame expires it: use `max(…, 1)`. In `cleanHit`, count a juggle hit only when `mv.Proj.Rehit == 0`.
- [ ] **Step 4:** `go test ./sim` passes, including `TestFireballHitsOnceAndIsSpent` and the clash tests.
- [ ] **Step 5:** gen.py (4.10), rebuild, commit `feat: projectiles that hit on an interval`.

### Task 5: The AI uses a second stage and an escape that works

**Files:** Modify `sim/ai.go`. Test `sim/ai_test.go`.

**Interfaces:**
- Consumes: `PlayerState.followOpen(mv *Move) bool`.
- Produces: plans `aiShoot` (age 0: `fwd|InLP`) and `aiEXDP` (→ ↓ →, with `InLP|InMP` on the last), added just before `aiPlanCount`.

- [ ] **Step 1: Failing tests**
  - `TestAIFollowsItsFireball`: `withSecondStage`, then `fireballRecovery`; `certain(t)`; `aiDecide(&s, 0, &s) == aiShoot`.
  - `TestAIEscapesWithWhatIsInvincible`: player 1 in `StateBlockstun`, `AIReversalPercent: 100`, player 0 idle 60 units away. Fixture as is gives `aiDP`. With `Moves[17].InvulnEnd = 0` it gives neither DP plan. With that and an added copy of move 17 (`Button` any two punches, `Need: 2`, `Meter: 400`, `InvulnEnd: 8`) it gives `aiEXDP` at 400 meter and neither at 399.
- [ ] **Step 2:** Run; fails to compile.
- [ ] **Step 3: Implement.**
  - The second-stage rule goes first after the random roll: an open follow-up with `Whiff != 0` that fires a projectile.
  - The reversal rule asks for an invincible `MotionDP` move: the EX if affordable, else the plain one, else no reversal. Anti-air keeps `aiDP`.
- [ ] **Step 4:** `go test ./sim` passes.
- [ ] **Step 5:** gen.py (AI section), rebuild, commit `feat: the AI follows its fireball and escapes with an invincible move`.

### Task 6: The loader reads the new fields

**Files:** Modify `data/data.go`, `sim/damage.go:31`. Test `data/data_test.go`, `sim/damage_test.go`.

**Interfaces:**
- Produces in JSON: `"hold": true`; `"blockPush": -6.0`; `"rehit": 24` inside `projectile`; a button spec `"LP/LK"` meaning any one of those. `Special` is never written: the loader sets it on any follow-up whose source `IsSpecial()`. A source is listed before its follow-ups.

- [ ] **Step 1: Failing tests**

```go
func TestAnyOfButtons(t *testing.T) {
	mask, need, err := parseButtons("LP/LK")
	if err != nil || mask != sim.InLP|sim.InLK || need != 1 {
		t.Errorf("LP/LK = %#x need %d, %v", mask, need, err)
	}
}
```

  `TestFollowUpsOfSpecialsAreSpecial`: in the loaded roster `236P>6P` has `Special == 1`, and Torv's `5HP>5HP` has 0. Add the helper `moveNamed(t *testing.T, file, id string) int32`, which decodes the character file and returns the index; Task 7 uses it.

  Add rows to `TestStarterScaleIsDerived`: `InLP|InLK` light, `InMP|InHP` heavy, `InMK|InHK` heavy. A shared button scales as its heaviest.
- [ ] **Step 2:** Run; they fail.
- [ ] **Step 3: Implement.** `Hold` joins the bools in the `move` wrapper. `blockPush` and `rehit` need nothing, since the keys are the sim's field names. `starterScale` tests `InHP|InHK`, then `InMP|InMK`, then light.
- [ ] **Step 4:** `go test ./data ./sim` passes.
- [ ] **Step 5:** gen.py (6.4 field table), rebuild, commit `feat: loader reads hold, blockPush, rehit and any-of buttons`.

### Task 7: Kai's data

**Files:** Modify `data/characters/00-shoto.json` (all of `moves`), `data/data_test.go:56-69`, `tools/sprites.py:399`, `client/src/Menu.tsx:275`. Regenerate `client/public/sprites/*`, `testdata/m0-10k.inputs`, `testdata/botmatch.inputs`. Test `data/kai_test.go`.

**Interfaces:**
- Consumes: every field above, `moveNamed`.
- Produces: the move ids below, which are also the sprite tags.

Everything above `moves` in the file stays. `LPLK` stays as it is. `s/a/r` is startup/active/recovery, `hs`/`bs` hitstun/blockstun, `stop` hitstop, `hit` the hitbox `[x, y, w, h]` on the active frames. Hurtboxes: stand `[-12,0,24,48]`, crouch `[-12,0,24,32]`, air `[-12,4,24,40]`, widened to 30 on active frames and no further, so the neuron chain cannot be hit.

List order: `236236P, 236PP, 236KK, 623PP, 236P, 236LK, 236MK, 236HK, 623P, LPLK`, the 12 ground normals, the 3 air normals, `236K, 236K>4KK, 236K>KK, 236K>KK>P, 5LP>5MP, 5MP>5HP, 236P>6P`. `4KK` must come before `KK`, since a tie goes to the first.

**Normals.** SS = cancels into special and super, S = super only.

| id | s/a/r | dmg | hs | bs | stop | hit | level | cancel |
|---|---|---|---|---|---|---|---|---|
| 5LP | 4/3/7 | 300 | 13 | 8 | 6 | 12,30,22,12 | mid | SS |
| 5LK | 6/3/11 | 300 | 16 | 10 | 6 | 12,32,28,10 | mid | SS |
| 5MP | 7/3/12 | 600 | 20 | 13 | 8 | 12,28,24,16 | mid | SS |
| 5MK | 9/3/15 | 600 | 18 | 12 | 8 | 12,30,36,10 | mid | SS |
| 5HP | 10/4/16 | 800 | 23 | 15 | 10 | 12,20,32,16 | mid | S |
| 5HK | 20/3/17 | 800 | 21 | 13 | 10 | 12,26,30,22 | overhead | S |
| 2LP | 4/3/8 | 250 | 13 | 8 | 6 | 12,18,22,12 | mid | SS |
| 2MP | 7/3/13 | 500 | 18 | 11 | 8 | 12,20,26,20 | mid | SS |
| 2HP | 8/4/20 | 800 | 20 | 15 | 10 | 10,26,26,26 | mid | S, knockback 1.0,4.5 |
| 2LK | 5/2/10 | 250 | 13 | 8 | 5 | 12,2,24,10 | low | SS |
| 2MK | 8/3/14 | 500 | 16 | 11 | 8 | 12,2,32,12 | low | SS |
| 2HK | 10/3/22 | 700 | 20 | 12 | 10 | 12,2,40,10 | low | S, knockdown |
| jLP `LP/LK` | 5/4/8 | 300 | 14 | 11 | 6 | 10,20,24,16 | overhead | landing 3 |
| jHP `MP/HP` | 8/5/12 | 700 | 18 | 14 | 10 | 10,16,30,22 | overhead | landing 5 |
| jHK `MK/HK` | 9/6/14 | 800 | 18 | 14 | 10 | -30,4,60,26 | overhead | landing 6 |

**Specials and follow-ups.** All mid.

| id | input | s/a/r | dmg | hs | bs | stop | hit | rest |
|---|---|---|---|---|---|---|---|---|
| 236LK | qcf LK | 14/3/20 | 600 | 23 | 17 | 8 | 12,30,40,10 | |
| 236MK | qcf MK | 18/3/22 | 800 | 25 | 18 | 8 | 12,30,58,10 | |
| 236HK | qcf HK | 14/4/22 | 700 | 24 | 17 | 8 | 12,56,44,40 | knockback 1.0,4.0 |
| 236K | K, hold | 22/4/18 | 900 | 26 | 24 | 10 | 12,28,63,14 | after 236LK, 236MK; needsHit false; window 10,11; knockback -1.6,4.0; blockPush -6.0; cancel super |
| 236KK | qcf KK, meter 1000 | 20/4/20 | 1000 | 26 | 26 | 10 | 12,28,63,14 | knockback and blockPush as 236K |
| 236K>4KK | KK, dir 4 | 6/1/11 | 0 | 0 | 0 | 0 | none | after 236K; needsHit false; window 0,20; launch -2.4,0 |
| 236K>KK | KK | 6/1/11 | 0 | 0 | 0 | 0 | none | as above, launch 2.4,0 |
| 236K>KK>P | P | 9/3/22 | 700 | 24 | 12 | 10 | 12,24,30,20 | after 236K>KK; needsHit false; window 6,18; knockback 1.0,4.2; cancel super |
| 236P | qcf P | 12/3/22 | 500 | 22 | 19 | 8 | none | projectile speed 0, life 10, spawn 18,18, box 0,0,30,24, durability 1 |
| 236P>6P | P, dir 6 | 13/3/26 | 600 | 22 | 20 | 8 | none | after 236P; needsHit false; projectile speed 3.5, life 100, spawn 22,20, box 0,0,20,14, durability 1 |
| 236PP | qcf PP, meter 1000 | 12/3/24 | 450 | 22 | 17 | 6 | none | projectile speed 4.5, life 120, spawn 18,20, box 0,0,24,18, durability 2, rehit 4 |
| 623P | dp P | 6/10/30 | 900 | 20 | 14 | 10 | 4,-4,26,70 | launch 2.0,8.0; knockback 1.5,4.0; juggleLimit 4 |
| 623PP | dp PP, meter 1000 | 3/14/40 | 1000 | 22 | 15 | 12 | 4,-4,28,76 | as today's 623EX, but invuln 0,17; juggleLimit 4; no cancel |
| 236236P | qcfx2 P, super, meter 3000 | 8/3/24 | 500 | 26 | 18 | 3 | none | invuln 0,8; knockback 0.8,3.2; juggleLimit 12; projectile speed 1.2, life 240, spawn 22,0, box 0,0,40,50, durability 5, rehit 24 |
| 5LP>5MP | MP | 6/3/12 | 500 | 20 | 12 | 8 | 12,28,24,16 | after 5LP; cancel SS |
| 5MP>5HP | HP | 9/4/22 | 800 | 26 | 16 | 10 | 12,20,32,16 | after 5MP; knockback 7.5,0 |

- [ ] **Step 1: Failing tests** in `data/kai_test.go`. Each plays the real roster through `loadRoster`, with inputs given facing-relative so the same script runs on both sides. Assertions:

| Test | Asserts |
|---|---|
| `TestKaiFillsHisSlots` | 32 moves |
| `TestFlickerTapPokesHoldPulls` | tap LK stays in `236LK`; hold reaches `236K`, also when the stick stays on ↘; gap after `236K` connects at 60 units is smaller than before, on hit and on a crouching block; both sides |
| `TestHoldingThroughTheChargeGivesNothingElse` | LK held 120 frames from the press: after `236K` ends Kai is idle and never attacks again |
| `TestTheStepsComeOutOfTheCharge` | LK held, MK tapped 5 frames into `236K` gives `236K>KK` and moves Kai at least 35 units forward; with back held, `236K>4KK` and 35 back; P during the step in gives `236K>KK>P`; both sides |
| `TestHighFlickerOnlyHitsTheAirborne` | `236HK` at 40 units: no damage to either character standing or crouching, damage to one at y = 30 in `StateAir` |
| `TestShootCrossesTheScreen` | at 130 units (the screen allows about 142) `236P` alone does nothing, `236P` then 6P hits; both sides |
| `TestEXSparkNeverPassesThrough` | exactly 2 hits at every gap from 30 to 130 in steps of 5, on hit and on block |
| `TestThePullOffTheWall` | defender's back on the wall, crouch-blocking `236K`: the gap shrinks, Kai does not move back, both stay inside the stage |
| `TestTheSuperBallJuggles` | super at 50 units: at least 3 hits in one combo and the defender airborne between them; on block the defender is actionable at least once between two hits |

  In `data_test.go`, point the strengths check at the Flicker: `MotionQCF`, no meter, kick buttons, 3 found.
- [ ] **Step 2:** `go test ./data` fails on all of them.
- [ ] **Step 3: Write the JSON** from the tables. If a behaviour test fails on numbers alone, tune the number, keep the job, and list every changed value in the commit body.
- [ ] **Step 4:** Update the tag assert in `tools/sprites.py` to `{"236LK", "236MK", "236HK", "236K", "623P", "prejump", "landing"}`, and the menu list to: flicker `↓↘→ + K, hold to pull`; steps `KK or ← KK while held`; spark `↓↘→ + P, then → + P`; uppercut `→↓↘ + P or →↓→`; target `LP MP, MP HP`; super unchanged.
- [ ] **Step 5: Regenerate and run everything**

```bash
python3 tools/sprites.py
go run ./tools/replay gen 10000 testdata/m0-10k.inputs
go run ./tools/replay bot testdata/botmatch.inputs
go vet ./... && go test ./... && tools/determinism.sh && node tools/bench.mjs
cd client && pnpm lint && pnpm wasm && pnpm exec vitest run && pnpm build
```

  Expected: all pass, and the gate reports identical checksums for all four logs. `go test ./...` needs `TEST_DATABASE_URL` for the store tests; say so if they were skipped.
- [ ] **Step 6:** gen.py: 4.7 examples, the 4.9 worked example, 4.10 durabilities, the 6.1 table, and the startup chart's axis, which must reach 22. Rebuild, look at the changed pages, commit `feat: Kai's new moveset`.

### Task 8: Neurons in the view

**Files:** Create `client/src/game/neurons.ts`, `client/src/game/neurons.test.ts`. Modify `tools/sprites.py` (sheet meta), `client/src/game/sprites.ts`, `client/src/game/draw.ts:134,258`.

**Interfaces:**
- `tools/sprites.py` writes `meta.moveReach`, one entry per move: `[startup, active, x, y]` in sim units, the far edge and middle height of the first hitbox, or of the projectile's box at spawn; `null` for neither.
- `Sheet.reach(moveIndex): [number, number, number, number] | null` and `Sheet.moveTag(moveIndex): string`.
- `neurons.ts`: `chainLength(stateFrame: number, startup: number, active: number, hit: boolean): number` (0 to 1); `nodes(w: number, h: number): {x: number; y: number}[][]`, layers of points inside a `w`×`h` pixel box; `drawChain(g, from, to)`; `drawNetwork(g, x, y, w, h)`.

- [ ] **Step 1: Failing tests** in `neurons.test.ts`
  - `chainLength(s, 18, 3, false)`: 0 at 14, 1 at 18 and 20, between 0 and 1 at 16 and 23, 0 at 27. It grows over the 3 frames before startup and shrinks over the 6 after the active ones.
  - With `hit` true it stays 1 for 12 frames after the active ones, then shrinks the same way.
  - `nodes(48, 34)`: every point inside the box; at least 2 layers; `nodes(96, 120)` has more points than `nodes(48, 34)`.
- [ ] **Step 2:** `pnpm exec vitest run src/game/neurons.test.ts` fails.
- [ ] **Step 3: Implement.**
  - In `draw.ts` a table by tag says which moves show what: `236LK, 236MK, 236HK, 236K, 236KK` a chain, `236P` a network at its reach for 10 frames from startup.
  - The chain runs from the fist, `{x: 14, y: 36}` units from the feet, to the reach point, or to the opponent's middle (`y + 24`) while `hasHit > 0`. Mirror both by `facing`.
  - Every projectile box draws `drawNetwork` instead of the red box. The red box moves to the `?boxes` overlay.
  - Colours `0xe8ecf2` for nodes and `0x8a94a6` for lines, no alpha glow.
- [ ] **Step 4:** Regenerate sprites, then lint, vitest and build all pass.
- [ ] **Step 5: Look at it** in a real browser in training mode: a tap, a hold on hit, a hold on block, both steps, Spark then Shoot, EX Spark, the super. Take a screenshot of each and look at them: the chain must start at the fist and end on the opponent when it connects, also facing left.
- [ ] **Step 6:** gen.py (view section), rebuild, commit `feat: Kai's neurons drawn in the view`.

### Task 9: One real Flicker clip

**Files:** Create `art/kai/236MK.png`, `art/kai/236MK.json`. Regenerate `client/public/sprites/kai.*`.

- [ ] **Step 1:** Generate with `animate_image_pixminimax` from `art/kai/pixellab/kai_160_west.png`, `direction=west`, `view=side`. Prompt: only this character, no effects; from his guard he snaps one straight jab at shoulder height, arm fully extended, holds it, pulls back to guard; feet planted. Costs about 1 generation; three tries at most before showing the user what came out.
- [ ] **Step 2:** Install with `python3 art/pixellab.py <job> kai 236MK`, choosing `--frames` and `--hold` so the first fully extended drawing starts on game frame 18 and the clip lasts 43 frames. Check the feet do not slide.
- [ ] **Step 3:** Measure the fist on the extended drawing and correct the fist point from Task 8 if the chain does not touch it.
- [ ] **Step 4:** `python3 tools/sprites.py`, then record the move in the browser as in Task 8, on hit and on a miss.
- [ ] **Step 5:** Commit `art: Kai's medium Flicker`. Show the user the screenshots. **Their verdict on the look decides whether the other 30 clips go ahead this way.**

### Task 10: Records, then hand over for the playtest

**Files:** Modify `CLAUDE.md`, the vault's `00 Meta/Decision Log.md`, `03 Game Design/Roster Plan.md`, `03 Game Design/Combat System.md`, `01 Thesis/Implementation Log.md`. Update the project memory.

- [ ] **Step 1:** Append to the Decision Log, each with its reason from the spec: D161 Kai is modelled on Ed, with his weakness up close, and amends D21 and D121; D162 held-button follow-ups, decided at one frame; D163 own block push, so a block can pull; D164 projectiles that hit on an interval and do not count as juggle hits; D165 follow-ups of specials are specials; D166 supers build no meter; D167 neurons drawn by the view from the sheet's reach data, the snapshot unchanged; D168 the AI's second stage and escape.
- [ ] **Step 2:** Rewrite Kai's moveset in Roster Plan, the follow-up part of Combat System, and the lines in `CLAUDE.md` this makes wrong. Log the problems met in the Implementation Log, the uppercut's dead super cancel among them.
- [ ] **Step 3:** Commit `docs: Kai's moveset recorded`.
- [ ] **Step 4:** Give the user a playtest list: whether the charge is worth fearing, whether the steps feel useful, jab pressure, the overhead's speed, the super's damage with follow-ups, and Kai against Torv up close. Ask for the saved input log, which goes to `testdata/`.
