package sim

// The scripted opponent (03 Game Design/AI Opponent.md).

// The plans. A decision picks one and it runs until the next decision, which is what keeps the AI
// from re-deciding sixty times a second — a human cannot, and an opponent that does reads as a
// machine.
const (
	aiNeutral int32 = iota
	aiApproach
	aiRetreat
	aiBlock
	aiBlockLow // crouching, against a low
	aiJab
	aiPunish
	aiSweep
	aiDP
	aiFireball
	aiThrow
	aiJump

	// The plan for a character that does not own the Shoto's answers.
	aiAntiAir // the anti-air normal, for a character with no invincible reversal

	aiShoot // the second stage of its own fireball
	aiEXDP  // the dragon punch on two punches

	aiPlanCount
)

// aiRandom is where a decision's rolls come from.
type aiRandom interface {
	RandN(n uint32) uint32
}

// AIDevice plays a seat from outside the simulation.
type AIDevice struct {
	plan int32
	rng  uint32
}

// NewAIDevice returns a device with its own seed.
func NewAIDevice(seed uint32) *AIDevice {
	if seed == 0 {
		seed = 1
	}
	return &AIDevice{rng: seed}
}

// RandN is the device's own generator, advanced even for n == 0.
func (d *AIDevice) RandN(n uint32) uint32 {
	d.rng = xorshift(d.rng)
	return scale(d.rng, n)
}

// Press is one frame of input for a seat, decided from the state as it stands.
func (d *AIDevice) Press(s *GameState, seat int) uint16 {
	if seat < 0 || seat > 1 {
		return 0
	}
	return aiStep(s, seat, &d.plan, d)
}

// aiInput is the bitfield the AI seat presses this frame, with its plan kept in the state.
func (s *GameState) aiInput(i int) uint16 { return aiStep(s, i, &s.Players[i].AIPlan, s) }

// aiStep re-plans on a fixed cadence off the frame number rather than a countdown in state.
func aiStep(s *GameState, i int, plan *int32, r aiRandom) uint16 {
	every := balance.AIDecisionFrames
	if every <= 0 {
		return 0 // an unloaded balance is a still opponent, not a random one
	}
	elapsed := int32(s.Frame % uint32(every))
	if elapsed == 0 {
		*plan = aiDecide(s, i, r)
	}
	return aiPress(*plan, elapsed, s.Players[i].Facing)
}

// aiPress turns a plan and its age into buttons.
func aiPress(plan, age int32, facing int32) uint16 {
	fwd, back := InRight, InLeft
	if facing < 0 {
		fwd, back = InLeft, InRight
	}

	switch plan {
	case aiApproach:
		return fwd
	case aiRetreat, aiBlock:
		// Blocking *is* holding away, so the plan that blocks and the plan that backs off are the
		// same input.
		return back
	case aiBlockLow:
		return back | InDown
	case aiJab:
		return press(age, InLP)
	case aiPunish:
		return press(age, InHP)
	case aiSweep:
		return press(age, InDown|InHK)
	case aiThrow:
		return press(age, InLP|InLK)
	case aiAntiAir:
		// Crouching heavy punch: a hitbox rather than an invincible move, which is the trade a
		// character without a reversal makes everywhere else too.
		return press(age, InDown|InHP)
	case aiJump:
		// Pressed, not held: holding up would jump again on every landing, which is a plan nobody
		// chose.
		return press(age, InUp)
	case aiShoot:
		return press(age, fwd|InLP)
	case aiDP, aiEXDP:
		// The shortcut motion, → ↓ →, and deliberately not the real → ↓ ↘.
		switch age {
		case 0:
			return fwd
		case 1:
			return InDown
		case 2:
			if plan == aiEXDP {
				return fwd | InLP | InMP
			}
			return fwd | InLP
		}
	case aiFireball:
		switch age {
		case 0:
			return InDown
		case 1:
			return InDown | fwd
		case 2:
			return fwd | InLP
		}
	}
	return 0
}

// press is one frame of a button and then nothing.
func press(age int32, bits uint16) uint16 {
	if age == 0 {
		return bits
	}
	return 0
}

