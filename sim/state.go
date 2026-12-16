package sim

// Input bitfield — one uint16 per player per frame.
const (
	InUp    uint16 = 1 << 0
	InDown  uint16 = 1 << 1
	InLeft  uint16 = 1 << 2
	InRight uint16 = 1 << 3
	InLP    uint16 = 1 << 4
	InMP    uint16 = 1 << 5
	InHP    uint16 = 1 << 6
	InLK    uint16 = 1 << 8
	InMK    uint16 = 1 << 9
	InHK    uint16 = 1 << 10
)

// Stage geometry.
const (
	GroundY = Fix(0)
)

// The stage and screen widths are balance data (Balance.StageHalfWidth, Balance.CameraHalfWidth),
// so the data hash covers them.

// PlayerState is one fighter.
type PlayerState struct {
	X, Y   Fix
	VX, VY Fix

	// Facing is +1 (right) or -1 (left).
	Facing int32

	// Char indexes the loaded roster.
	Char int32

	Health int32

	// Super is the meter, in thousandths of a bar — see resource.go.
	Super int32

	// Combo is how many hits the player has taken without recovering, and ComboStarter the scaling
	// multiplier captured from the move that began it.
	Combo        int32
	ComboStarter int32
	Counter      int32

	// State and StateFrame are the state machine.
	State      int32
	StateFrame int32

	// MoveIndex is the active move while State is StateAttack, else -1.
	MoveIndex int32

	// HasHit is the HitNum of the last hit the current move connected with, 0 for none, so one hit
	// cannot connect twice and a multi-hit move's next hit can.
	HasHit int32

	// Armor is how many hits the current move has already absorbed.
	Armor int32

	// Stun is the remaining hitstun, blockstun or landing recovery.
	Stun int32

	// Landing is the recovery this player owes the moment they touch down.
	Landing int32

	// Down is 1 while this player owes a knockdown at the end of their current stun, DownSlammed if a throw has
	// already put them on the floor.
	Down int32

	// Crouched is 1 while the hitstun or blockstun being served was taken crouching.
	Crouched int32

	// ThrowSafe is how many more frames no throw can take this player, set by the stun just served (D224).
	ThrowSafe int32

	// Eaten is the newest frame whose button presses have already been spent, or -1.
	Eaten int32

	// Events is this frame's effect flags — see events.go.
	Events int32

	// Juggle is how many times this player has been hit while already in the air, reset the moment
	// they touch the ground.
	Juggle int32

	// JumpVX is the horizontal velocity committed at pre-jump.
	JumpVX Fix

	// JumpHeld is 1 while the up that produced a jump is *still* being held.
	JumpHeld int32

	// AI is 1 when the scripted opponent drives this seat, and AIPlan the action its last decision
	// picked.
	AI     int32
	AIPlan int32

	// Inputs is the input history ring.
	Inputs [InputHistory]uint32
}

// GameState is all gameplay state.
type GameState struct {
	Frame uint32
	// RNG is the whole generator — see rand.go.
	RNG uint32

	// Hitstop freezes both fighters for a few frames on a connect.
	Hitstop int32

	// Freeze is the super freeze: frames left with the whole match stopped.
	Freeze int32

	// Round flow — see round.go.
	Phase      int32
	PhaseFrame int32

	// Timer is the round clock, counted in frames.
	Timer int32

	// Training is 1 in training mode (03 Game Design/Game Modes.md).
	Training int32

	// Round is the 1-based number of the round being played and Wins the rounds each player has
	// taken.
	Round int32
	Wins  [2]int32

	// RoundWinner is who took the round just decided, RoundNobody for a draw.
	RoundWinner int32
	Winner      int32

	// Dealt is cumulative damage dealt across the whole match, per player.
	Dealt [2]int32

	// CamX is the camera centre.
	CamX Fix

	Players [2]PlayerState

	// Projectiles is the pool.
	Projectiles [MaxProjectiles]Projectile
}

// New returns the starting state with both players on character 0.
func New() GameState { return NewMatch(0, 0) }

