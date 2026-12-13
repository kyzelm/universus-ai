package sim

import "testing"

// The rule tests run with the imperfection roll switched off.
func certain(t *testing.T) {
	t.Helper()
	b := testBalance()
	b.AIRandomPercent, b.AIBlockPercent = 0, 100
	LoadBalance(b)
	t.Cleanup(func() { LoadBalance(testBalance()) })
}

// The property the whole design rests on.
func TestAnAIMatchIsReproducible(t *testing.T) {
	play := func() uint32 {
		s := NewStateOf(Setup{AI: true})
		s.Players[0].AI = 1
		for f := 0; f < 2000; f++ {
			s.Advance([2]uint16{0, 0})
		}
		return s.Checksum()
	}
	if a, b := play(), play(); a != b {
		t.Errorf("two identical AI matches ended at %#x and %#x", a, b)
	}
}

// A rollback replays the AI's decisions rather than re-rolling them.
func TestAIDecisionsRollBack(t *testing.T) {
	s := NewStateOf(Setup{AI: true})
	s.Players[0].AI = 1

	for f := 0; f < 300; f++ {
		s.Advance([2]uint16{0, 0})
	}
	saved := s
	for f := 0; f < 60; f++ {
		s.Advance([2]uint16{0, 0})
	}
	want := s.Checksum()

	s = saved
	for f := 0; f < 60; f++ {
		s.Advance([2]uint16{0, 0})
	}
	if got := s.Checksum(); got != want {
		t.Errorf("replayed to %#x, want %#x — an AI decision did not roll back", got, want)
	}
}

// Non-degeneracy, the design note's own bar.
func TestAIvsAIDoesNotDegenerate(t *testing.T) {
	s := NewStateOf(Setup{AI: true})
	s.Players[0].AI = 1

	hits := false
	start := [2]int32{s.Players[0].Health, s.Players[1].Health}
	near, far := false, false

	for f := 0; f < 10000; f++ {
		s.Advance([2]uint16{0, 0})
		if s.Players[0].Health < start[0] || s.Players[1].Health < start[1] {
			hits = true
		}
		// Two fighters that never close and never separate are deadlocked, whatever their health
		// bars say.
		if d := s.aiDistance(0); d <= balance.AICloseRange {
			near = true
		} else if d > balance.AIMidRange {
			far = true
		}
	}

	// Rounds, not the match: a best-of-three of timeouts is longer than this, and it is ending *a
	// round* that says the loop is not stuck.
	if s.Round < 2 && s.Winner == RoundNobody {
		t.Errorf("still on round %d after 10000 frames, wins %v", s.Round, s.Wins)
	}
	// A round decided entirely by the clock with nobody ever landing a hit is two opponents
	// standing still, which is exactly the degenerate case the round check above would not notice.
	if !hits {
		t.Error("neither player took a hit in 10000 frames")
	}
	if !near || !far {
		t.Errorf("the gap never varied: closed %v, opened %v", near, far)
	}
}

// Anti-air is first in the priority list, and it is the rule most worth having.
func TestAIAntiAirsAJumpIn(t *testing.T) {
	certain(t)

	s := NewStateOf(Setup{AI: true})
	s.Players[0].X = FromInt(-20)
	s.Players[1].X = FromInt(20)
	s.Players[0].State = StateAir
	s.Players[0].Y = FromInt(30)
	s.Players[0].StateFrame = 20 // long enough for the AI to have noticed

	if got := aiDecide(&s, 1, &s); got != aiAntiAir {
		t.Errorf("decided plan %d against a jump-in, want the anti-air (%d)", got, aiAntiAir)
	}
}

// The device is the same opponent played from outside the match, and the two properties that make
// it usable as a test opponent are that it repeats and that it leaves no trace.
func TestTheAIDeviceDecidesWithoutTouchingTheMatch(t *testing.T) {
	s := New()
	for f := 0; f < 40; f++ {
		s.Advance([2]uint16{0, 0})
	}

	before := s.Checksum()
	d := NewAIDevice(7)
	var pressed []uint16
	for f := 0; f < 40; f++ {
		pressed = append(pressed, d.Press(&s, 1))
	}
	if got := s.Checksum(); got != before {
		t.Errorf("the state changed under a device: %#x, was %#x", got, before)
	}
	if !pressedSomething(pressed) {
		t.Error("the device pressed nothing at all in 40 frames")
	}

	// Same tier, same seed, same state: the same opponent.
	again := NewAIDevice(7)
	for f, want := range pressed {
		if got := again.Press(&s, 1); got != want {
			t.Fatalf("frame %d: pressed %#b, want %#b", f, got, want)
		}
	}

	// A different seed is a different opponent, or two bots in a harness play the same match twice
	// and half the fuzz is wasted.
	other := NewAIDevice(99)
	same := true
	for _, want := range pressed {
		if other.Press(&s, 1) != want {
			same = false
			break
		}
	}
	if same {
		t.Error("two seeds pressed the same buttons")
	}
}

func pressedSomething(in []uint16) bool {
	for _, v := range in {
		if v != 0 {
			return true
		}
	}
	return false
}

