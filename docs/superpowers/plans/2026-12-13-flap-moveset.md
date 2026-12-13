# Flap's Moveset Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Torv becomes Flap, plays as designed on placeholder art with an approved base sprite, and is ready for the user to playtest.

**Architecture:** First the base sprite, approved by the user before anything else. Then four small generic rules (a loader button kind, a throw that stops its thrower, a `stop` frame, two-button moves as specials), each with a test that fails on the old code. Then the rename and Flap's JSON on top, then one AI plan, then a browser check.

**Tech Stack:** Go 1.26 (sim, data), TypeScript + React + vitest (client), Python + Pillow (sprites), reportlab (docs PDF), PixelLab MCP (base sprite).

**Spec:** `docs/superpowers/specs/2026-12-13-flap-moveset-design.md`

**Not in this plan:** every clip after the base sprite (moves, reactions, the four grab pairs). They get their own plan after the user's playtest fixes the timings, as Relu's did.

## Global Constraints

- No sim or loader rule may name a character.
- No floats, maps, goroutines, clock or I/O in `sim/`. No new field in `GameState`, `PlayerState` or `Projectile`.
- 32 moves per character (`MaxMoves`); Flap uses about 29. At most 8 box keyframes a move.
- `+3` is the most any move may have on block (`data_test.go`).
- Every line in `sim/`, `data/` and `client/src/` is retyped by hand later: shortest version that works, one-sentence comments, reasons go to the Decision Log (next number **D194**).
- Never edit `~/Dev/universus`. Work on `main`.
- Every commit that changes code also updates the matching text in `docs/gen/gen.py` (in Polish) and rebuilds the PDF: `python docs/gen/gen.py . docs/universus-dokumentacja.pdf`, from a venv with `reportlab` in the scratchpad.
- A change under `data/` moves `Version()`: re-stamp `go run ./tools/replay gen 10000 testdata/m0-10k.inputs` and `go run ./tools/replay bot testdata/botmatch.inputs`, then `tools/determinism.sh` must pass on the whole corpus.
- Test browsers: headless with the GPU flags from `CLAUDE.md`, `--mute-audio`, `navigator.getGamepads` stubbed, killed by profile directory afterwards.
- PixelLab generations cost the user's monthly budget (resets 2027-01-08): check `get_balance` before Task 1 and report the cost after it.

## Review Focus

1. **Two punches pressed one frame apart** (MP, then HP a frame later): the lariat comes out, not 5HP followed by nothing. Task 7 test `TestFlapsLateSecondPunchIsTheLariat` (it needs the shipped list order, so it cannot live in the sim fixture).
2. **Three punches with an empty gauge:** the plain lariat comes out, not nothing. Task 2 test.
3. **Running grab against a cornered opponent:** the victim snaps against the wall and Flap does not end up inside or past them. Task 3 test `TestAConnectingThrowStopsItsThrower` runs a second case with the defender at the wall.
4. **Flap on the right side, facing left:** the run and the lariat's rear arm go the right way. Task 4 test runs both facings; Task 8 checks it in the browser.
5. **Relu's KK steps out of the charge** must stay follow-ups, not turn into specials that come out of neutral. Task 5 test `TestRelusStepsStayFollowUps`.

---

### Task 1: Base sprite (user gate)

