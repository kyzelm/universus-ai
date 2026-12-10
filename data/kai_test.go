package data

import (
	"testing"

	"universus/sim"
)

// duel is Kai against one opponent, scripted as if Kai faced right whichever side he is on.
type duel struct {
	t    *testing.T
	s    sim.GameState
	side int32
}

const (
	fwd, back, down = uint16(sim.InRight), uint16(sim.InLeft), uint16(sim.InDown)

	// What the opponent holds to crouch and block.
	guard = down | fwd
)

func newDuel(t *testing.T, foe, gap, side int32) *duel {
	t.Helper()
	loadRoster(t)
	d := &duel{t: t, s: sim.NewMatch(0, foe), side: side}
	d.s.Players[0].X, d.s.Players[1].X = -sim.FromInt(int(gap*side))/2, sim.FromInt(int(gap*side))/2
	d.s.Players[0].Facing, d.s.Players[1].Facing = side, -side
	return d
}

// step plays n frames of the same inputs.
func (d *duel) step(n int, kai, foe uint16) {
	for range n {
		in := [2]uint16{kai, foe}
		for i, b := range in {
			if d.side < 0 && b&(fwd|back) != 0 {
				in[i] = b ^ (fwd | back)
			}
		}
		d.s.Advance(in)
	}
}

// qcf and dp end on the frame of the button press.
func (d *duel) qcf(button, foe uint16) {
	d.step(1, down, foe)
	d.step(1, down|fwd, foe)
	d.step(1, fwd|button, foe)
}

func (d *duel) dp(button, foe uint16) {
	d.step(1, fwd, foe)
	d.step(1, down, foe)
	d.step(1, down|fwd|button, foe)
}

// doing reports the move Kai is in.
func (d *duel) doing(id string) bool {
	return d.s.Players[0].MoveIndex == moveNamed(d.t, "00-shoto.json", id)
}

func (d *duel) want(id string) {
	d.t.Helper()
	if !d.doing(id) {
		d.t.Fatalf("side %d: move %d came out, want %s", d.side, d.s.Players[0].MoveIndex, id)
	}
}

// at is a fighter's position along the direction Kai faces at the start.
func (d *duel) at(i int) sim.Fix { return d.s.Players[i].X * sim.Fix(d.side) }

func (d *duel) gap() sim.Fix { return d.at(1) - d.at(0) }

// hits plays n frames with Kai's hands off and returns how often the opponent lost health.
func (d *duel) hits(n int, foe uint16) (hits int) {
	for range n {
		before := d.s.Players[1].Health
		d.step(1, 0, foe)
		if d.s.Players[1].Health < before {
			hits++
		}
	}
	return hits
}

// bothSides runs a script with Kai on the left and on the right.
func bothSides(t *testing.T, f func(t *testing.T, side int32)) {
	t.Run("from the left", func(t *testing.T) { f(t, 1) })
	t.Run("from the right", func(t *testing.T) { f(t, -1) })
}

func TestKaiFillsHisSlots(t *testing.T) {
	c := loadRoster(t)[0]
	if c.NumMoves != sim.MaxMoves {
		t.Errorf("%d moves, want %d", c.NumMoves, sim.MaxMoves)
	}
	if ex := c.Moves[moveNamed(t, "00-shoto.json", "623PP")]; ex.InvulnEnd != ex.Startup+ex.Active {
		t.Errorf("the EX uppercut is invincible to frame %d, want its last active frame", ex.InvulnEnd)
	}
}

func TestFlickerTapPokesHoldPulls(t *testing.T) {
	bothSides(t, func(t *testing.T, side int32) {
		d := newDuel(t, 0, 130, side)
		d.qcf(sim.InLK, 0)
		d.step(15, 0, 0)
		d.want("236LK")

		// The stick often rests on down-forward after the motion.
		for _, stick := range []uint16{0, down | fwd} {
			for _, foe := range []uint16{0, guard} {
				for _, kick := range []uint16{sim.InLK, sim.InMK} {
					d := newDuel(t, 0, 60, side)
					d.qcf(kick, foe)
					d.step(12, stick|kick, foe)
					d.want("236K")
					d.step(90, 0, foe)
					if d.s.Players[0].Super == 0 {
						t.Fatal("the charged Flicker never connected")
					}
					if d.gap() > sim.FromInt(45) {
						t.Errorf("foe %#x: gap %d after the pull from 60", foe, d.gap()>>sim.FracBits)
					}
				}
			}
		}
	})
}

