package sim

import "testing"

// The fixture's throw and its buttons.
const (
	throwIndex = int32(10)
	throwInput = InLP | InLK
)

// away is what player 1 holds to block.
const away = InRight

// throwUntil starts player 0's throw and advances until stop says to halt or the move is over,
// giving player 1 defenderIn every frame.
func throwUntil(t *testing.T, gap int, defenderIn uint16, stop func(s *GameState) bool) GameState {
	t.Helper()

	s := facing(gap)
	s.Advance([2]uint16{throwInput, defenderIn})
	if s.Players[0].MoveIndex != throwIndex {
		t.Fatalf("LP+LK gave move %d, want the throw %d", s.Players[0].MoveIndex, throwIndex)
	}

	for range char().Moves[throwIndex].Total() {
		if stop(&s) {
			break
		}
		s.Advance([2]uint16{0, defenderIn})
	}
	return s
}

// resolved stops once the throw has connected one way or the other, or run out.
func resolved(s *GameState) bool {
	return s.Players[1].State == StateThrown || s.Players[0].State != StateAttack
}

// Two buttons, and both of them.
func TestThrowNeedsBothButtons(t *testing.T) {
	jab := New()
	jab.Advance([2]uint16{InLP, 0})
	if got := jab.Players[0].MoveIndex; got != 0 {
		t.Errorf("LP alone gave move %d, want the jab", got)
	}

	both := New()
	both.Advance([2]uint16{throwInput, 0})
	if got := both.Players[0].MoveIndex; got != throwIndex {
		t.Errorf("LP+LK gave move %d, want the throw", got)
	}
}

// A throw beats blocking.
func TestAThrowBeatsBlocking(t *testing.T) {
	s := throwUntil(t, 30, away, resolved)

	dp := &s.Players[1]
	if dp.State == StateBlockstun {
		t.Fatal("the throw produced blockstun, which is a throw that can be blocked")
	}
	if dp.State != StateThrown {
		t.Fatalf("state %d, want thrown", dp.State)
	}
	if dp.Health >= CharacterAt(dp.Char).Health {
		t.Errorf("health %d unchanged: the throw dealt nothing", dp.Health)
	}
	if s.Players[0].HasHit == 0 {
		t.Error("the throw did not mark its own connect")
	}
}

// A throw holds its victim at its own distance, from point blank and from the edge of its range.
func TestAThrowHoldsTheVictimAtItsDistance(t *testing.T) {
	want := char().Moves[throwIndex].ThrowDistance
	for _, gap := range []int{26, 44} {
		s := throwUntil(t, gap, 0, resolved)
		if s.Players[1].State != StateThrown {
			t.Fatalf("from %d: state %d, want thrown", gap, s.Players[1].State)
		}
		if got := s.Players[1].X - s.Players[0].X; got != want {
			t.Errorf("from %d apart the victim is held %d away, want %d", gap, got, want)
		}
	}
}

// …and loses to jumping, which is what makes the pre-jump frames being grounded a rule rather than
// an animation detail.
func TestAThrowMissesTheAirborneAndCatchesPreJump(t *testing.T) {
	airborne := facing(30)
	hold(&airborne, int(char().PreJumpFrames)+1, InUp)
	if !airborne.Players[0].Airborne() {
		t.Fatal("setup: player 0 never left the ground")
	}
	// Player 1 throws at someone already in the air.
	airborne.Advance([2]uint16{0, throwInput})
	for range char().Moves[throwIndex].Total() {
		airborne.Advance([2]uint16{0, 0})
		if airborne.Players[0].State == StateThrown {
			t.Fatal("an airborne player was thrown")
		}
	}

	// The jump attempt: the up press lands late enough that the throw's active frames arrive while
	// the defender is still in pre-jump, which is grounded.
	mv := &char().Moves[throwIndex]
	early := facing(30)
	early.Advance([2]uint16{throwInput, 0})

	var inPreJump bool
	for early.Players[0].State == StateAttack {
		in := uint16(0)
		if early.Players[0].StateFrame == mv.Startup-2 {
			in = InUp
		}
		early.Advance([2]uint16{0, in})
		inPreJump = inPreJump || early.Players[1].State == StatePreJump
		if early.Players[1].State == StateThrown {
			break
		}
	}

	if !inPreJump {
		t.Fatal("setup: the defender was never in pre-jump while the throw was active")
	}
	if early.Players[1].State != StateThrown {
		t.Errorf("state %d out of pre-jump, want thrown: throws must beat jump attempts",
			early.Players[1].State)
	}
}