// Setup is everything about a match that is chosen before frame 0 and cannot be read back out of an
// input log.
type Setup struct {
	Training bool
	AI       bool
	Chars    [2]int32
}

// NewStateOf is the one constructor the others are special cases of.
func NewStateOf(u Setup) GameState {
	s := NewMatch(u.Chars[0], u.Chars[1])
	if u.Training {
		s.Training = 1
	}
	if u.AI {
		s.Players[1].AI = 1
	}
	return s
}

// NewMatch starts a match between two roster entries.
func NewMatch(c0, c1 int32) GameState {
	s := GameState{RNG: seed, Players: [2]PlayerState{
		{X: -balance.StartX, Facing: 1, Char: c0, Health: CharacterAt(c0).Health},
		{X: balance.StartX, Facing: -1, Char: c1, Health: CharacterAt(c1).Health},
	}}
	for i := range s.Players {
		s.Players[i].MoveIndex = -1
		s.Players[i].Eaten = -1
	}

	// Round 1, fighting.
	s.Round = 1
	s.Timer = balance.RoundFrames
	s.RoundWinner = RoundNobody
	s.Winner = RoundNobody
	s.centreCamera()
	return s
}

// Advance runs one frame.
func (s *GameState) Advance(in [2]uint16) {
	// Effect flags describe *this* frame, so they are cleared before anything can set them.
	s.clearEvents()

	// A seat the AI is driving replaces whatever was passed for it, above everything else so its
	// presses are recorded, buffered and read as motions exactly like a human's.
	for i := range s.Players {
		if s.Players[i].AI != 0 {
			in[i] = s.aiInput(i)
		}
	}

	for i := range s.Players {
		s.Players[i].Inputs[s.Frame%InputHistory] = uint32(in[i])
	}

	// Hitstop freezes the whole match: no input, no movement, no new hits.
	if s.Hitstop > 0 {
		s.Hitstop--
		s.Frame++
		return
	}

	// Super freeze stops the match the same way.
	if s.Freeze > 0 {
		s.Freeze--
		s.Frame++
		return
	}

	// Between rounds nothing moves.
	if s.Phase != PhaseFight {
		s.advancePhase()
		s.Frame++
		return
	}

	// 1. Resolve inputs.
	for i := range s.Players {
		s.resolveInputs(i, in[i])
	}

	// 2. Advance state machines.
	for i := range s.Players {
		s.advanceState(i)
	}

	// 3. Movement and gravity.
	for i := range s.Players {
		s.integrate(i)
	}
	for i := range s.Players {
		s.carry(i, 1-i)
	}

	// 4. Pushboxes and stage bounds, then turn to face the opponent.
	s.separate()
	s.clampToStage()
	s.updateFacing()

	// 5. Projectiles: they move before hit detection reads their boxes, and after the players have
	// been separated and clamped, so a fireball is tested against final positions like everything
	// else.
	s.advanceProjectiles()

	// 6. Hit detection: both players are read before either hit is applied.
	hits := s.detectHits()

	// 7. Hit resolution, player 1's hit first.
	s.resolveHits(hits, in)

	// 8. Timers, resources, round state.
	s.updateTimers()

	// 9. Increment frame.
	s.Frame++
}

// integrate is step 3 for one player: gravity, velocity, and the landing.
func (s *GameState) integrate(i int) {
	p := &s.Players[i]

	// Whether the player was in the air is decided before the position moves, and both the gravity
	// and the landing below read that one answer.
	air := p.Airborne()
	if air {
		p.VY += p.gravity()
	}
	p.X += p.VX
	p.Y += p.VY

	if p.Y <= GroundY {
		p.Y = GroundY
		p.VY = 0
		if air {
			// Landing kills horizontal momentum, so a move that came down does not slide through
			// its recovery.
			p.VX = 0

			// The floor is what ends a juggle, whoever was juggled and however they got up there.
			p.Juggle = 0

			// Landing ends a jump, and it ends an air normal with it.
			mv := p.move()
			switch {
			case mv != nil && mv.Stance == StanceAir:
				p.land(mv.Landing)
			case p.State == StateAir:
				p.land(p.Landing)
			case p.State == StateHitstun:
				// A juggle ends on the floor.
				p.knockdown()
			}
		}
	}
}

