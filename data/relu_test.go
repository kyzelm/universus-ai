package data

import (
	"testing"

	"universus/sim"
)

// duel is Relu against one opponent, scripted as if Relu faced right whichever side he is on.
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
func (d *duel) step(n int, relu, foe uint16) {
	for range n {
		in := [2]uint16{relu, foe}
		for i, b := range in {
			if d.side < 0 && b&(fwd|back) != 0 {
				in[i] = b ^ (fwd | back)
			}
		}
		d.s.Advance(in)
	}
}

// qcf and qcb end on the frame of the button press.
func (d *duel) qcf(button, foe uint16) {
	d.step(1, down, foe)
	d.step(1, down|fwd, foe)
	d.step(1, fwd|button, foe)
}

func (d *duel) qcb(button, foe uint16) {
	d.step(1, down, foe)
	d.step(1, down|back, foe)
	d.step(1, back|button, foe)
}

// super fills the gauge and plays the double quarter-circle.
func (d *duel) super(foe uint16) {
	d.t.Helper()
	d.s.Players[0].Super = 3 * sim.BarUnits
	d.step(1, down, foe)
	d.step(1, down|fwd, foe)
	d.step(1, fwd, foe)
	d.qcf(sim.InLP, foe)
	d.want("236236P")
}

// doing reports the move Relu is in.
func (d *duel) doing(id string) bool {
	return d.s.Players[0].MoveIndex == moveNamed(d.t, "00-shoto.json", id)
}

func (d *duel) want(id string) {
	d.t.Helper()
	if !d.doing(id) {
		d.t.Fatalf("side %d: move %d came out, want %s", d.side, d.s.Players[0].MoveIndex, id)
	}
}

// at is a fighter's position along the direction Relu faces at the start.
func (d *duel) at(i int) sim.Fix { return d.s.Players[i].X * sim.Fix(d.side) }

func (d *duel) gap() sim.Fix { return d.at(1) - d.at(0) }

// hits plays n frames with Relu's hands off and returns how often the opponent lost health.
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

// bothSides runs a script with Relu on the left and on the right.
func bothSides(t *testing.T, f func(t *testing.T, side int32)) {
	t.Run("from the left", func(t *testing.T) { f(t, 1) })
	t.Run("from the right", func(t *testing.T) { f(t, -1) })
}