// The tech: press throw as it lands and nobody is thrown.
func TestATechEscapesTheThrow(t *testing.T) {
	mv := &char().Moves[throwIndex]
	full := char().Health

	s := facing(30)
	gap := s.Players[1].X - s.Players[0].X
	s.Advance([2]uint16{throwInput, 0})

	// The defender's own throw press, two frames before the throw connects.
	for s.Players[1].State != StateThrown && s.Players[0].State == StateAttack {
		in := uint16(0)
		if s.Players[0].StateFrame == mv.Startup-2 {
			in = throwInput
		}
		s.Advance([2]uint16{0, in})
	}

	if s.Players[1].Health != full {
		t.Errorf("health %d after a tech, want %d: a teched throw deals no damage",
			s.Players[1].Health, full)
	}
	for i, p := range s.Players {
		if p.State != StateThrown {
			t.Errorf("player %d is in state %d, want both in the tech recovery", i, p.State)
		}
	}
	if a, b := s.Players[0].Stun, s.Players[1].Stun; a != b {
		t.Errorf("recovery %d against %d: a tech leaves neither player at an advantage", a, b)
	}
	// They slide apart over the recovery rather than jumping on the tech frame (D152).
	push := FromInt(int(balance.ThrowTechPush))
	moving := 0
	for s.Players[0].State == StateThrown {
		before := s.Players[1].X - s.Players[0].X
		s.Advance([2]uint16{0, 0})
		if s.Players[1].X-s.Players[0].X != before {
			moving++
		}
	}
	if moving < 3 {
		t.Errorf("the gap grew on %d frames: a tech is a slide, not a jump", moving)
	}
	if now := s.Players[1].X - s.Players[0].X; now < gap+push {
		t.Errorf("the players are %d apart, were %d: a tech pushes them apart", now, gap)
	}
}

// The command throw: one button and a half-circle, and it is the fixture's move 16.
const (
	commandThrowIndex = int32(16)
	commandThrowInput = InHP
)

// hcb walks player 1 through → ↘ ↓ ↙ ← and then presses the button, one frame each.
func hcb(s *GameState, button uint16) {
	for _, in := range []uint16{InRight, InRight | InDown, InDown, InDown | InLeft, InLeft} {
		s.Advance([2]uint16{in, 0})
	}
	s.Advance([2]uint16{InLeft | button, 0})
}

// A command throw cannot be teched.
func TestACommandThrowCannotBeTeched(t *testing.T) {
	full := char().Health

	s := facing(30)
	hcb(&s, commandThrowInput)
	if s.Players[0].MoveIndex != commandThrowIndex {
		t.Fatalf("the command throw did not come out")
	}

	mv := &char().Moves[commandThrowIndex]
	for s.Players[1].State != StateThrown && s.Players[0].State == StateAttack {
		in := uint16(0)
		if s.Players[0].StateFrame == mv.Startup-2 {
			in = throwInput
		}
		s.Advance([2]uint16{0, in})
	}

	if s.Players[1].State != StateThrown {
		t.Fatal("the command throw never connected")
	}
	if s.Players[1].Health >= full {
		t.Error("the defender took no damage: the command throw was teched")
	}
	if s.Players[0].State == StateThrown {
		t.Error("the attacker is in the tech recovery: the command throw was teched")
	}
}

