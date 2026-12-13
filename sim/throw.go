package sim

// Throws and throw tech (03 Game Design/Movement and Defense.md).

// throwable reports whether the defender can be thrown at all, by any throw; a backdash cannot (D159).
func (s *GameState) throwable(i int) bool {
	p := &s.Players[i]
	return !p.Airborne() && !stunned(p.State) && p.State != StateBackdash
}

// techFrame is the frame on which the defender pressed throw inside the tech window, or -1 for no
// escape.
func (s *GameState) techFrame(defender int, now uint32) int32 {
	mv := throwOf(s.Players[defender].Char)
	if mv == nil {
		return -1
	}
	return s.Players[defender].pressWithin(now, mv.Button, mv.presses(), uint32(balance.ThrowTechFrames))
}

// throwOf is the character's *ordinary* throw.
func throwOf(char int32) *Move {
	c := CharacterAt(char)
	for i := int32(0); i < c.NumMoves; i++ {
		if c.Moves[i].IsThrow() && c.Moves[i].Motion == MotionNone {
			return &c.Moves[i]
		}
	}
	return nil
}

// applyThrow resolves a throw that has connected.
func (s *GameState) applyThrow(attacker, defender int, mv *Move, now uint32) {
	ap, dp := &s.Players[attacker], &s.Players[defender]

	// A command throw cannot be teched, which is the genre's own rule and the whole reason a
	// grappler is frightening.
	if mv.Motion == MotionNone && s.techFrame(defender, now) >= 0 {
		s.tech(attacker, defender)
		return
	}

	// The victim is held where the thrower's hands are, whatever range the throw caught them at
	// (D156); the walls have their say in step 4.
	dp.X = ap.X + ap.forward(mv.ThrowDistance)
	ap.VX = 0 // a running throw stops where it catches
	dp.enter(StateThrown)
	dp.Stun = mv.Hitstun
	dp.Events |= EventThrown
	// A throw ends on the floor if its data says so, which is the whole of what changed when
	// knockdowns arrived.
	if mv.KnocksDown() {
		dp.Down = 1
	}

	// Through the same damage pipeline as everything else, so the scaling order has one
	// implementation (D79).
	dp.ComboStarter = starterScale(mv)
	dp.Combo++
	dp.Counter = CounterNone

	before := dp.Health
	dp.hurt(scaledDamage(mv, dp.ComboStarter, dp.Combo, CounterNone))
	s.Dealt[attacker] += before - dp.Health

	ap.earnSuper(mv, mv.Damage*balance.SuperDealtPercent/100)
	dp.gainSuper(mv.Damage * balance.SuperTakenPercent / 100)

	if mv.Hitstop > s.Hitstop {
		s.Hitstop = mv.Hitstop
	}
	ap.HasHit = 1
}

// tech is the escape: both players slide apart, neither takes damage, and both owe the same
// recovery.
func (s *GameState) tech(attacker, defender int) {
	// The push is a distance. The thrown state bleeds velocity off by KnockbackDecay a frame, so a
	// start of push × (100 − decay)% covers it as a slide (D152).
	v := Fix(int64(FromInt(int(balance.ThrowTechPush))) * int64(100-balance.KnockbackDecay) / 100)

	// Apart along the axis they are actually on, not along either player's facing.
	if s.Players[attacker].X <= s.Players[defender].X {
		v = -v
	}
	for _, i := range [2]int{attacker, defender} {
		p := &s.Players[i]
		p.enter(StateThrown)
		p.Stun = balance.ThrowTechRecovery
		p.VY = 0
	}
	s.Players[attacker].VX = v
	s.Players[defender].VX = -v
}