// contact is one player's connect this frame.
type contact struct {
	mv  *Move
	num int32
	hit bool
}

// detectHits is step 6: player 1's hitboxes against player 2's hurtboxes, then the reverse, so a
// trade resolves identically on both machines.
func (s *GameState) detectHits() [2]contact {
	var c [2]contact
	for i := range c {
		c[i] = contact{mv: s.Players[i].move(), num: s.hitNum(i), hit: s.connects(i, 1-i)}
	}
	return c
}

// resolveHits is step 7.
func (s *GameState) resolveHits(c [2]contact, in [2]uint16) {
	for i := range c {
		s.slam(i, 1-i)
		if c[i].hit {
			s.resolveHit(i, 1-i, c[i].mv, c[i].num, in[1-i])
		}
	}

	// Projectiles resolve after both players, so a fireball and the punch that beat it to the same
	// frame trade in a fixed order rather than in whichever order the loop happened to reach them.
	s.resolveProjectiles(in)
}

// updateTimers is step 8.
func (s *GameState) updateTimers() {
	s.updateResources()

	// A super that started this frame freezes the match from the next one.
	if (s.Players[0].Events|s.Players[1].Events)&EventSuper != 0 {
		s.Freeze = balance.SuperFreeze
	}

	// A combo lasts exactly as long as the hitstun holding it together.
	for i := range s.Players {
		if p := &s.Players[i]; p.State != StateHitstun {
			p.Combo = 0
			p.ComboStarter = 0
		}
	}
	s.updateCamera()

	// The round is resolved last of all, after the damage that might have ended it and after the
	// combo bookkeeping.
	s.updateRound()
}

// connects reports whether attacker's hitboxes overlap defender's hurtboxes.
func (s *GameState) connects(attacker, defender int) bool {
	// A throw refuses a defender it is not allowed to take, and it refuses them
	if mv := s.Players[attacker].move(); mv != nil && mv.IsThrow() && !s.throwable(defender) {
		return false
	}

	// The juggle limit refuses the connect rather than softening it, and so does ducking a high.
	if mv := s.Players[attacker].move(); s.juggled(defender, mv) || s.ducks(defender, mv) {
		return false
	}

	var hits, hurts [MaxBoxes]Box
	nh := s.Hitboxes(attacker, &hits)
	if nh == 0 {
		return false
	}
	nd := s.Hurtboxes(defender, &hurts)

	for a := int32(0); a < nh; a++ {
		for d := int32(0); d < nd; d++ {
			if hits[a].Overlaps(hurts[d]) {
				return true
			}
		}
	}
	return false
}

// resolveHit applies one connect.
func (s *GameState) resolveHit(attacker, defender int, mv *Move, hit int32, defenderIn uint16) {
	ap := &s.Players[attacker]

	if mv == nil {
		return
	}
	// A throw is resolved whole, by its own path.
	if mv.IsThrow() {
		s.applyThrow(attacker, defender, mv, s.Frame)
		return
	}

	ap.HasHit = hit
	s.applyHit(attacker, defender, mv, hit, defenderIn)
}

// hitNum is the HitNum of the hitboxes the player's move has on this frame, or 0 when it has none.
func (s *GameState) hitNum(i int) int32 {
	p := &s.Players[i]
	if mv := p.move(); mv != nil {
		if k := mv.BoxesAt(p.StateFrame); k != nil && k.NumHit > 0 {
			return k.HitNumber()
		}
	}
	return 0
}