func TestHoldingThroughTheChargeGivesNothingElse(t *testing.T) {
	d := newDuel(t, 0, 130, 1)
	d.qcf(sim.InLK, 0)
	d.step(12, sim.InLK, 0)
	d.want("236K")
	d.step(48, sim.InLK, 0)
	for range 60 {
		d.step(1, sim.InLK, 0)
		if d.s.Players[0].State == sim.StateAttack {
			t.Fatalf("move %d came out of the held kick", d.s.Players[0].MoveIndex)
		}
	}
}

func TestTheStepsComeOutOfTheCharge(t *testing.T) {
	bothSides(t, func(t *testing.T, side int32) {
		charge := func() *duel {
			d := newDuel(t, 0, 90, side)
			d.qcf(sim.InLK, 0)
			for range 15 {
				if d.doing("236K") {
					break
				}
				d.step(1, sim.InLK, 0)
			}
			d.want("236K")
			d.step(5, sim.InLK, 0)
			return d
		}

		d := charge()
		from := d.at(0)
		d.step(1, sim.InLK|sim.InMK, 0)
		d.want("236K>KK")
		d.step(20, 0, 0)
		if moved := d.at(0) - from; moved < sim.FromInt(35) {
			t.Errorf("the step in moved %d units", moved>>sim.FracBits)
		}

		// Down-back is where a defensive thumb rests, and it is still back.
		for _, stick := range []uint16{back, down | back} {
			d = charge()
			from = d.at(0)
			d.step(1, stick|sim.InLK|sim.InMK, 0)
			d.want("236K>4KK")
			d.step(20, 0, 0)
			if moved := from - d.at(0); moved < sim.FromInt(35) {
				t.Errorf("the step back moved %d units", moved>>sim.FracBits)
			}
		}

		d = charge()
		d.step(1, sim.InLK|sim.InMK, 0)
		d.step(8, 0, 0)
		d.step(1, sim.InMP, 0)
		d.want("236K>KK>P")
	})
}

func TestHighFlickerOnlyHitsTheAirborne(t *testing.T) {
	for foe := range int32(2) {
		for _, stick := range []uint16{0, down} {
			d := newDuel(t, foe, 40, 1)
			d.qcf(sim.InHK, stick)
			if n := d.hits(40, stick); n != 0 {
				t.Errorf("character %d on the ground was hit", foe)
			}
		}

		d := newDuel(t, foe, 40, 1)
		d.qcf(sim.InHK, 0)
		d.step(10, 0, 0)
		d.s.Players[1].State, d.s.Players[1].Y = sim.StateAir, sim.FromInt(30)
		if n := d.hits(10, 0); n != 1 {
			t.Errorf("character %d in the air was hit %d times", foe, n)
		}
	}
}

func TestShootCrossesTheScreen(t *testing.T) {
	bothSides(t, func(t *testing.T, side int32) {
		d := newDuel(t, 0, 130, side)
		d.qcf(sim.InMP, 0)
		d.want("236P")
		if n := d.hits(90, 0); n != 0 {
			t.Error("the Spark alone reached across the screen")
		}

		for _, stick := range []uint16{fwd, down | fwd} {
			d = newDuel(t, 0, 130, side)
			d.qcf(sim.InMP, 0)
			d.step(18, 0, 0)
			d.step(1, stick|sim.InLP, 0)
			d.want("236P>6P")
			if n := d.hits(90, 0); n != 1 {
				t.Errorf("the Shoot hit %d times, want 1", n)
			}
		}
	})
}

func TestEXSparkNeverPassesThrough(t *testing.T) {
	for gap := int32(30); gap <= 130; gap += 5 {
		for _, foe := range []uint16{0, guard} {
			d := newDuel(t, 0, gap, 1)
			d.s.Players[0].Super = sim.BarUnits
			d.qcf(sim.InLP|sim.InMP, foe)
			d.want("236PP")
			if n := d.hits(90, foe); n != 2 {
				t.Errorf("gap %d, foe %#x: %d hits, want 2", gap, foe, n)
			}
		}
	}
}

