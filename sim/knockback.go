package sim

// Knockback: what a hit does to the defender's *position*, and the juggle system that grows out of
// it (03 Game Design/Movement and Defense.md, 03 Game Design/Damage and Combo Scaling.md).

// Knockback is the velocity the move's given hit, counted from 1, gives the defender.
func (m *Move) Knockback(hit int32, blocked bool) (Fix, Fix) {
	switch {
	case blocked && m.BlockPush != 0:
		return m.BlockPush, 0
	case blocked:
		return balance.KnockbackBlock, 0
	case m.NumKnockbacks == 0:
		return balance.KnockbackHit, 0
	}
	k := m.Knockbacks[min(hit, m.NumKnockbacks)-1]
	return k[0], k[1]
}

// JuggleLimitOf is the juggle count at which the move stops connecting, the balance default
// standing in for the moves that do not name one.
func (m *Move) JuggleLimitOf() int32 {
	if m.JuggleLimit != 0 {
		return m.JuggleLimit
	}
	return balance.JuggleLimit
}

// applyKnockback pushes the defender away from the attacker and turns it to face them: a reaction
// faces whatever caused it, even for a defender in the air or in stun, who cannot turn itself (D158).
// ponytail: the attacker is not pushed back except by the corner rule.
func (s *GameState) applyKnockback(attacker, defender int, mv *Move, hit int32, blocked bool) {
	ap, dp := &s.Players[attacker], &s.Players[defender]

	vx, vy := mv.Knockback(hit, blocked)
	// A flat hit before a launching one still holds up a defender who is already in the air.
	if !blocked && vy == 0 && hit < mv.NumKnockbacks && dp.Airborne() {
		vy = mv.Knockbacks[mv.NumKnockbacks-1][1]
	}
	dp.Facing = -1
	if dp.X < ap.X || (dp.X == ap.X && ap.Facing < 0) {
		vx = -vx
		dp.Facing = 1
	}
	dp.VX, dp.VY = vx, vy
}

// pushedIntoWall reports a defender whose own pushback drove them into the wall that correction d
// is bringing them back out of.
func pushedIntoWall(p *PlayerState, d Fix) bool {
	if !stunned(p.State) {
		return false
	}
	return (p.VX > 0 && d < 0) || (p.VX < 0 && d > 0)
}

// juggled reports a move that must refuse to connect.
func (s *GameState) juggled(defender int, mv *Move) bool {
	if mv == nil {
		return false
	}
	p := &s.Players[defender]
	return p.Airborne() && p.Juggle >= mv.JuggleLimitOf()
}

// gravity is the fall this player takes this frame.
func (p *PlayerState) gravity() Fix {
	g := CharacterAt(p.Char).Gravity
	if p.Juggle == 0 {
		return g
	}
	return g + Fix(int64(g)*int64(p.Juggle*balance.JuggleGravityPercent)/100)
}
