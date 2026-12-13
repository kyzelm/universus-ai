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

// hcf walks player 1 through ← ↙ ↓ ↘ → and then presses the button, one frame each.
func hcf(s *GameState, button uint16) {
	for _, in := range []uint16{InLeft, InLeft | InDown, InDown, InDown | InRight, InRight} {
		s.Advance([2]uint16{in, 0})
	}
	s.Advance([2]uint16{InRight | button, 0})
}

// A command throw cannot be teched.
func TestACommandThrowCannotBeTeched(t *testing.T) {
	full := char().Health

	s := facing(30)
	hcf(&s, commandThrowInput)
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
		s := facing(60)
		if atWall {
			s.Players[1].X = balance.StageHalfWidth
			s.Players[0].X = s.Players[1].X - FromInt(60)
		}
		hcf(&s, commandThrowInput)
		for s.Players[1].State != StateThrown && s.Players[0].State == StateAttack {
			s.Advance([2]uint16{0, 0})
		}
		if s.Players[1].State != StateThrown {
			t.Fatalf("wall %v: the running throw never connected", atWall)
		}
		if s.Players[0].VX != 0 {
			t.Errorf("wall %v: thrower VX = %d after the connect, want 0", atWall, s.Players[0].VX)
		}
		x := s.Players[0].X
		for s.Players[0].State == StateAttack {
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
