package data

import (
	"testing"

	"universus/sim"
)

// Flap's moves against the real roster: Flap is player 0, Relu player 1.

const flap, relu = 1, 0

// flapMatch is Flap and Relu gap units apart, facing each other.
func flapMatch(t *testing.T, gap int) sim.GameState {
	t.Helper()
	if err := Install(); err != nil {
		t.Fatal(err)
	}
	s := sim.NewMatch(flap, relu)
	s.Players[0].X, s.Players[1].X = -sim.FromInt(gap/2), sim.FromInt(gap-gap/2)
	return s
}

// halfCircle walks Flap through → ↘ ↓ ↙ ← and presses button on the last frame.
func halfCircle(s *sim.GameState, button uint16) {
	for _, in := range []uint16{sim.InRight, sim.InRight | sim.InDown, sim.InDown, sim.InDown | sim.InLeft} {
		s.Advance([2]uint16{in, 0})
	}
	s.Advance([2]uint16{sim.InLeft | button, 0})
}

// A running grab stops at its stop frame when it misses, and carries its victim to the first slam when it lands.
func TestFlapsRunningGrabStops(t *testing.T) {
	cs := loadRoster(t)
	for id, button := range map[string]uint16{"63214LK": sim.InLK, "63214MK": sim.InMK, "63214HK": sim.InHK, "63214KK": sim.InLK | sim.InMK} {
		mv := &cs[flap].Moves[moveNamed(t, "01-grappler.json", id)]

		s := flapMatch(t, 140)
		s.Players[0].Super = 3000
		halfCircle(&s, button)
		start := s.Players[0].X
		for s.Players[0].State == sim.StateAttack {
			s.Advance([2]uint16{0, 0})
		}
		want := mv.LaunchVX * sim.Fix(mv.Stop)
		// The first frame's step lands before start is read, so a frame of travel either way.
		if got := s.Players[0].X - start; got < want-mv.LaunchVX || got > want+mv.LaunchVX {
			t.Errorf("%s whiffed: ran %d, want launch × stop = %d", id, got, want)
		}

		s = flapMatch(t, 50)
		s.Players[0].Super = 3000
		halfCircle(&s, button)
		for s.Players[1].State != sim.StateThrown && s.Players[0].State == sim.StateAttack {
			s.Advance([2]uint16{0, 0})
		}
		if s.Players[1].State != sim.StateThrown {
			t.Errorf("%s from 50 apart never grabbed", id)
		}
		// He carries Relu to the first slam and no further.
		caught := s.Players[0].X
		for s.Players[1].State == sim.StateThrown {
			s.Advance([2]uint16{0, 0})
		}
		if got, want := s.Players[0].X-caught, mv.LaunchVX*sim.Fix(mv.ThrowHits[0]); got != want {
			t.Errorf("%s: carried %d after the catch, want launch × the first slam = %d", id, got, want)
		}
	}
}

// Held, the heavy punch takes Relu's jab on its armour and still lands.
func TestFlapsHeldHeavyAbsorbsAJab(t *testing.T) {
	cs := loadRoster(t)
	held := moveNamed(t, "01-grappler.json", "5HP>HP")
	full := cs[relu].Health

	s := flapMatch(t, 40)
	absorbed := false
	for f := range 60 {
		flapIn, reluIn := uint16(0), uint16(0)
		if f < 20 {
			flapIn = sim.InHP
		}
		if f == 10 {
			reluIn = sim.InLP
		}
		s.Advance([2]uint16{flapIn, reluIn})
		if s.Players[1].HasHit != 0 && s.Players[0].MoveIndex == held && s.Players[0].State == sim.StateAttack {
			absorbed = true
		}
	}
	if !absorbed {
		t.Error("Relu's jab did not land on the held heavy while it was winding up")
	}
	if s.Players[1].Health >= full {
		t.Error("the held heavy never landed on Relu")
	}
}

