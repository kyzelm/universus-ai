package sim

import "testing"

// Move-driven velocity.

// The arc is not authored.
func TestALaunchingMoveRisesAndLands(t *testing.T) {
	s := New()
	s.Advance([2]uint16{InHP, 0})
	if s.Players[0].MoveIndex != 3 {
		t.Fatalf("the launcher did not come out: move %d", s.Players[0].MoveIndex)
	}

	mv := &char().Moves[3]
	peak, airborne := Fix(0), 0

	for range mv.Total() {
		s.Advance([2]uint16{0, 0})
		p := &s.Players[0]
		if p.Y > peak {
			peak = p.Y
		}
		if p.Y > GroundY {
			airborne++
		}
	}

	if peak <= 0 {
		t.Fatal("never left the ground")
	}
	if airborne < 10 {
		t.Errorf("airborne for %d frames, want an actual arc", airborne)
	}
	if got := s.Players[0].Y; got != GroundY {
		t.Errorf("ended at Y = %d, want back on the ground", got)
	}
	if s.Players[0].State == StateAttack {
		t.Error("the move outlasted its own recovery")
	}
}

// A move that runs out while the character is still in the air hands over to StateAir.
func TestAMoveEndingInTheAirFallsOutIntoAJump(t *testing.T) {
	s := New()
	s.Advance([2]uint16{InHK, 0}) // total 6 frames, ~32 frames of airtime

	for range char().Moves[4].Total() {
		s.Advance([2]uint16{0, 0})
	}

	p := &s.Players[0]
	if p.Y <= GroundY {
		t.Fatalf("setup: back on the ground at Y = %d before the move ended", p.Y)
	}
	if p.State != StateAir {
		t.Fatalf("state %d after the move ended in the air, want StateAir", p.State)
	}

	// Being in StateAir rather than idle is what keeps the ground options off.
	s.Advance([2]uint16{pad[8], 0})
	if got := s.Players[0].State; got != StateAir {
		t.Errorf("holding up in mid-air put the player in state %d, want a second jump to be impossible", got)
	}

	for range 60 {
		s.Advance([2]uint16{0, 0})
		if s.Players[0].State == StateIdle {
			return
		}
	}
	t.Error("never landed")
}

// A move with a stop frame travels until it and stands still after, in both facings.
func TestAMoveStopsAtItsStopFrame(t *testing.T) {
	c := char()
	saved := *c
	t.Cleanup(func() { *c = saved })
	c.Moves[0].LaunchVX = FromInt(2)

	for _, stop := range []int32{3, 0} {
		c.Moves[0].Stop = stop
		for _, flip := range []bool{false, true} {
			s := facing(80)
			if flip {
				s.Players[0].X, s.Players[1].X = s.Players[1].X, s.Players[0].X
				s.Players[0].Facing, s.Players[1].Facing = -1, 1
			}
			start, fwd := s.Players[0].X, s.Players[0].Facing
			s.Advance([2]uint16{InLP, 0})
			var atStop Fix
			last := s.Players[0].X
			for s.Players[0].State == StateAttack {
				if s.Players[0].StateFrame == stop {
					atStop = s.Players[0].X
				}
				last = s.Players[0].X
				s.Advance([2]uint16{0, 0})
			}
			if (atStop-start)*Fix(fwd) <= 0 && stop > 0 {
				t.Errorf("stop %d flip %v: did not travel forward before the stop", stop, flip)
			}
			if stop > 0 && last != atStop {
				t.Errorf("stop %d flip %v: moved from %d to %d after the stop frame", stop, flip, atStop, last)
			}
			if stop == 0 && (last-start)*Fix(fwd) <= FromInt(2*int(c.Moves[0].Total()-2)) {
				t.Errorf("no stop flip %v: travelled only %d", flip, last-start)
			}
		}
	}
}
