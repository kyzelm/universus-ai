package sim

// MaxThrowHits is how many times one throw can hit the floor with its victim.
const MaxThrowHits = 4

// throwBackOff is how far a throw too near a wall moves away from it each frame.
const throwBackOff = 3 * One

// DownSlammed is PlayerState.Down for a victim a throw has already put on the floor.
const DownSlammed int32 = 2

// Throws and throw tech (03 Game Design/Movement and Defense.md).

// throwable reports whether the defender can be thrown at all, by any throw; a backdash cannot (D159),
// nor a player only just out of a stun (D224).
func (s *GameState) throwable(i int) bool {
	p := &s.Players[i]
	return !p.Airborne() && !stunned(p.State) && p.State != StateBackdash && p.ThrowSafe == 0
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

	ap.StateFrame = mv.Startup // plays the same throw from here, however late it caught (D211)
	ap.HasHit = 1
	dp.enter(StateThrown)
	dp.Stun = mv.Hitstun + mv.ThrowTime
	dp.Events |= EventThrown
	dp.Counter = CounterNone
	// A throw ends on the floor if its data says so, which is the whole of what changed when
	// knockdowns arrived.
	if mv.KnocksDown() {
		dp.Down = 1
	}
	s.carry(attacker, defender)
	if mv.ThrowHits[0] == 0 {
		s.throwDamage(attacker, defender, mv, 0, 1)
	}

	ap.earnSuper(mv, mv.Damage*balance.SuperDealtPercent/100)
	dp.gainSuper(mv.Damage * balance.SuperTakenPercent / 100)

	if mv.Hitstop > s.Hitstop {
		s.Hitstop = mv.Hitstop
	}
}

// holding is the throw player i has caught the other in, or nil.
func (s *GameState) holding(i int) *Move {
	mv := s.Players[i].move()
	if mv == nil || !mv.IsThrow() || s.Players[i].HasHit == 0 || s.Players[1-i].State != StateThrown {
		return nil
	}
	return mv
}

// carry holds a thrown victim where the thrower's hands are, whatever range the throw caught them at (D156); the
// walls have their say in step 4.
func (s *GameState) carry(attacker, defender int) {
	mv := s.holding(attacker)
	if mv == nil {
		return
	}
	ap := &s.Players[attacker]
	x := ap.X + ap.forward(mv.ThrowDistance)
	// How far the pair is past where the throw still fits: in front, the victim lying down clear of the wall, where the
	// screen ends (D215); behind, the thrower's hop back (D216).
	front, back := Fix(0), Fix(0)
	if mv.ThrowTime > 0 {
		front = max(ap.forward(x)-(balance.StageHalfWidth-balance.ThrowWallRoom), 0)
	}
	if mv.KnocksDown() {
		room := CharacterAt(ap.Char).BackdashDistance + s.Pushbox(attacker).W/2
		back = max(room-balance.StageHalfWidth-ap.forward(ap.X), 0)
	}
	if front > 0 {
		ap.VX = 0
	}
	over := ap.forward(min(max(front-back, -throwBackOff), throwBackOff))
	ap.X -= over
	x -= over
	s.Players[defender].X = x
}

// moveLength is how many frames the player's move lasts. A throw that puts its victim on the floor ends in a hop
// back, timed to leave the thrower free ThrowAdvantage frames before the victim is up (D216).
func (p *PlayerState) moveLength(mv *Move) int32 {
	switch {
	case !mv.IsThrow() || p.HasHit == 0:
		return mv.Total()
	case mv.KnocksDown():
		return mv.Startup + mv.Hitstun + mv.ThrowTime + balance.KnockdownFrames - balance.ThrowAdvantage -
			CharacterAt(p.Char).BackdashFrames - 2
	}
	return mv.Total() + mv.ThrowTime
}

// slam lands the throw's hit that falls on this frame, if any (D213).
func (s *GameState) slam(attacker, defender int) {
	mv := s.holding(attacker)
	if mv == nil {
		return
	}
	hits := int32(0)
	for hits < MaxThrowHits && mv.ThrowHits[hits] > 0 {
		hits++
	}
	for n := range hits {
		if s.Players[attacker].StateFrame != mv.Startup+mv.ThrowHits[n] {
			continue
		}
		s.throwDamage(attacker, defender, mv, n, hits)
		dp := &s.Players[defender]
		dp.Events |= EventSlam
		if dp.Down != 0 {
			dp.Down = DownSlammed
		}
		// Only the last slam stops the match for the move's full hitstop.
		s.Hitstop = mv.Hitstop
		if n < hits-1 {
			s.Hitstop /= 2
		}
	}
}

// throwDamage deals hit n of a throw's hits, through the same pipeline as everything else so the scaling order
// has one implementation (D79). The last one takes the rounding, and only it can kill.
func (s *GameState) throwDamage(attacker, defender int, mv *Move, n, hits int32) {
	dp := &s.Players[defender]
	total := scaledDamage(mv, starterScale(mv), 1, CounterNone)
	d := min(total/hits, dp.Health-1)
	if n == hits-1 {
		d = total - total/hits*(hits-1)
	}
	before := dp.Health
	dp.hurt(d)
	s.Dealt[attacker] += before - dp.Health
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