func TestReluFillsHisSlots(t *testing.T) {
	c := loadRoster(t)[0]
	if c.NumMoves != sim.MaxMoves {
		t.Errorf("%d moves, want %d", c.NumMoves, sim.MaxMoves)
	}
	if ex := c.Moves[moveNamed(t, "00-shoto.json", "214PP")]; ex.InvulnEnd != ex.Startup+1 {
		t.Errorf("the EX Blitz is invincible to frame %d, want its first punch", ex.InvulnEnd)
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

func TestLightFlickerHitsOnItsTwelfthFrame(t *testing.T) {
	bothSides(t, func(t *testing.T, side int32) {
		d := newDuel(t, 0, 60, side)
		d.qcf(sim.InLK, 0)
		// The press is the first frame.
		if n := d.hits(10, 0); n != 0 {
			t.Error("it hit early")
		}
		if n := d.hits(1, 0); n != 1 {
			t.Error("it did not hit on frame 12")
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
				t.Fatalf("Relu at %d from %d, defender at %d", d.at(0), from, d.at(1))
			}
		}
		if d.gap() > sim.FromInt(45) {
			t.Errorf("gap %d after the pull from 60", d.gap()>>sim.FracBits)
		}
	})
}

// Blocked, the opponent gets out between two hits of the ball.
func TestTheBlockedSuperHasGaps(t *testing.T) {
	d := newDuel(t, 0, 50, 1)
	d.super(guard)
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

// The ball bounces them two to four times by itself (five on Flap); a High Flicker from below earns more.
func TestTheSuperPaysForAFollowUp(t *testing.T) {
	for foe := range int32(2) {
		for _, gap := range []int32{24, 60, 110} {
			alone := newDuel(t, foe, gap, 1)
			alone.super(0)
			// Flap's body is wider (D201), so the ball keeps him one bounce longer.
			most := 4 + foe
			if n := alone.hits(300, 0); n < 2 || n > int(most) {
				t.Errorf("character %d from %d: the ball hit %d times by itself, want 2 to %d", foe, gap, n, most)
			}
			if gap == 110 {
				continue
			}

			d := newDuel(t, foe, gap, 1)
			d.super(0)
			d.step(70, fwd, 0) // the super freeze, his recovery, the walk in
			d.qcf(sim.InHK, 0)
			d.step(250, 0, 0)
			if got, want := d.s.Dealt[0], alone.s.Dealt[0]+300; got < want {
				t.Errorf("character %d from %d: %d damage with a follow-up, want at least %d", foe, gap, got, want)
			}
		}
	}
}

// Relu walks on smoothly while the super's ball hits.
func TestTheSuperDoesNotFreezeRelu(t *testing.T) {
	d := newDuel(t, 0, 60, 1)
	d.super(0)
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

// airReach jumps at and over the opponent from every distance and returns how far ahead of and behind Relu the button hit.
func airReach(t *testing.T, side int32, button uint16) (front, behind sim.Fix) {
	for start := int32(20); start <= 120; start += 4 {
		for press := 1; press <= 38; press++ {
			d := newDuel(t, 0, start, side)
			d.step(5, uint16(sim.InUp)|fwd, 0)
			d.step(press, 0, 0)
			d.step(1, button, 0)
			for range 25 {
				gap := d.gap()
				if d.hits(1, 0) > 0 {
					front, behind = max(front, gap), min(behind, gap)
					break
				}
			}
		}
	}
	t.Logf("front %.1f behind %.1f", float64(front)/float64(sim.One), float64(-behind)/float64(sim.One))
	return front, behind
}

func TestTheKneeHitsAroundHisBody(t *testing.T) {
	bothSides(t, func(t *testing.T, side int32) {
		front, behind := airReach(t, side, uint16(sim.InHK))
		// The drawn knee reaches 20 units; the opponent's half width is 12, and one frame of the jump moves him about 2.
		if front > sim.FromInt(36) {
			t.Errorf("hits %.1f units ahead, further than his knee", float64(front)/float64(sim.One))
		}
		if behind < sim.FromInt(-31) {
			t.Errorf("hits %.1f units behind him, further than his back leg", float64(-behind)/float64(sim.One))
		}
		if behind > sim.FromInt(-25) {
			t.Errorf("reaches only %.1f units behind him, so it misses when he jumps over", float64(-behind)/float64(sim.One))
		}
	})
}

func TestTheAirJabIsAShortPunch(t *testing.T) {
	bothSides(t, func(t *testing.T, side int32) {
		front, _ := airReach(t, side, uint16(sim.InLP))
		if front < sim.FromInt(28) || front > sim.FromInt(36) {
			t.Errorf("hits up to %.1f units ahead, want about 34: the bent arm ends 20 units out", float64(front)/float64(sim.One))
		}
	})
}

// The air buttons are three moves: a short punch, the neuron chop on HP alone, and the knee on any kick.
func TestTheAirButtons(t *testing.T) {
	for button, want := range map[uint16]string{
		sim.InLP: "jLP", sim.InMP: "jLP", sim.InHP: "jHP", sim.InLK: "jHK", sim.InMK: "jHK", sim.InHK: "jHK",
	} {
		d := newDuel(t, 0, 120, 1)
		d.step(1, uint16(sim.InUp), 0)
		d.step(10, 0, 0)
		d.step(1, button, 0)
		if !d.doing(want) {
			t.Errorf("button %#x in the air gives move %d, want %s", button, d.s.Players[0].MoveIndex, want)
		}
	}
}

// The medium kick is a mid at belly height, blocked either way; the heavy kick's at head height goes over a croucher.
func TestTheStandingKicksAreMidAndHigh(t *testing.T) {
	for _, c := range []struct {
		button, hold uint16
		hits, blocks int
	}{
		{sim.InMK, fwd, 0, 1}, {sim.InMK, guard, 0, 1}, {sim.InMK, down, 1, 0},
		{sim.InHK, fwd, 0, 0}, {sim.InHK, guard, 0, 1}, {sim.InHK, down, 0, 0}, // the first walks out of reach
	} {
		bothSides(t, func(t *testing.T, side int32) {
			d := newDuel(t, 0, 50, side)
			d.step(5, 0, c.hold&down)
			d.step(1, c.button, c.hold&down)
			hits, blocks := 0, 0
			for range 40 {
				hits += d.hits(1, c.hold)
				if d.s.Players[1].State == sim.StateBlockstun {
					blocks = 1
				}
			}
			if hits != c.hits || blocks != c.blocks {
				t.Errorf("button %#x against %#x held: %d hits, %d blocks, want %d and %d", c.button, c.hold, hits, blocks, c.hits, c.blocks)
			}
		})
	}
}

// Every grounded normal but the high reaches a crouching opponent.
func TestNormalsHitACroucher(t *testing.T) {
	for foe := range int32(2) {
		for _, button := range []uint16{sim.InLP, sim.InMP, sim.InHP, sim.InLK, sim.InMK, sim.InHK} {
			for _, stick := range []uint16{0, down} {
				d := newDuel(t, foe, 28, 1)
				d.step(1, down, down) // let them crouch first
				d.step(1, stick|button, down)
				want := 1
				if button == sim.InHK && stick == 0 {
					want = 0
				}
				if n := d.hits(30, down); n != want {
					t.Errorf("button %#x, stick %#x: %d hits on a crouching character %d, want %d", button, stick, n, foe, want)
				}
			}
		}
	}
}

// Blitz is three punches whatever the opponent does, and keeps them close.
func TestBlitzLandsAllThreePunches(t *testing.T) {
	for id, button := range map[string]uint16{"214P": sim.InHP, "214PP": sim.InMP | sim.InHP} {
		for foe := range int32(2) {
			for _, held := range []uint16{0, down, guard} { // standing, crouching, blocking
				for _, gap := range []int32{26, 48} {
					d := newDuel(t, foe, gap, 1)
					d.s.Players[0].Super = sim.BarUnits
					d.step(1, 0, held)
					d.qcb(button, held)
					d.want(id)
					punches, before := 0, d.s.Players[1].Health
					for d.doing(id) {
						d.step(1, 0, held)
						if d.s.Players[1].Health < before {
							punches, before = punches+1, d.s.Players[1].Health
						}
						// Once blocked, the string has no gap to act in.
						if held == guard && punches > 0 && punches < 3 && d.s.Players[1].State != sim.StateBlockstun {
							t.Fatalf("%s from %d: character %d got out after punch %d", id, gap, foe, punches)
						}
					}
					if punches != 3 {
						t.Errorf("%s from %d, character %d holding %#x: %d punches, want 3", id, gap, foe, held, punches)
					}
					if g := d.gap(); id == "214P" && g > sim.FromInt(50) {
						t.Errorf("Blitz from %d left character %d at %d units", gap, foe, g>>sim.FracBits)
					}
				}
			}
		}
	}
}

func TestBlitzInCombos(t *testing.T) {
	// The close combo: jab, hook, Blitz.
	d := newDuel(t, 0, 28, 1)
	d.step(1, sim.InLP, 0)
	d.step(12, 0, 0)
	d.step(1, sim.InMP, 0)
	d.step(16, 0, 0)
	d.qcb(sim.InHP, 0)
	d.step(40, 0, 0)
	d.want("214P")
	if got := d.s.Players[1].Combo; got != 5 {
		t.Errorf("jab, hook, Blitz comboed %d, want 5", got)
	}

	// The EX takes a pulled opponent out of the air.
	d = newDuel(t, 0, 55, 1)
	d.s.Players[0].Super = sim.BarUnits
	d.qcf(sim.InMK, 0)
	best := int32(0)
	for d.s.Players[1].Combo == 0 {
		d.step(1, sim.InMK, 0)
	}
	d.step(29, 0, 0) // the motion goes in as the Flicker recovers
	d.qcb(sim.InMP|sim.InHP, 0)
	for range 60 {
		d.step(1, 0, 0)
		best = max(best, d.s.Players[1].Combo)
	}
	if best != 4 {
		t.Errorf("pull into EX Blitz comboed %d, want 4", best)
	}
}

// The EX is the way out: it goes through an attack that is already coming.
func TestTheEXBlitzIsAnEscape(t *testing.T) {
	for _, tc := range []struct {
		button uint16
		meter  int32
		wins   bool
	}{{sim.InMP | sim.InHP, sim.BarUnits, true}, {sim.InHP, 0, false}} {
		d := newDuel(t, 0, 28, 1)
		d.s.Players[0].Super = tc.meter
		d.step(1, down, sim.InHP)
		d.step(1, down|back, 0)
		d.step(1, back|tc.button, 0)
		d.step(16, 0, 0)
		if won := d.s.Dealt[0] > 0 && d.s.Dealt[1] == 0; won != tc.wins {
			t.Errorf("meter %d: beat the punch %v, want %v", tc.meter, won, tc.wins)
		}
	}
}

// A dash is a commitment: not even a special breaks it.
func TestNothingBreaksADash(t *testing.T) {
	d := newDuel(t, 0, 150, 1)
	d.step(2, fwd, 0)
	d.step(2, 0, 0)
	d.step(1, fwd, 0)
	d.qcf(sim.InHP, 0)
	for range 10 {
		if s := d.s.Players[0].State; s != sim.StateDash {
			t.Fatalf("the dash was broken: state %d", s)
		}
		d.step(1, 0, 0)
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

// The EX Blitz keeps them standing for two punches; the third throws them up.
func TestTheEXBlitzLaunchesWithItsLastPunch(t *testing.T) {
	for foe := range int32(2) {
		d := newDuel(t, foe, 30, 1)
		d.s.Players[0].Super = sim.BarUnits
		d.qcb(sim.InMP|sim.InHP, 0)
		top := [4]sim.Fix{}
		for range 60 {
			d.step(1, 0, 0)
			p := &d.s.Players[1]
			top[min(p.Combo, 3)] = max(top[min(p.Combo, 3)], p.Y)
		}
		if top[1] != 0 || top[2] != 0 || top[3] < sim.FromInt(20) {
			t.Errorf("character %d rose %d, %d, %d after each punch, want 0, 0 and at least 20",
				foe, top[1]>>sim.FracBits, top[2]>>sim.FracBits, top[3]>>sim.FracBits)
		}
	}
}

// Blitz keeps them close for two punches; the third shoves them away.
func TestBlitzShovesWithItsLastPunch(t *testing.T) {
	for foe := range int32(2) {
		d := newDuel(t, foe, 30, 1)
		d.qcb(sim.InHP, 0)
		push := [4]sim.Fix{}
		for range 80 {
			d.step(1, 0, 0)
			p := &d.s.Players[1]
			push[min(p.Combo, 3)] = max(push[min(p.Combo, 3)], p.VX)
		}
		if push[1] != push[2] || push[3] < 2*push[2] {
			t.Errorf("character %d pushed at %d, %d, %d, want the last at least double", foe, push[1], push[2], push[3])
		}
	}
}

// Blitz ends air combos: past the usual limit of air hits, all three punches still land.
func TestBlitzHasNoAirLimit(t *testing.T) {
	for _, juggle := range []int32{0, 4} {
		d := newDuel(t, 0, 30, 1)
		p := &d.s.Players[1]
		p.State, p.Stun, p.Y, p.VY, p.Juggle = sim.StateHitstun, 60, sim.FromInt(45), sim.FromInt(2), juggle
		d.qcb(sim.InHP, 0)
		if n := d.hits(50, 0); n != 3 {
			t.Errorf("after %d air hits: %d punches, want 3", juggle, n)
		}
	}
}

// A whiffed sweep leaves the leg out, and a low poke that cannot reach his body still punishes it.
func TestTheWhiffedSweepIsPunishable(t *testing.T) {
	bothSides(t, func(t *testing.T, side int32) {
		d := newDuel(t, 0, 70, side)
		d.step(1, down, down)
		d.step(1, down|sim.InHK, down)
		d.want("2HK")
		d.step(12, down, down)
		if d.s.Players[1].Health < 10000 {
			t.Fatal("the sweep connected; the gap is too short to test a whiff")
		}
		d.step(1, down, down|sim.InMK)
		d.step(15, down, down)
		if d.s.Players[0].Health == 10000 {
			t.Error("2MK did not reach the leg of a whiffed 2HK")
		}
	})
}