// MP, then MP and HP a frame later, is the lariat and not a single punch.
func TestFlapsLateSecondPunchIsTheLariat(t *testing.T) {
	lariat := moveNamed(t, "01-grappler.json", "PP")
	s := flapMatch(t, 60)
	s.Advance([2]uint16{sim.InMP, 0})
	s.Advance([2]uint16{sim.InMP | sim.InHP, 0})
	if got := s.Players[0].MoveIndex; got != lariat {
		t.Errorf("move %d, want the lariat %d", got, lariat)
	}
}

// The lariat takes Relu out of a jump-in and Flap takes nothing.
func TestFlapsLariatBeatsAJumpIn(t *testing.T) {
	cs := loadRoster(t)
	full := [2]int32{cs[flap].Health, cs[relu].Health}

	s := flapMatch(t, 70)
	spun := false
	for f := range 90 {
		flapIn, reluIn := uint16(0), uint16(0)
		if f < 3 {
			reluIn = sim.InUp | sim.InLeft
		}
		// A deep jump-in: Relu presses HP on the way down.
		if s.Players[1].VY < 0 && s.Players[1].Y > 0 && s.Players[1].Y < sim.FromInt(50) {
			reluIn = sim.InHP
		}
		// Flap spins as Relu starts down within reach.
		if !spun && s.Players[1].VY < 0 && s.Players[1].X-s.Players[0].X < sim.FromInt(30) {
			flapIn, spun = sim.InMP|sim.InHP, true
		}
		s.Advance([2]uint16{flapIn, reluIn})
	}
	if !spun {
		t.Fatal("Relu never came down in front of Flap")
	}
	if s.Players[1].Health >= full[1] {
		t.Error("the lariat did not hit the jump-in")
	}
	if s.Players[0].Health < full[0] {
		t.Errorf("Flap took %d damage from the jump-in", full[0]-s.Players[0].Health)
	}
}

// Every hit of a lariat lands on an opponent in touch: the early ones do not push him out of the box.
func TestFlapsLariatLandsAllItsHits(t *testing.T) {
	for press, want := range map[uint16]int{sim.InMP | sim.InHP: 2, sim.InLP | sim.InMP | sim.InHP: 3} {
		s := flapMatch(t, 36)
		s.Players[0].Super = 3000
		hits, health := 0, s.Players[1].Health
		s.Advance([2]uint16{press, 0})
		for range 40 {
			s.Advance([2]uint16{0, 0})
			if s.Players[1].Health < health {
				hits, health = hits+1, s.Players[1].Health
			}
		}
		if hits != want {
			t.Errorf("press %#x landed %d hits, want %d", press, hits, want)
		}
	}
}

// The lariat's rear arm is drawn but barely hits: an opponent a body length behind is safe.
func TestFlapsLariatReachesLittleBehind(t *testing.T) {
	cs := loadRoster(t)
	for _, press := range []uint16{sim.InMP | sim.InHP, sim.InLP | sim.InMP | sim.InHP} {
		s := flapMatch(t, 120)
		s.Players[0].Super = 3000
		s.Advance([2]uint16{press, 0})
		s.Players[0].X, s.Players[1].X = 0, -sim.FromInt(40) // mid-stage, clear of the wall
		for range 30 {
			s.Advance([2]uint16{0, 0})
		}
		if s.Players[1].Health < cs[relu].Health {
			t.Errorf("press %#x hit Relu 40 behind Flap", press)
		}
	}
}

// The lariat is a high: Relu crouching in front goes under it.
func TestFlapsLariatGoesOverACrouch(t *testing.T) {
	cs := loadRoster(t)
	for _, press := range []uint16{sim.InMP | sim.InHP, sim.InLP | sim.InMP | sim.InHP} {
		s := flapMatch(t, 34)
		s.Players[0].Super = 3000
		for range 4 {
			s.Advance([2]uint16{0, sim.InDown})
		}
		s.Advance([2]uint16{press, sim.InDown})
		for range 30 {
			s.Advance([2]uint16{0, sim.InDown})
		}
		if s.Players[1].Health < cs[relu].Health {
			t.Errorf("press %#x hit Relu crouching", press)
		}
	}
}