**Files:**
- Create: `art/flap/pixellab/flap_base_west.png` (uncommitted, as Relu's PixelLab files were until approved)

- [ ] **Step 1: Generate 2–3 candidates** with PixelLab `create_image_pro_flash` (side view, facing west, 160×160 canvas, figure ~125 px tall): "stocky young man, powerlifter build, very big arms, round face, buzz cut, dark rectangular glasses, black tank top, thin silver chain, big black wristwatch, grey joggers, white sneakers, fighting-game idle stance, pixel art, no effects". Use the three photos in `~/Pictures` as reference images if the tool takes them.
- [ ] **Step 2: Show the candidates to the user** as PNGs at 3× nearest-neighbour in the scratchpad, next to `art/relu/pixellab/` base for scale. Stop here until the user (and ideally the friend) picks one or asks for edits (`edit_image_pro_flash`).
- [ ] **Step 3: Save the approved one**, flipped to face right only if the pipeline needs it (Relu's west images are flipped by `art/pixellab.py`, so keep west). Record the job id and cost in the session memory note for Flap's art (new memory file, like `kai-pixellab-art.md`).

### Task 2: The loader reads three punches

**Files:** Modify `data/data.go:273-279` (`kinds`). Test `data/data_test.go`.

**Interfaces:** Produces the JSON button kinds `"PPP"` and `"KKK"` (mask of the three buttons, `Need` 3).

- [ ] **Step 1: Write the failing test** `TestThreeOfAKind` in `data/data_test.go`:
  `parseButtons("PPP")` returns `sim.InLP|sim.InMP|sim.InHP, 3, nil`; `parseButtons("KKK")` returns the three kicks, `3`, `nil`.
- [ ] **Step 2: Run** `go test ./data -run TestThreeOfAKind` → FAIL, `unknown button "PPP"`.
- [ ] **Step 3: Add** `"PPP"` and `"KKK"` rows to `kinds`. Amend the EX test above line 203 to accept `mv.Need == 2 || mv.Need == 3`, message "any two or three of a kind".
- [ ] **Step 4: Sim test** `TestThreePunchesPickTheEXOnlyWhenPaid` in `sim/ex_test.go`: on a fixture copy (save/restore `*char()` with `t.Cleanup`, as `TestAIEscapesWithWhatIsInvincible` does) add move A = `Button: InLP|InMP|InHP, Need: 2` and move B = same with `Need: 3, Meter: 1000`. Pressing `InLP|InMP|InHP` with `Super = 1000` gives B; with `Super = 0` gives A; pressing `InLP|InMP` gives A.
- [ ] **Step 5: Run** `go test ./data ./sim` → PASS. If the sim test fails on selection, stop and report: the spec assumes the meter tier already ranks B first (`tierOf`, `sim/fighter.go:369`).
- [ ] **Step 6: Commit** `feat: three of a kind is a button press` with the gen.py line on button kinds updated.

### Task 3: A throw that connects stops its thrower

**Files:** Modify `sim/throw.go:33` (`applyThrow`). Test `sim/throw_test.go`.

- [ ] **Step 1: Write the failing test** `TestAConnectingThrowStopsItsThrower`: fixture copy, move 16 (the command throw) gets `LaunchVX: FromInt(3)`, `Active: 12`. From `facing(60)`, `hcf(&s, InHP)`, advance until `Players[1].State == StateThrown`. Assert `Players[0].VX == 0`, then advance through the rest of the move and assert `Players[0].X` did not change after the connect and `Players[0].X < Players[1].X`. Second case: defender starts against the right wall (`X` at the stage's right bound); same assertions.
- [ ] **Step 2: Run** `go test ./sim -run TestAConnectingThrowStopsItsThrower` → FAIL (VX is 3).
- [ ] **Step 3: Implement**: in `applyThrow`, after a successful connect (past the tech return), `ap.VX = 0`.
- [ ] **Step 4: Run** `go test ./sim` → PASS.
- [ ] **Step 5: Commit** `feat: a throw that connects stops its thrower`, gen.py throw section updated.

### Task 4: A move can stop moving at a given frame

**Files:** Modify `sim/character.go` (`Move`), `sim/fighter.go:408` (`advanceState`, the `StateAttack` case). Test `sim/launch_test.go`.

**Interfaces:** Produces `Move.Stop int32`, JSON key `"stop"` (read by the embedded `sim.Move`, no loader code): the move frame from which a grounded move's `VX` is zero; 0 means never.

- [ ] **Step 1: Write the failing test** `TestAMoveStopsAtItsStopFrame`, both facings: fixture copy, move 0 (the jab) gets `LaunchVX: FromInt(2)`, `Stop: 3`. Advance through the move; record `X` when `StateFrame == 3`; assert `X` never changes after that, and that it changed before it in the facing's forward direction. Control case: `Stop: 0` keeps moving to the end (today's behaviour).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**: field `Stop int32` with a one-line comment; in the `StateAttack` case: if `mv.Stop > 0 && p.StateFrame >= mv.Stop && !p.Airborne()`, `p.VX = 0`.
- [ ] **Step 4: Run** `go test ./...` → PASS (no shipped move has `stop`, so nothing else moves).
- [ ] **Step 5: Commit** `feat: a move can stop at a given frame`, gen.py Move field table updated.

### Task 5: Two-button moves without a motion are specials

**Files:** Modify `data/data.go:190-196` (where `Special` is derived), `sim/character.go:249` (`Category`). Test `data/data_test.go`, `sim/state_test.go`.

**Interfaces:** Rule: a move with no motion, not a throw, with `Need >= 2` gets `Special = 1` in the loader. `Category` returns `CancelSpecial` when `m.IsSpecial()` (after the `After` and `Super` checks), so follow-ups stay `CancelTarget`. Consequence by design: such a move chips, pays the special meter bonus and skips the stance check, like any special.

- [ ] **Step 1: Write the failing tests**:
  - `sim/state_test.go` `TestASpecialFlaggedMoveIsCancelledIntoAsSpecial`: fixture copy adds move `Button: InMP|InHP, Need: 2, Special: 1`; `connect(t, &s, InLP)` (the jab cancels into specials), then press `InMP|InHP` → that move comes out.
  - `data/data_test.go` `TestTwoButtonMovesAreSpecial`: in the shipped roster, every move with `Motion == MotionNone`, `Throw == 0`, `Need >= 2` has `Special == 1`.
  - `data/data_test.go` `TestRelusStepsStayFollowUps`: `236K>KK` and `236K>4KK` have `Category() == sim.CancelTarget`.
  - Repoint `TestFollowUpsOfSpecialsAreSpecial` (line 265) from `01-grappler.json` `5HP>5HP` to `00-shoto.json` `5LP>5MP`, since Task 7 removes Torv's target combo.
- [ ] **Step 2: Run** `go test ./sim ./data` → the first and the data test FAIL (the data test passes vacuously until Task 7 adds the lariat; note it).
- [ ] **Step 3: Implement** the loader line and the `Category` change.
- [ ] **Step 4: Run** `go test ./...` → PASS.
- [ ] **Step 5: Commit** `feat: two-button moves without a motion are specials`, gen.py cancel section updated.

### Task 6: Torv is renamed Flap

**Files:** Modify `data/characters/01-grappler.json` (`name`, `_comment`), `tools/sprites.py:62,180,413`, `client/src/Menu.tsx:282`, `client/src/Menu.test.tsx:6,8,17,22`, `docs/gen/gen.py` (every `Torv`/`Torva`/`torv`; the `hcf` label `'63214'` → `'41236'` at lines 197, 410, 591, 1630, and "HCB" → "HCF"). Regenerate `client/public/sprites/flap.*` and delete `torv.*` with `python3 tools/sprites.py`.

**Interfaces:** Produces sprite name `flap`, victim tags `thrown_flap_<id>`, art folder `art/flap/`.

- [ ] **Step 1:** In `Menu.test.tsx` replace `Torv`/`torv` with `Flap`/`flap`; run `pnpm exec vitest run src/Menu.test.tsx` in `client/` → FAIL.
- [ ] **Step 2:** Rename in the JSON, `BODIES` key and comment in `sprites.py`, the `Menu.tsx` key. Fix the grab's arrows in `Menu.tsx` from `→↘↓↙←` to `←↙↓↘→` (the engine's `hcf` is 41236, `sim/input.go:69`). Rename the move ids `63214LP/MP/HP/EX` to `41236LP/MP/HP/PP` in the JSON and the `sprites.py` assert (`thrown_flap_41236HP`).
- [ ] **Step 3:** `python3 tools/sprites.py`, `git rm client/public/sprites/torv.*`; run `go test ./...`, `pnpm exec vitest run`, `pnpm lint` → PASS.
- [ ] **Step 4:** Re-stamp the logs and run `tools/determinism.sh` → PASS.
- [ ] **Step 5:** Vault: Decision Log **D194 — Torv is renamed Flap** with the reason (drawn after the user's second friend, user's call 2026-12-13); Roster Plan's "Open" paragraph and grappler heading.
- [ ] **Step 6: Commit** `feat: Torv is renamed Flap`, with gen.py and the PDF.

### Task 7: Flap's moves

**Files:** Modify `data/characters/01-grappler.json` (replace the 26 moves), `client/src/Menu.tsx` (Flap's move list), `docs/gen/gen.py` (roster table lines 576-583). Test `data/data_test.go`.

**Interfaces:** Consumes `"PPP"` (Task 2), throw stop (Task 3), `stop` (Task 4), the two-button special rule (Task 5).

Move list, in this file order (the order matters: the lariat must come before the single-punch normals, a follow-up after its source, and `LPLK` stays the only motion-less throw). Numbers are the spec's starting points; boxes start from Torv's (stand hurt `[-14, 0, 28, 52]`, hitbox `x` from 14, reach = `x + w`); every grab keeps `throwDistance: 40` and `blockstun: 0`.

| # | id | input | key fields |
|---|---|---|---|
| 1 | `PP` | stand, `PP` | startup 6, 2 hits × 450 (`hitNum`), hitboxes front and behind at head height, reach 40 each side, about −10 on block |
| 2 | `PPP` | stand, `PPP`, meter 1000 | startup 5, `invuln [0, 7]`, 3 hits × 400, knockdown |
| 3–17 | the 15 normals | as in the spec's table | `cancel`: lights and mediums `["special", "super"]`, heavies `["super"]`; jHP has a hitbox behind (16) as well as in front (24); 2LK, 2MK, 2HK `attackLevel: "low"` |
| 18 | `5HP>HP` | stand, `HP`, `after: ["5HP"]`, `hold`, `needsHit: false`, `window: [8, 9]` | `armor: 1`, about 26 frames in all, 1300, about −6 |
| 19 | `LPLK` | unchanged | |
| 20–23 | `41236LP/MP/HP`, `41236PP` | `hcf`, `throw` | startup 5/6/7/4, reach 40/34/28/40, damage 1400/1700/2000/2200 |
| 24–27 | `41236LK/MK/HK`, `41236KK` | `hcf`, `throw` | `launch` ≈ 1.8/2.4/2.8/3.4, `stop` ≈ 22/25/28/24, throw box active from about frame 12 to `stop`, damage 1200/1400/1600/1800, `armor: 1` on HK and KK, long recovery (the stumble) |
| 28 | `236236K` | `qcfx2`, `K`, `super`, `throw`, meter 3000 | invuln through startup, reach 26, damage 3500, knockdown |

- [ ] **Step 1: Write the failing data tests**:
  - `TestFlapsRunningGrabStops`: load the roster, run each running grab (`41236LK…KK`) from 300 units apart (whiff) and assert the thrower's travel equals `launch × stop` within one unit; then from 50 apart (connect) and assert the victim is in `StateThrown` and the thrower in front of them.
  - `TestFlapsHeldHeavyAbsorbsAJab`: Flap holds HP; on frame 12 Relu's `5LP` hits him; Flap's state stays `StateAttack` on `5HP>HP` and his punch then connects.
  - `TestFlapsLateSecondPunchIsTheLariat`: Flap presses `MP` on one frame and `MP|HP` on the next; the move that comes out is `PP`, not `5MP` or `5HP` (tie broken by list order, then `pairLate`).
  - `TestFlapsLariatBeatsAJumpIn`: Relu jumps in from 70 units with `jHP`; Flap presses `PP` on the frame Relu is 30 units above the ground and in front; Relu ends in hitstun or knockdown and Flap takes no damage.
- [ ] **Step 2: Run** → FAIL (moves missing).
- [ ] **Step 3: Write the JSON** per the table, each special with a one-line `_comment`. Display names in `Menu.tsx` (set B): Leg Day Driver (EX PR Attempt), Pre-Workout Rush (EX Double Scoop), Arm Day (EX Pump Cover Off), Rest-Pause, Where Is My Protein?!, with inputs `←↙↓↘→ + P`, `←↙↓↘→ + K`, `P P`, `P P P`, `hold HP`, `↓↘→↓↘→ + K`.
- [ ] **Step 4: Run** `go test ./...`, `python3 tools/sprites.py` (new tags appear as placeholders), `pnpm exec vitest run` → PASS. Tune numbers only as far as the tests need; balance waits for the playtest.
- [ ] **Step 5:** Re-stamp the logs, `tools/determinism.sh` → PASS.
- [ ] **Step 6:** Vault: **D195 — Flap's moveset** (Zangief core, Hugo extras; the four rules of Tasks 2–5 and why each; victims shared per slam type, amending D143), Roster Plan's grappler section, Open Questions Q5/Q7 closed for Flap.
- [ ] **Step 7: Commit** `feat: Flap's moveset`, with gen.py and the PDF.

### Task 8: The AI grabs with a command grab

**Files:** Modify `sim/ai.go` (a plan constant `aiGrab` before `aiPlanCount`, its presses in `aiPress`, its choice in `aiDecide`). Test `sim/ai_test.go`.

**Interfaces:** Produces `aiHasCommandGrab(char int32) bool`: any move with `Throw != 0` and `Motion == MotionHCF`.

- [ ] **Step 1: Write the failing test** `TestAIUsesItsCommandGrab`: with `AIThrowPercent` 100 (`certain(t)` pattern), the fixture (it has the HCF throw, move 16) decides `aiGrab` where it used to decide `aiThrow`; a character without one still decides `aiThrow`. Then run `aiPress(aiGrab, age, facing)` for ages 0–5 through a `GameState` and assert move 16 comes out.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**: presses back, down-back, down, down-forward, forward + LP over ages 0–4 (relative to facing, as `aiFireball` does). `aiDecide` returns `aiGrab` instead of `aiThrow` when `aiHasCommandGrab(p.Char)`. No lariat or reversal plan (spec: only if they fit a plan each; they do not without more code).
- [ ] **Step 4: Run** `go test ./sim -run AI` and the whole gate (`TestAIvsAIDoesNotDegenerate` included) → PASS. Re-stamp `botmatch`.
- [ ] **Step 5: Commit** `feat: the AI grabs with a command grab`, gen.py AI section updated.

### Task 9: Check in the browser and hand over

- [ ] **Step 1:** `pnpm wasm && pnpm build`, run the server, open `?training&boxes&p1=1` in a GPU headless browser and screenshot: the lariat's two boxes, a running grab connecting and whiffing (Flap stops at the `stop` frame), the held 5HP in armour, the super's freeze. Check the character select shows "flap" and Flap's moves on the controls page.
- [ ] **Step 2:** Record the session's inputs as `testdata/flap-playtest.inputs` and commit it.
- [ ] **Step 3:** Hand over to the user for the playtest with the list of starting numbers to tune. Update the session memory (Flap's art note, MEMORY.md line) with what is done and that the clip plan is next.