func TestThePullOffTheWall(t *testing.T) {
	bothSides(t, func(t *testing.T, side int32) {
		d := newDuel(t, 0, 60, side)
		wall := sim.BalanceOf().StageHalfWidth
		d.s.Players[1].X = (wall - sim.FromInt(12)) * sim.Fix(side)
		d.s.Players[0].X = (wall - sim.FromInt(72)) * sim.Fix(side)
		d.s.CamX = (wall - sim.BalanceOf().CameraHalfWidth) * sim.Fix(side)
		from := d.at(0)
		d.qcf(sim.InLK, guard)
		for range 100 {
			d.step(1, sim.InLK, guard)
			if d.at(1) > wall || d.at(0) < from {
				t.Fatalf("Kai at %d from %d, defender at %d", d.at(0), from, d.at(1))
			}
		}
		if d.gap() > sim.FromInt(45) {
			t.Errorf("gap %d after the pull from 60", d.gap()>>sim.FracBits)
		}
	})
}

func TestTheSuperBallJuggles(t *testing.T) {
	d := newDuel(t, 0, 50, 1)
	d.s.Players[0].Super = 3 * sim.BarUnits
	play := func(foe uint16) {
		d.step(1, down, foe)
		d.step(1, down|fwd, foe)
		d.step(1, fwd, foe)
		d.qcf(sim.InLP, foe)
		d.want("236236P")
	}
	play(0)
	combo, airborne := int32(0), false
	for range 260 {
		d.step(1, 0, 0)
		combo = max(combo, d.s.Players[1].Combo)
		airborne = airborne || combo == 1 && d.s.Players[1].Y > 0
	}
	if combo < 3 || !airborne {
		t.Errorf("the ball comboed %d times, airborne after the first: %v", combo, airborne)
	}

	// Blocked, the opponent gets out between two hits.
	d = newDuel(t, 0, 50, 1)
	d.s.Players[0].Super = 3 * sim.BarUnits
	play(guard)
	blocks, free := 0, false
	for range 260 {
		before := d.s.Players[1].Health
		d.step(1, 0, guard)
		if d.s.Players[1].Health < before {
			blocks++
		}
		free = free || blocks == 1 && sim.Actionable(d.s.Players[1].State)
	}
	if blocks < 2 || !free {
		t.Errorf("%d blocked hits, free between them: %v", blocks, free)
	}
}

// The super pays the same wherever it starts, point-blank included.
func TestTheSuperLandsItsHitsAtEveryRange(t *testing.T) {
	for foe := range int32(2) {
		for _, gap := range []int32{24, 36, 60, 96} {
			d := newDuel(t, foe, gap, 1)
			d.s.Players[0].Super = 3 * sim.BarUnits
			d.step(1, down, 0)
			d.step(1, down|fwd, 0)
			d.step(1, fwd, 0)
			d.qcf(sim.InLP, 0)
			if n := d.hits(300, 0); n < 4 {
				t.Errorf("character %d from %d units: %d hits, want at least 4", foe, gap, n)
			}
		}
	}
}

// Kai walks on smoothly while the super's ball hits.
func TestTheSuperDoesNotFreezeKai(t *testing.T) {
	d := newDuel(t, 0, 60, 1)
	d.s.Players[0].Super = 3 * sim.BarUnits
	d.step(1, down, 0)
	d.step(1, down|fwd, 0)
	d.step(1, fwd, 0)
	d.qcf(sim.InLP, 0)
	for range 300 {
		d.step(1, 0, 0)
		if d.s.Hitstop > 0 {
			t.Fatalf("a hit of the super froze the match for %d frames", d.s.Hitstop)
		}
	}
	if d.s.Dealt[0] == 0 {
		t.Error("the super never hit, so this proves nothing")
	}
}