// A backdash cannot be thrown, by any throw, for the whole of it.
func TestABackdashIsNotThrowable(t *testing.T) {
	s := facing(30)
	for _, in := range []uint16{away, 0, away} {
		s.Advance([2]uint16{0, in})
	}
	if s.Players[1].State != StateBackdash {
		t.Fatalf("setup: state %d, want backdash", s.Players[1].State)
	}
	for s.Players[1].State == StateBackdash {
		if s.throwable(1) {
			t.Fatalf("frame %d of the backdash is throwable", s.Players[1].StateFrame)
		}
		s.Advance([2]uint16{0, 0})
	}
}

// A backdash travels its own distance, not the forward dash's.
func TestABackdashTravelsBackdashDistance(t *testing.T) {
	s := facing(30)
	s.Advance([2]uint16{0, away})
	s.Advance([2]uint16{0, 0})
	x := s.Players[1].X
	s.Advance([2]uint16{0, away})
	for s.Players[1].State == StateBackdash {
		s.Advance([2]uint16{0, 0})
	}
	if got := s.Players[1].X - x; got != char().BackdashDistance {
		t.Fatalf("backdash moved %d, want %d (16.16)", got, char().BackdashDistance)
	}
}

// A running throw stops its thrower where it catches the victim, in open space and at the wall.
func TestAConnectingThrowStopsItsThrower(t *testing.T) {
	c := char()
	saved := *c
	t.Cleanup(func() { *c = saved })
	c.Moves[commandThrowIndex].LaunchVX = FromInt(3)
	c.Moves[commandThrowIndex].Active = 12

	for _, atWall := range []bool{false, true} {
		s := facing(75)
		if atWall {
			s.Players[1].X = balance.StageHalfWidth
			s.Players[0].X = s.Players[1].X - FromInt(75)
		}
		hcb(&s, commandThrowInput)
		for s.Players[1].State != StateThrown && s.Players[0].State == StateAttack {
			s.Advance([2]uint16{0, 0})
		}
		if s.Players[1].State != StateThrown {
			t.Fatalf("wall %v: the running throw never connected", atWall)
		}
		// However late in the run it caught, the rest of the throw is the same length (D211).
		if got, want := s.Players[0].StateFrame, c.Moves[commandThrowIndex].Startup; got != want {
			t.Errorf("wall %v: thrower on frame %d after the connect, want %d", atWall, got, want)
		}
		x := s.Players[0].X
		for s.Players[1].State == StateThrown {
			s.Advance([2]uint16{0, 0})
		}
		if s.Players[0].X != x {
			t.Errorf("wall %v: thrower slid from %d to %d after the connect", atWall, x, s.Players[0].X)
		}
		if s.Players[0].X >= s.Players[1].X {
			t.Errorf("wall %v: thrower at %d is not in front of the victim at %d", atWall, s.Players[0].X, s.Players[1].X)
		}
	}
}

// slamThrow gives the fixture's command throw two slams and a long hold, and returns player 1 caught in it.
func slamThrow(t *testing.T) (GameState, *Move) {
	t.Helper()
	mv := &char().Moves[commandThrowIndex]
	old := *mv
	t.Cleanup(func() { *mv = old })
	// Longer than its hold, as every throw in the roster is.
	mv.Recovery, mv.ThrowTime, mv.ThrowHits = 50, 30, [MaxThrowHits]int32{20, 50}

	s := facing(30)
	hcb(&s, commandThrowInput)
	for s.Players[1].State != StateThrown {
		s.Advance([2]uint16{0, 0})
	}
	return s, mv
}