// applyHit is the half of a connect that lands on the defender; hit is which hit of the move it is.
func (s *GameState) applyHit(attacker, defender int, mv *Move, hit int32, defenderIn uint16) {
	ap, dp := &s.Players[attacker], &s.Players[defender]

	// Damage dealt is measured off the health bar at the end of this function rather than taken
	// from the formula, so the match total the round cap's tiebreak reads is what actually
	// happened.
	before := dp.Health

	switch {
	case dp.absorbs():
		s.absorbHit(ap, dp, mv)
	case s.blocking(defender, defenderIn, mv.Level):
		s.blockHit(attacker, defender, mv, hit)
	default:
		s.cleanHit(attacker, defender, mv, hit)
	}

	// A special that connects pays a flat bonus whether it hit or was blocked.
	if mv.IsSpecial() {
		ap.earnSuper(mv, balance.SuperOnSpecial)
	}

	// Hitstop is one value for the match, not one per player.
	if mv.Hitstop > s.Hitstop {
		s.Hitstop = mv.Hitstop
	}

	// One place, so every source of damage.
	s.Dealt[attacker] += before - dp.Health
}

// absorbHit is a hit eaten by armour.
func (s *GameState) absorbHit(ap, dp *PlayerState, mv *Move) {
	dp.Armor++
	dp.hurt(mv.Damage * balance.ArmorDamagePercent / 100)
	dp.Events |= EventBlock

	// Meter still moves: a hit that was absorbed is a hit that landed, and both sides felt it.
	ap.earnSuper(mv, mv.Damage*balance.SuperDealtPercent/100)
	dp.gainSuper(mv.Damage * balance.SuperTakenPercent / 100)
}

// blockHit is a blocked hit: it ends no combo and starts none, and the counter class of the last
// real hit stands until the next one.
func (s *GameState) blockHit(attacker, defender int, mv *Move, hit int32) {
	dp := &s.Players[defender]
	crouched := s.crouching(defender)
	dp.enter(StateBlockstun)
	dp.Crouched = b2i(crouched)
	dp.Stun = mv.Blockstun
	dp.Events |= EventBlock

	// Block pushback is its own number and it is the larger one.
	s.applyKnockback(attacker, defender, mv, hit, true)

	// Chip: a blocked special, EX or super still hurts, and it can kill.
	if mv.IsSpecial() {
		dp.hurt(mv.Damage * balance.ChipPercent / 100)
	}
}

// cleanHit is a hit that landed: stun, damage, meter, knockback, in that order.
func (s *GameState) cleanHit(attacker, defender int, mv *Move, hit int32) {
	ap, dp := &s.Players[attacker], &s.Players[defender]

	// Whether the defender was already off the ground, read before entering hitstun ends StateAir.
	airborne := dp.Airborne()

	// The counter class is read before anything is applied.
	counter := s.counterClass(defender)
	crouched := s.crouching(defender)

	// The starter scales the whole combo, so it is captured on the hit that begins one and never
	// recomputed.
	if dp.Combo == 0 {
		dp.ComboStarter = starterScale(mv)
	}
	dp.Combo++
	dp.Counter = counter

	dp.enter(StateHitstun)
	dp.Crouched = b2i(crouched)
	dp.Stun = mv.Hitstun + counterHitstun(counter)
	dp.Events |= EventHit

	// Owed after the hitstun, not instead of it, and set after enter because entering a state is
	// what clears the previous debt.
	if mv.KnocksDown() {
		dp.Down = 1
	}

	dp.hurt(scaledDamage(mv, dp.ComboStarter, dp.Combo, counter))

	// Super is built from the move's base damage, not the scaled figure.
	ap.earnSuper(mv, mv.Damage*balance.SuperDealtPercent/100)
	dp.gainSuper(mv.Damage * balance.SuperTakenPercent / 100)

	// A hit taken in the air is a juggle hit, except from a projectile that hits on an interval.
	if airborne && mv.Proj.Rehit == 0 {
		dp.Juggle++
	}

	// Pushback, and the launcher with it: one field family, two behaviours.
	s.applyKnockback(attacker, defender, mv, hit, false)
}