// Every normal throw catches across the same gap, whoever throws whom (D221).
func TestNormalThrowsReachTheSame(t *testing.T) {
	loadRoster(t)
	reach := func(thrower, victim int32) sim.Fix {
		s := sim.NewMatch(thrower, victim)
		touching := (s.Pushbox(0).W + s.Pushbox(1).W) / 2
		far := sim.Fix(0)
		for gap := sim.Fix(0); gap < sim.FromInt(40); gap += sim.One {
			s := sim.NewMatch(thrower, victim)
			s.Players[0].X, s.Players[1].X = 0, touching+gap
			for i := 0; i < 12; i++ {
				s.Advance([2]uint16{sim.InLP | sim.InLK, 0})
			}
			if s.Players[1].State == sim.StateThrown {
				far = gap
			}
		}
		return far
	}
	want := reach(flap, relu)
	if want == 0 {
		t.Fatal("Flap's throw never caught Relu")
	}
	for _, pair := range [][2]int32{{flap, flap}, {relu, flap}, {relu, relu}} {
		if got := reach(pair[0], pair[1]); got != want {
			t.Errorf("%d throwing %d catches across %d, want %d", pair[0], pair[1], got>>sim.FracBits, want>>sim.FracBits)
		}
	}
}

// A whiffed big boot leaves the leg out, and a punch that cannot reach his body still punishes it.
func TestFlapsWhiffedBootIsPunishable(t *testing.T) {
	s := flapMatch(t, 70)
	full := [2]int32{s.Players[0].Health, s.Players[1].Health}
	for f := range 45 {
		in := [2]uint16{}
		if f == 0 {
			in[0] = sim.InHK
		}
		if f == 20 {
			in[1] = sim.InHP
		}
		s.Advance(in)
	}
	if s.Players[1].Health != full[1] {
		t.Fatal("the boot connected; the gap is too short to test a whiff")
	}
	if s.Players[0].Health == full[0] {
		t.Error("Relu's 5HP did not reach the leg of a whiffed 5HK")
	}
}

// Every grounded normal of Flap's still hits a crouching Relu in touch.
func TestFlapsNormalsHitACroucher(t *testing.T) {
	for _, stance := range []uint16{0, sim.InDown} {
		for _, button := range []uint16{sim.InLP, sim.InMP, sim.InHP, sim.InLK, sim.InMK, sim.InHK} {
			s := flapMatch(t, 32)
			full := s.Players[1].Health
			s.Advance([2]uint16{stance, sim.InDown})
			s.Advance([2]uint16{stance | button, sim.InDown})
			for range 20 {
				s.Advance([2]uint16{stance, sim.InDown})
			}
			if s.Players[1].Health == full {
				t.Errorf("stance %d button %d went over a crouching Relu", stance, button)
			}
		}
	}
}