// Each slam takes its share on its own frame, the whole is what one hit would deal, and the advantage is the
// throw's own.
func TestASlamDealsItsDamageOnTheFloor(t *testing.T) {
	s, mv := slamThrow(t)
	full, timer := s.Players[1].Health, s.Timer
	slams := 0
	for s.Players[1].State == StateThrown {
		before := s.Players[1].Health
		s.Advance([2]uint16{0, 0})
		if s.Players[1].Health != before {
			if at := s.Players[0].StateFrame - mv.Startup; at != mv.ThrowHits[slams] {
				t.Errorf("slam %d landed on frame %d, want %d", slams, at, mv.ThrowHits[slams])
			}
			if s.Players[1].Events&EventSlam == 0 {
				t.Errorf("slam %d raised no event", slams)
			}
			slams++
		}
		if s.Players[1].State == StateThrown && s.Timer != timer {
			t.Fatal("the clock ran while the throw was being played")
		}
	}
	if slams != 2 {
		t.Fatalf("%d slams, want 2", slams)
	}
	if got, want := full-s.Players[1].Health, scaledDamage(mv, starterScale(mv), 1, CounterNone); got != want {
		t.Errorf("dealt %d, want %d", got, want)
	}
	if s.Players[1].Events&EventKnockdown != 0 {
		t.Error("a slammed victim raised a second knockdown")
	}
	if got, want := s.Players[0].StateFrame, mv.Startup+mv.Hitstun+mv.ThrowTime; s.Players[0].State == StateAttack && got != want {
		t.Errorf("the thrower is on frame %d as the victim is let go, want %d", got, want)
	}
}

// Only the last slam kills, so a round never ends with the victim in the air.
func TestOnlyTheLastSlamKills(t *testing.T) {
	s, mv := slamThrow(t)
	s.Players[1].Health = 10
	for s.Phase == PhaseFight {
		s.Advance([2]uint16{0, 0})
		if s.Players[1].State != StateThrown {
			t.Fatal("the victim got away alive")
		}
	}
	if got := s.Players[0].StateFrame - mv.Startup; got != mv.ThrowHits[1] {
		t.Errorf("the kill came on frame %d, want %d", got, mv.ThrowHits[1])
	}
}

// Nothing hits a thrower who is holding somebody.
func TestAHoldingThrowerCannotBeHit(t *testing.T) {
	s, _ := slamThrow(t)
	var out [MaxBoxes]Box
	if n := s.Hurtboxes(0, &out); n != 0 {
		t.Errorf("%d hurtboxes on a thrower mid-slam", n)
	}
}

// A running throw keeps running to its first slam with the victim held at its distance, and stops there.
func TestARunningThrowCarriesItsVictimToTheSlam(t *testing.T) {
	s, mv := slamThrow(t)
	s.Players[0].VX = FromInt(2)
	from := s.Players[0].X
	for s.Players[1].State == StateThrown {
		if got := s.Players[1].X - s.Players[0].X; got != mv.ThrowDistance {
			t.Fatalf("frame %d: the victim is %d away, want %d", s.Players[0].StateFrame, got, mv.ThrowDistance)
		}
		s.Advance([2]uint16{0, 0})
	}
	if got, want := s.Players[0].X-from, FromInt(2)*Fix(mv.ThrowHits[0]); got != want {
		t.Errorf("carried %d, want %d", got, want)
	}
}

// At either wall a slam backs off it, and the two stay as far apart as the throw holds them.
func TestASlamIsPlayedClearOfTheWall(t *testing.T) {
	for _, side := range []Fix{1, -1} {
		s, mv := slamThrow(t)
		s.Players[0].Facing = int32(side)
		s.Players[0].X = side * (balance.StageHalfWidth - FromInt(45))
		s.Players[1].X = s.Players[0].X + side*mv.ThrowDistance
		s.Players[0].VX = side * FromInt(3)
		s.centreCamera()
		for s.Players[0].StateFrame < mv.Startup+mv.ThrowHits[0] {
			s.Advance([2]uint16{0, 0})
			if got := side * (s.Players[1].X - s.Players[0].X); got != mv.ThrowDistance {
				t.Fatalf("side %d: the victim is %d away, want %d", side, got, mv.ThrowDistance)
			}
		}
		if got, want := side*s.Players[1].X, balance.StageHalfWidth-balance.ThrowWallRoom; got != want {
			t.Errorf("side %d: slammed at %d, want %d", side, got, want)
		}
	}
}