// Every grounded normal reaches a crouching opponent.
func TestNormalsHitACroucher(t *testing.T) {
	for foe := range int32(2) {
		for _, button := range []uint16{sim.InLP, sim.InMP, sim.InHP, sim.InLK, sim.InMK, sim.InHK} {
			for _, stick := range []uint16{0, down} {
				d := newDuel(t, foe, 28, 1)
				d.step(1, down, down) // let them crouch first
				d.step(1, stick|button, down)
				if n := d.hits(30, down); n != 1 {
					t.Errorf("button %#x, stick %#x: %d hits on a crouching character %d", button, stick, n, foe)
				}
			}
		}
	}
}

func TestTheUppercutHitsACroucher(t *testing.T) {
	d := newDuel(t, 0, 25, 1)
	d.dp(sim.InHP, down)
	d.want("623P")
	if n := d.hits(30, down); n != 1 {
		t.Errorf("%d hits on a croucher, want 1", n)
	}
}

// Forward, a moment of neutral, then the motion reads as a dash first, and the move still comes out.
func TestADashDoesNotSwallowASpecial(t *testing.T) {
	for neutral := 1; neutral <= 8; neutral++ {
		for pace := 1; pace <= 4; pace++ { // frames spent on each direction
			d := newDuel(t, 0, 150, 1)
			d.step(20, fwd, 0)
			d.step(neutral, 0, 0)
			d.step(pace, fwd, 0)
			d.step(pace, down, 0)
			d.step(pace, down|fwd, 0)
			d.step(1, down|fwd|sim.InHP, 0)
			for range 8 {
				if !d.doing("623P") {
					d.step(1, 0, 0)
				}
			}
			if !d.doing("623P") {
				t.Errorf("%d frames of neutral, %d per direction: no uppercut", neutral, pace)
			}
		}
	}

	// A normal still waits for the dash to end.
	d := newDuel(t, 0, 150, 1)
	d.step(2, fwd, 0)
	d.step(2, 0, 0)
	d.step(3, fwd, 0)
	d.step(1, sim.InLP, 0)
	if s := d.s.Players[0].State; s != sim.StateDash {
		t.Errorf("a jab broke the dash: state %d", s)
	}
}

// An uppercut comes down inside its own recovery, on the side it started from.
func TestTheUppercutLandsWhereItCanBePunished(t *testing.T) {
	for id, button := range map[string]uint16{"623P": sim.InHP, "623PP": sim.InMP | sim.InHP} {
		for foe := range int32(2) {
			for _, held := range []uint16{0, guard} { // hit, then blocked
				d := newDuel(t, foe, 26, 1)
				d.s.Players[0].Super = sim.BarUnits
				d.step(1, 0, held)
				d.dp(button, held)
				d.want(id)
				for d.doing(id) {
					d.step(1, 0, held)
					if d.gap() < 0 {
						t.Fatalf("%s flew over character %d, blocked %v", id, foe, held != 0)
					}
				}
				if d.s.Players[0].Y > 0 {
					t.Errorf("%s ended %d units up, free to attack on the way down", id, d.s.Players[0].Y>>sim.FracBits)
				}
			}
		}
	}
}

func TestTheTargetCombos(t *testing.T) {
	d := newDuel(t, 0, 28, 1)
	d.step(1, sim.InLP, 0)
	d.step(12, 0, 0)
	d.step(1, sim.InMP, 0)
	d.step(14, 0, 0)
	d.want("5LP>5MP")
	if got := d.s.Players[1].Combo; got != 2 {
		t.Errorf("jab into hook comboed %d, want 2", got)
	}

	// Hook into the shove ends where the medium Flicker still reaches.
	d = newDuel(t, 0, 28, 1)
	d.step(1, sim.InMP, 0)
	d.step(16, 0, 0)
	d.step(1, sim.InHP, 0)
	d.step(20, 0, 0)
	d.want("5MP>5HP")
	if got := d.s.Players[1].Combo; got != 2 {
		t.Errorf("hook into shove comboed %d, want 2", got)
	}
	d.step(30, 0, 0)
	if g := d.gap(); g < sim.FromInt(52) || g > sim.FromInt(80) {
		t.Errorf("gap %d after the shove, want Flicker range", g>>sim.FracBits)
	}
}