// separate pushes overlapping pushboxes apart, half the overlap each, or all of it onto the one in
// the air when the other stands (D146); the stage clamp runs after.
func (s *GameState) separate() {
	// A throw holds its victim closer than two wide fighters can stand (D219).
	if s.holding(0) != nil || s.holding(1) != nil {
		return
	}

	a, b := s.Pushbox(0), s.Pushbox(1)

	// Vertical miss: one player is cleanly above the other, so they pass.
	if a.Y >= b.Y+b.H || b.Y >= a.Y+a.H {
		return
	}

	overlap := min(a.X+a.W, b.X+b.W) - max(a.X, b.X)
	if overlap <= 0 {
		return
	}

	// Each player's share of the overlap.
	share := [2]Fix{overlap / 2, overlap / 2}
	switch air0, air1 := s.Players[0].Airborne(), s.Players[1].Airborne(); {
	case air0 && !air1:
		share = [2]Fix{overlap, 0}
	case air1 && !air0:
		share = [2]Fix{0, overlap}
	}

	// The tie at identical positions breaks by player index, which is the only property that
	// matters.
	if s.Players[0].X <= s.Players[1].X {
		s.Players[0].X -= share[0]
		s.Players[1].X += share[1]
	} else {
		s.Players[0].X += share[0]
		s.Players[1].X -= share[1]
	}
}

// clampToStage keeps both pushboxes inside the walls.
func (s *GameState) clampToStage() {
	for i := range s.Players {
		d := s.wallCorrection(i)
		if d == 0 {
			continue
		}
		s.Players[i].X += d
		if !pushedIntoWall(&s.Players[i], d) {
			continue
		}

		// The push has to go somewhere and the wall does not move, so the attacker takes it.
		o := 1 - i
		s.Players[o].X += d
		s.Players[o].X += s.wallCorrection(o)
	}
}

// wallCorrection is how far player i has to move to be inside the walls, or zero if they already
// are.
func (s *GameState) wallCorrection(i int) Fix {
	box := s.Pushbox(i)
	lo := max(-balance.StageHalfWidth, s.CamX-balance.CameraHalfWidth)
	hi := min(balance.StageHalfWidth, s.CamX+balance.CameraHalfWidth)
	if d := lo - box.X; d > 0 {
		return d
	}
	if d := (box.X + box.W) - hi; d > 0 {
		return -d
	}
	return 0
}

// updateFacing turns each player toward the other.
func (s *GameState) updateFacing() {
	for i := range s.Players {
		p := &s.Players[i]
		if !Actionable(p.State) {
			continue
		}
		switch other := s.Players[1-i].X; {
		case other > p.X:
			p.Facing = 1
		case other < p.X:
			p.Facing = -1
			// Exactly level: keep the current facing.
		}
	}
}

// centreCamera puts the camera between the players, inside the stage.
func (s *GameState) centreCamera() {
	s.CamX = s.clampCamera((s.Players[0].X + s.Players[1].X) / 2)
}

// updateCamera moves the camera only as far as it has to.
func (s *GameState) updateCamera() {
	a, b := s.Players[0].X, s.Players[1].X
	lo, hi := min(a, b), max(a, b)
	reach := balance.CameraHalfWidth - balance.CameraMargin
	c := s.CamX
	switch {
	case hi-lo > 2*reach:
		// The middle of the outer pushbox edges, which the screen clamps: with two pushbox widths the
		// middle of the centres is off-centre, and the camera would creep and drag a player along.
		pa, pb := s.Pushbox(0), s.Pushbox(1)
		c = (min(pa.X, pb.X) + max(pa.X+pa.W, pb.X+pb.W)) / 2
	case hi > c+reach:
		c = hi - reach
	case lo < c-reach:
		c = lo + reach
	}
	s.CamX = s.clampCamera(c)
}

// clampCamera keeps the screen inside the stage: never show past a wall, or the corner does not
// look like a corner.
func (s *GameState) clampCamera(c Fix) Fix {
	return min(max(c, -balance.StageHalfWidth+balance.CameraHalfWidth),
		balance.StageHalfWidth-balance.CameraHalfWidth)
}