// After any throw the thrower hops back a backdash and is free ThrowAdvantage frames early, in the open and with
// either fighter against a wall, from either seat.
func TestAThrowLeavesSpace(t *testing.T) {
	wall := balance.StageHalfWidth - FromInt(15)
	for _, c := range []struct {
		name    string
		thrower int
		x, dir  Fix
	}{
		{"open, seat 1", 0, 0, 1},
		{"open, seat 2", 1, 0, -1},
		{"victim at the right wall", 0, wall - FromInt(30), 1},
		{"victim at the left wall", 0, FromInt(30) - wall, -1},
		{"thrower at the left wall", 0, -wall, 1},
		{"thrower at the right wall", 1, wall, -1},
	} {
		s, mv := slamThrow(t)
		a, d := c.thrower, 1-c.thrower
		if a == 1 {
			s.Players[0], s.Players[1] = s.Players[1], s.Players[0]
		}
		s.Players[a].Facing, s.Players[d].Facing = int32(c.dir), -int32(c.dir)
		s.Players[a].X, s.Players[d].X = c.x, c.x+c.dir*mv.ThrowDistance
		s.centreCamera()

		free, up := 0, 0
		for n := 1; up == 0 && n < 400; n++ {
			s.Advance([2]uint16{0, 0})
			if free == 0 && s.Players[a].State == StateIdle {
				free = n
			}
			if s.Players[d].State == StateIdle {
				up = n
			}
		}
		if got := up - free; got != int(balance.ThrowAdvantage) {
			t.Errorf("%s: the thrower is free %d frames early, want %d", c.name, got, balance.ThrowAdvantage)
		}
		got, want := c.dir*(s.Players[d].X-s.Players[a].X), mv.ThrowDistance+char().BackdashDistance
		if got < want-One || got > want+One {
			t.Errorf("%s: they end %d apart, want %d", c.name, got>>FracBits, want>>FracBits)
		}
	}
}

// A pair held closer than their pushboxes allow is not pushed apart: the thrower stays where he threw.
func TestAHeldVictimDoesNotPushTheThrower(t *testing.T) {
	box := char().Pushbox
	t.Cleanup(func() { char().Pushbox = box })
	s, mv := slamThrow(t)
	char().Pushbox = Box{X: -mv.ThrowDistance, W: 2 * mv.ThrowDistance, H: box.H}
	x := s.Players[0].X
	for s.Players[1].State == StateThrown {
		s.Advance([2]uint16{0, 0})
		if s.Players[1].State == StateThrown && s.Players[0].X != x {
			t.Fatalf("the thrower was pushed from %d to %d", x, s.Players[0].X)
		}
	}
}

// A player just out of a stun cannot be thrown for ThrowSafeFrames, the frame the stun ends included (D224).
func TestThrowSafeAfterAStun(t *testing.T) {
	for _, state := range []int32{StateHitstun, StateBlockstun, StateKnockdown} {
		s := facing(30)
		dp := &s.Players[1]
		dp.State, dp.Stun = state, 3
		safe := int32(0)
		for range 40 {
			s.Advance([2]uint16{})
			if stunned(dp.State) {
				if s.throwable(1) {
					t.Fatalf("state %d can be thrown while it lasts", state)
				}
				continue
			}
			if s.throwable(1) {
				break
			}
			safe++
		}
		if safe != balance.ThrowSafeFrames {
			t.Errorf("after state %d: safe from throws for %d frames, want %d", state, safe, balance.ThrowSafeFrames)
		}
	}
}
