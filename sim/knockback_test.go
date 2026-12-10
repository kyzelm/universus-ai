package sim

import "testing"

// The fixture's anti-air launcher and the button that selects it.
const (
	launcherIndex = int32(12)
	launcherInput = InLK
)

// strike presses p0 until the move it selects lands on player 1, and returns the state on the frame
// of the connect.
func strike(t *testing.T, gap int, p0, p1 uint16) GameState {
	t.Helper()

	s := facing(gap)
	for range 60 {
		s.Advance([2]uint16{p0, p1})
		switch s.Players[1].State {
		case StateHitstun, StateBlockstun:
			return s
		}
	}
	t.Fatal("the move never connected")
	return GameState{}
}

// pushStep advances until player 1's position changes, and returns the state and how far they
// moved.
func pushStep(t *testing.T, s *GameState) Fix {
	t.Helper()

	for range 30 {
		before := s.Players[1].X
		s.Advance([2]uint16{0, 0})
		if d := s.Players[1].X - before; d != 0 {
			return d
		}
	}
	t.Fatal("the defender never moved")
	return 0
}

// A hit moves the defender.
func TestAHitPushesTheDefenderAway(t *testing.T) {
	s := strike(t, 40, InLP, 0)

	if got := pushStep(t, &s); got != balance.KnockbackHit {
		t.Errorf("first frame of pushback moved %v, want the balance value %v", got, balance.KnockbackHit)
	}
	// Half of it left the next frame: the fixture keeps 50%.
	if got, want := pushStep(t, &s), balance.KnockbackHit/2; got != want {
		t.Errorf("second frame moved %v, want %v", got, want)
	}
}

// A hit turns the defender to face the attacker, even one that cannot turn itself (D158).
func TestAHitTurnsTheDefenderToTheAttacker(t *testing.T) {
	s := facing(40)
	// Stunned with its back to player 0, as after a cross-up.
	p := &s.Players[1]
	p.State, p.Stun, p.Facing = StateHitstun, 60, 1
	for range 60 {
		s.Advance([2]uint16{InLP, 0})
		if s.Players[0].HasHit != 0 {
			break
		}
	}
	if s.Players[0].HasHit == 0 {
		t.Fatal("the jab never connected")
	}
	if got := s.Players[1].Facing; got != -1 {
		t.Errorf("the defender faces %d after the hit, want -1, toward the attacker", got)
	}
}

// The corner rule, and the reason pushback is worth having at all.
func TestTheCornerPushesTheAttackerBack(t *testing.T) {
	s := facing(40)
	// Player 1's pushbox is 12 wide either side, so this is exactly the wall.
	s.Players[1].X = balance.StageHalfWidth - FromInt(12)
	s.Players[0].X = s.Players[1].X - FromInt(40)
	// Teleported, so move the camera with them or its edge is the wall.
	s.updateCamera()

	for range 60 {
		s.Advance([2]uint16{InLP, 0})
		if s.Players[1].State == StateHitstun {
			break
		}
	}
	if s.Players[1].State != StateHitstun {
		t.Fatal("the jab never connected")
	}

	wall, attacker := s.Players[1].X, s.Players[0].X
	for range 30 {
		s.Advance([2]uint16{0, 0})
		if s.Players[0].X != attacker {
			break
		}
	}

	if s.Players[1].X != wall {
		t.Errorf("the cornered defender moved to %v from %v, but the wall is behind them", s.Players[1].X, wall)
	}
	if got, want := attacker-s.Players[0].X, balance.KnockbackHit; got != want {
		t.Errorf("the attacker was pushed back %v, want the whole eaten push %v", got, want)
	}
}

// A launcher is a knockback with a vertical component and nothing else.
func TestALauncherPutsTheDefenderInTheAir(t *testing.T) {
	s := strike(t, 40, launcherInput, 0)
	if s.Players[0].MoveIndex != launcherIndex {
		t.Fatalf("standing LK gave move %d, want the launcher %d", s.Players[0].MoveIndex, launcherIndex)
	}

	if got, want := s.Players[1].VY, char().Moves[launcherIndex].Knockbacks[0][1]; got != want {
		t.Fatalf("the defender's vertical velocity is %v, want the move's %v", got, want)
	}

	airborne := false
	for range 20 {
		s.Advance([2]uint16{0, 0})
		if s.Players[1].Airborne() {
			airborne = true
			break
		}
	}
	if !airborne {
		t.Fatal("the launcher left the defender on the ground")
	}
}

// airborne puts player 1 in the air with n juggle hits already on them, still rising so they are
// still up there when the follow-up lands.
func airborne(n int32) GameState {
	s := facing(40)
	s.Players[1].enter(StateAir)
	s.Players[1].Y = FromInt(10)
	s.Players[1].VY = FromInt(4)
	s.Players[1].Juggle = n
	return s
}

// The limit refuses the connect.
func TestAMoveRefusesToConnectAtTheJuggleLimit(t *testing.T) {
	for _, tc := range []struct {
		name string
		n    int32
		want bool
	}{
		{"one hit below the limit", balance.JuggleLimit - 1, true},
		{"at the limit", balance.JuggleLimit, false},
		{"past it", balance.JuggleLimit + 1, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			s := airborne(tc.n)
			hit := false
			for range 20 {
				s.Advance([2]uint16{launcherInput, 0})
				if s.Players[1].State == StateHitstun {
					hit = true
					break
				}
			}
			if hit != tc.want {
				t.Errorf("the follow-up connected: %v, want %v", hit, tc.want)
			}
		})
	}
}

// A move can name its own block push, and a negative one pulls.
func TestABlockCanPull(t *testing.T) {
	c := char()
	saved := *c
	t.Cleanup(func() { *c = saved })
	c.Moves[0].BlockPush = -FromInt(2)

	s := strike(t, 40, InLP, InRight)
	if s.Players[1].State != StateBlockstun {
		t.Fatal("setup: the jab was not blocked")
	}
	if got := pushStep(t, &s); got != -FromInt(2) {
		t.Errorf("first frame moved %v, want 2 units toward the attacker", got)
	}
}

// Every hit of a move has its own knockback, and the last one listed repeats.
func TestKnockbackPerHit(t *testing.T) {
	m := Move{Knockbacks: [MaxKeyframes][2]Fix{{One, 0}, {2 * One, 3 * One}}, NumKnockbacks: 2}
	for _, tc := range []struct {
		hit    int32
		vx, vy Fix
	}{{1, One, 0}, {2, 2 * One, 3 * One}, {3, 2 * One, 3 * One}} {
		if vx, vy := m.Knockback(tc.hit, false); vx != tc.vx || vy != tc.vy {
			t.Errorf("hit %d gives (%d, %d), want (%d, %d)", tc.hit, vx, vy, tc.vx, tc.vy)
		}
	}
	if vx, vy := m.Knockback(2, true); vx != balance.KnockbackBlock || vy != 0 {
		t.Errorf("blocked gives (%d, %d), want the balance default", vx, vy)
	}
	if vx, _ := new(Move).Knockback(1, false); vx != balance.KnockbackHit {
		t.Errorf("a move that lists none gives %d, want the balance default", vx)
	}
}