// aiDecide is the rule list, in priority order, first match wins.
func aiDecide(s *GameState, i int, r aiRandom) int32 {
	p, o := &s.Players[i], &s.Players[1-i]
	dist := s.aiDistance(i)
	react := balance.AIReaction

	// Deliberate imperfection, first and on purpose.
	if aiRoll(r, balance.AIRandomPercent) {
		return int32(r.RandN(uint32(aiPlanCount)))
	}

	switch {
	// Its own fireball's second stage, the moment it opens.
	case aiCanShoot(p):
		return aiShoot

	// Anti-air. The window is generous on purpose: a dragon punch that comes out late loses to the
	// jump-in it was meant to beat, and that is the mistake a human makes too.
	case o.Airborne() && dist <= balance.AIAntiAirRange && aiSeen(o, react):
		if aiHasMotion(p.Char, MotionDP) {
			return aiDP
		}
		return aiAntiAir

	// Punish. A move in its recovery cannot block, and the AI's heaviest button is the answer.
	// ponytail: one button, not a combo.
	case aiRecovering(o) && dist <= balance.AICloseRange && aiSeen(o, react):
		return aiPunish

	// Block what is coming, most of the time.
	case aiIncoming(o) && dist <= balance.AIMidRange &&
		aiSeen(o, react) && aiRoll(r, balance.AIBlockPercent):
		if mv := o.move(); mv != nil && mv.Level == LevelLow {
			return aiBlockLow
		}
		return aiBlock

	// Reversal out of pressure.
	case p.State == StateBlockstun && aiReversal(p) != aiNeutral &&
		aiRoll(r, balance.AIReversalPercent):
		return aiReversal(p)

	// Fireball at range, and only with the screen clear of its own.
	case dist > balance.AIMidRange && aiHasProjectile(p.Char) && !s.aiHasProjectile(i) &&
		aiRoll(r, balance.AIProjectilePercent):
		return aiFireball

	// Mid range: close the gap.
	case dist > balance.AICloseRange:
		return aiApproach

	// Close, and they are holding a block.
	case o.State == StateBlockstun && aiRoll(r, balance.AIThrowPercent):
		return aiThrow

	// Close and nothing else applies.
	default:
		switch r.RandN(4) {
		case 0:
			return aiJab
		case 1:
			return aiSweep
		case 2:
			return aiRetreat
		}
		return aiNeutral
	}
}

// aiHasMotion reports whether the character owns a move on this motion, and aiHasProjectile whether
// any of its moves spawns one.
func aiHasMotion(char int32, m Motion) bool {
	c := CharacterAt(char)
	for i := int32(0); i < c.NumMoves; i++ {
		if c.Moves[i].Motion == m {
			return true
		}
	}
	return false
}

func aiHasProjectile(char int32) bool {
	c := CharacterAt(char)
	for i := int32(0); i < c.NumMoves; i++ {
		if c.Moves[i].Proj.Exists() {
			return true
		}
	}
	return false
}

// aiCanShoot reports an open follow-up that fires a projectile, hit or not.
func aiCanShoot(p *PlayerState) bool {
	c := CharacterAt(p.Char)
	for i := int32(0); i < c.NumMoves; i++ {
		if mv := &c.Moves[i]; mv.Whiff != 0 && mv.Proj.Exists() && p.followOpen(mv) {
			return true
		}
	}
	return false
}

// aiReversal is the plan for an invincible dragon punch it can pay for, the EX first, or aiNeutral.
func aiReversal(p *PlayerState) int32 {
	c, plan := CharacterAt(p.Char), aiNeutral
	for i := int32(0); i < c.NumMoves; i++ {
		mv := &c.Moves[i]
		if mv.Motion != MotionDP || mv.InvulnEnd == 0 || mv.Meter > p.Super {
			continue
		}
		if mv.Meter > 0 {
			return aiEXDP
		}
		plan = aiDP
	}
	return plan
}

// aiRoll is a percentage chance.
func aiRoll(r aiRandom, percent int32) bool {
	if percent <= 0 {
		return false
	}
	return int32(r.RandN(100)) < percent
}

// aiSeen models perception latency.
func aiSeen(o *PlayerState, reaction int32) bool { return o.StateFrame >= reaction }

// aiIncoming is an attack that has not yet connected.
func aiIncoming(o *PlayerState) bool { return o.State == StateAttack && o.HasHit == 0 }

// aiRecovering is an attack past its active frames.
func aiRecovering(o *PlayerState) bool {
	if o.State != StateAttack {
		return false
	}
	mv := o.move()
	return mv != nil && o.StateFrame >= mv.Startup+mv.Active
}

// aiDistance is the gap between the two fighters, always positive.
func (s *GameState) aiDistance(i int) Fix { return (s.Players[1-i].X - s.Players[i].X).Abs() }

// aiHasProjectile reports whether this player already has one on screen.
func (s *GameState) aiHasProjectile(i int) bool {
	for k := range s.Projectiles {
		if s.Projectiles[k].Active != 0 && s.Projectiles[k].Owner == int32(i) {
			return true
		}
	}
	return false
}