// No timing of a grab after a blocked or landed normal beats a victim who holds up through the stun (D224).
func TestEveryTickGrabCanBeJumped(t *testing.T) {
	start := flapMatch(t, 32)
	start.Players[0].Super = 3000
	half := func(button uint16) []uint16 {
		return []uint16{sim.InRight, sim.InRight | sim.InDown, sim.InDown, sim.InDown | sim.InLeft, sim.InLeft | button}
	}
	quarter := []uint16{sim.InDown, sim.InDown | sim.InRight, sim.InRight}
	grabs := map[string][]uint16{
		"throw": {sim.InLP | sim.InLK}, "63214LP": half(sim.InLP), "63214HP": half(sim.InHP),
		"super": {quarter[0], quarter[1], quarter[2], quarter[0], quarter[1], quarter[2] | sim.InLK},
	}
	normals := map[string]uint16{
		"5LP": sim.InLP, "5MP": sim.InMP, "5LK": sim.InLK, "5MK": sim.InMK,
		"2LP": sim.InDown | sim.InLP, "2MP": sim.InDown | sim.InMP, "2LK": sim.InDown | sim.InLK, "2MK": sim.InDown | sim.InMK,
	}
	// tick presses the normal and, wait frames later, the grab; it reports whether the grab caught.
	tick := func(normal uint16, grab []uint16, wait int, guard uint16, jump bool) bool {
		s, touched := start, false
		for f := range 110 {
			in, foe := uint16(0), guard
			if f == 0 {
				in = normal
			} else if k := f - 1 - wait; k >= 0 && k < len(grab) {
				in = grab[k]
			}
			if touched && jump {
				foe = sim.InUp
			}
			s.Advance([2]uint16{in, foe})
			switch s.Players[1].State {
			case sim.StateThrown:
				// A light taken back for the throw never touched, so that is a plain throw.
				return touched
			case sim.StateHitstun, sim.StateBlockstun:
				touched = true
			}
		}
		return false
	}

	for _, guard := range []uint16{sim.InDown | sim.InRight, sim.InDown} {
		for name, normal := range normals {
			for id, grab := range grabs {
				caught := 0
				for wait := range 50 {
					if tick(normal, grab, wait, guard, true) {
						t.Errorf("%s then %s after %d frames caught a victim holding up (guard %d)", name, id, wait, guard)
					}
					if tick(normal, grab, wait, guard, false) {
						caught++
					}
				}
				// Still a threat to a victim who only blocks.
				if caught == 0 {
					t.Errorf("%s then %s never catches a victim who stands still (guard %d)", name, id, guard)
				}
			}
		}
	}
}

// linked plays player 0's presses, each wait frames after the one before, and returns the hits of the combo.
func linked(t *testing.T, char int32, gap int, steps []press) int32 {
	t.Helper()
	s := sim.NewMatch(char, 1-char)
	s.Players[0].X, s.Players[1].X = -sim.FromInt(gap/2), sim.FromInt(gap-gap/2)
	best := int32(0)
	for _, p := range append(steps, press{0, 60}) {
		for range p.wait {
			s.Advance([2]uint16{0, sim.InDown})
			best = max(best, s.Players[1].Combo)
		}
		s.Advance([2]uint16{p.in, sim.InDown})
		best = max(best, s.Players[1].Combo)
	}
	return best
}

// press is a button and how many empty frames come before it.
type press struct {
	in   uint16
	wait int
}

// The links both characters are built on land for at least two different waits each (D224).
func TestTheLinksLand(t *testing.T) {
	if err := Install(); err != nil {
		t.Fatal(err)
	}
	const pp = sim.InLP | sim.InMP
	for _, c := range []struct {
		name   string
		char   int32
		gap    int
		first  uint16
		second uint16
	}{
		{"Relu 5MP, 5LP", relu, 32, sim.InMP, sim.InLP},
		{"Relu 2LK, 5LP", relu, 32, sim.InDown | sim.InLK, sim.InLP},
		{"Relu 2LP, 5LP", relu, 32, sim.InDown | sim.InLP, sim.InLP},
		{"Flap 5MP, 5LP", flap, 32, sim.InMP, sim.InLP},
		{"Flap 5LP, PP", flap, 44, sim.InLP, pp},
		{"Flap 5MP, PP", flap, 44, sim.InMP, pp},
		{"Flap 5HP, PP", flap, 32, sim.InHP, pp},
	} {
		works := 0
		for wait := range 45 {
			if linked(t, c.char, c.gap, []press{{c.first, 0}, {c.second, wait}}) >= 2 {
				works++
			}
		}
		if works < 2 {
			t.Errorf("%s lands for %d waits, want at least 2", c.name, works)
		}
	}
}

// Flap's super is a throw and cannot follow a hit, so no normal of his may spend the meter on it (D224).
func TestFlapsNormalsDoNotCancelIntoHisSuper(t *testing.T) {
	c := &loadRoster(t)[flap]
	for m := range c.NumMoves {
		if mv := &c.Moves[m]; mv.Super == 0 && mv.CancelInto&sim.CancelSuper != 0 {
			t.Errorf("move %d cancels into the super", m)
		}
	}
}