// A low is blocked crouching, or every sweep beats the AI.
func TestAIBlocksALowCrouching(t *testing.T) {
	certain(t)

	s := NewStateOf(Setup{AI: true})
	s.Players[0].X = FromInt(-20)
	s.Players[1].X = FromInt(20)
	c := CharacterAt(s.Players[0].Char)
	s.Players[0].MoveIndex = -1
	for k := int32(0); k < c.NumMoves; k++ {
		if c.Moves[k].Level == LevelLow {
			s.Players[0].MoveIndex = k
			break
		}
	}
	if s.Players[0].MoveIndex < 0 {
		t.Fatal("the test character has no low")
	}
	s.Players[0].State = StateAttack
	s.Players[0].StateFrame = 0 // seen, with the reaction switched off
	b := balance
	b.AIReaction = 0
	LoadBalance(b)

	if got := aiDecide(&s, 1, &s); got != aiBlockLow {
		t.Errorf("decided plan %d against a low, want the crouching block (%d)", got, aiBlockLow)
	}
}

// A fireball's second stage is thrown as soon as its window opens.
func TestAIFollowsItsFireball(t *testing.T) {
	certain(t)
	f := withSecondStage(t)

	s := fireballRecovery(t)
	if got := aiDecide(&s, 0, &s); got != aiShoot {
		t.Fatalf("decided plan %d with the second stage open, want %d", got, aiShoot)
	}
	s.Advance([2]uint16{aiPress(aiShoot, 0, s.Players[0].Facing), 0})
	if got := s.Players[0].MoveIndex; got != f {
		t.Errorf("the plan's input gave move %d, want the second stage %d", got, f)
	}
}

// The escape is an invincible EX on a quarter-circle back, taken only when it is paid for.
func TestAIEscapesWithWhatIsInvincible(t *testing.T) {
	certain(t)
	b := BalanceOf()
	b.AIReversalPercent = 100
	LoadBalance(b)
	c := char()
	saved := *c
	t.Cleanup(func() { *c = saved })

	ex := c.NumMoves
	c.Moves[ex] = c.Moves[17]
	c.Moves[ex].Motion, c.Moves[ex].Button, c.Moves[ex].Need = MotionQCB, InLP|InMP|InHP, 2
	c.Moves[ex].Meter = 400
	c.NumMoves++

	decide := func(super int32) int32 {
		s := facing(60)
		s.Players[1].State, s.Players[1].Stun, s.Players[1].Super = StateBlockstun, 10, super
		return aiDecide(&s, 1, &s)
	}
	if got := decide(400); got != aiEscape {
		t.Errorf("plan %d with the meter for the EX, want %d", got, aiEscape)
	}
	if got := decide(399); got == aiEscape {
		t.Error("escaped a point short of the EX")
	}

	s := New()
	s.Players[0].Super = 400
	for age := range int32(3) {
		s.Advance([2]uint16{aiPress(aiEscape, age, 1), 0})
	}
	if got := s.Players[0].MoveIndex; got != ex {
		t.Errorf("the plan's input gave move %d, want the EX %d", got, ex)
	}

	c.Moves[ex].InvulnEnd = 0
	if got := decide(400); got == aiEscape {
		t.Error("escaped with nothing invincible")
	}
}

// A character with a half-circle grab grabs with it where another would throw.
func TestAIUsesItsCommandGrab(t *testing.T) {
	certain(t)
	b := BalanceOf()
	b.AIThrowPercent = 100
	LoadBalance(b)
	c := char()
	saved := *c
	t.Cleanup(func() { *c = saved })
	// The fixture's grab moves to LP, the AI's button, and its LP fireball, which a half-circle also completes, out of the way.
	c.Moves[16].Button, c.Moves[2].Button = InLP, InHK

	decide := func() int32 {
		s := facing(30)
		s.Players[0].State, s.Players[0].Stun = StateBlockstun, 2
		return aiDecide(&s, 1, &s)
	}
	if got := decide(); got != aiGrab {
		t.Errorf("plan %d with a command grab, want aiGrab %d", got, aiGrab)
	}

	c.Moves[16].Motion = MotionNone
	if got := decide(); got != aiThrow {
		t.Errorf("plan %d without a command grab, want aiThrow %d", got, aiThrow)
	}
}

// At the shipped cadence of 4 frames, the five-frame half-circle still finishes and the grab comes out.
func TestAIGrabSurvivesTheDecisionCadence(t *testing.T) {
	certain(t)
	b := BalanceOf()
	b.AIThrowPercent, b.AIDecisionFrames = 100, 4
	LoadBalance(b)
	c := char()
	saved := *c
	t.Cleanup(func() { *c = saved })
	c.Moves[16].Button, c.Moves[2].Button = InLP, InHK

	s := facing(30)
	for s.Frame%4 != 0 {
		s.Advance([2]uint16{0, 0})
	}
	plan := int32(aiNeutral)
	for range 8 {
		s.Players[0].State, s.Players[0].Stun = StateBlockstun, 2
		in := aiStep(&s, 1, &plan, &s)
		s.Advance([2]uint16{0, in})
	}
	if got := s.Players[1].MoveIndex; got != 16 || s.Players[1].State != StateAttack {
		t.Errorf("AI seat is in move %d state %d, want the command grab 16", got, s.Players[1].State)
	}
}
