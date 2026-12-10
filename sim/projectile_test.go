package sim

import (
	"slices"
	"testing"
)

// fireball puts player 0 through QCF+LP and returns the state on the frame the projectile appears.
func fireball(t *testing.T) GameState {
	t.Helper()
	s := New()
	feed(&s, 2, 3)
	s.Advance([2]uint16{pad[6] | InLP, 0})
	if s.Players[0].MoveIndex != 2 {
		t.Fatalf("the fireball did not come out: move %d", s.Players[0].MoveIndex)
	}

	mv := &char().Moves[2]
	for s.Players[0].StateFrame < mv.Startup {
		s.Advance([2]uint16{0, 0})
	}
	return s
}

func live(s *GameState) int {
	n := 0
	for i := range s.Projectiles {
		if s.Projectiles[i].Active != 0 {
			n++
		}
	}
	return n
}

// mirror swaps left and right in a bitfield, so a test can give player 1 the same facing-relative
// input as player 0.
func mirror(bits uint16) uint16 {
	out := bits &^ (InLeft | InRight)
	if bits&InLeft != 0 {
		out |= InRight
	}
	if bits&InRight != 0 {
		out |= InLeft
	}
	return out
}

// The spawn frame is the move's first active frame.
func TestFireballSpawnsOnTheActiveFrame(t *testing.T) {
	s := New()
	feed(&s, 2, 3)
	s.Advance([2]uint16{pad[6] | InLP, 0})

	mv := &char().Moves[2]
	for f := int32(1); f < mv.Startup; f++ {
		if live(&s) != 0 {
			t.Fatalf("a projectile existed on move frame %d, before startup %d", f, mv.Startup)
		}
		s.Advance([2]uint16{0, 0})
	}
	if live(&s) != 1 {
		t.Fatalf("no projectile on the first active frame, %d live", live(&s))
	}

	pr := &s.Projectiles[0]
	if want := s.Players[0].X + mv.Proj.SpawnX; pr.X != want {
		t.Errorf("spawned at %d, want %d (owner + spawn offset)", pr.X, want)
	}
	if pr.Owner != 0 || pr.Move != 2 {
		t.Errorf("owner %d move %d, want 0 and 2", pr.Owner, pr.Move)
	}
}

func TestFireballHitsOnceAndIsSpent(t *testing.T) {
	s := fireball(t)
	mv := &char().Moves[2]
	full := s.Players[1].Health

	for range 200 {
		s.Advance([2]uint16{0, 0})
		if s.Players[1].Health != full {
			break
		}
	}

	if got := full - s.Players[1].Health; got != mv.Damage {
		t.Errorf("dealt %d damage, want %d", got, mv.Damage)
	}
	if s.Players[1].State != StateHitstun {
		t.Errorf("defender state %d, want hitstun", s.Players[1].State)
	}
	if live(&s) != 0 {
		t.Error("the fireball survived its own hit")
	}

	after := s.Players[1].Health
	for range 60 {
		s.Advance([2]uint16{0, 0})
	}
	if s.Players[1].Health != after {
		t.Error("something hit a second time after the projectile was spent")
	}
}

// A projectile connects through applyHit, so blocking works as it does for any special.
func TestFireballCanBeBlocked(t *testing.T) {
	s := fireball(t)
	full := s.Players[1].Health

	// Player 1 faces left, so holding right is holding back.
	for range 200 {
		s.Advance([2]uint16{0, InRight})
		if s.Players[1].State == StateBlockstun {
			break
		}
	}

	if s.Players[1].State != StateBlockstun {
		t.Fatalf("defender state %d, want blockstun", s.Players[1].State)
	}
	if got, want := full-s.Players[1].Health, char().Moves[2].Damage*BalanceOf().ChipPercent/100; got != want {
		t.Errorf("blocking cost %d health, want the chip (%d)", got, want)
	}
	if live(&s) != 0 {
		t.Error("a blocked fireball was not spent")
	}
}

// A full pool drops the new one.
func TestPoolIsBounded(t *testing.T) {
	s := New()
	mv := &char().Moves[2]

	for range MaxProjectiles + 2 {
		s.spawn(0, 2, mv)
	}
	if live(&s) != MaxProjectiles {
		t.Errorf("%d live, want the pool size %d", live(&s), MaxProjectiles)
	}
}

// Projectiles are state, so they roll back.
func TestProjectilesRollBack(t *testing.T) {
	sess := NewSession()
	for _, in := range [][2]uint16{{pad[2], 0}, {pad[3], 0}, {pad[6] | InLP, 0}} {
		sess.Advance(in)
	}
	for sess.State().Players[0].StateFrame < char().Moves[2].Startup {
		sess.Advance([2]uint16{0, 0})
	}

	spawnFrame := sess.Frame()
	at := sess.State().Projectiles[0]
	if at.Active == 0 {
		t.Fatal("no projectile to roll back")
	}

	for range 5 {
		sess.Advance([2]uint16{0, 0})
	}
	if sess.State().Projectiles[0].X == at.X {
		t.Fatal("the projectile did not move, so the rewind proves nothing")
	}

	if !sess.Rewind(spawnFrame) {
		t.Fatal("rewind refused")
	}
	if got := sess.State().Projectiles[0]; got != at {
		t.Errorf("after the rewind: %+v, want %+v", got, at)
	}
}

// Point blank, a projectile is born inside the defender and resolves on its spawn frame.
func TestHitstopOnTheSpawnFrameCannotRespawn(t *testing.T) {
	s := New()
	s.Players[1].X = FromInt(-30) // inside where the fireball appears

	feed(&s, 2, 3)
	s.Advance([2]uint16{pad[6] | InLP, 0})
	if s.Players[0].MoveIndex != 2 {
		t.Fatalf("the fireball did not come out: move %d", s.Players[0].MoveIndex)
	}

	mv := &char().Moves[2]
	full := s.Players[1].Health

	for range 30 {
		s.Advance([2]uint16{0, 0})
		if s.Players[1].Health != full {
			break
		}
	}

	if got := full - s.Players[1].Health; got != mv.Damage {
		t.Fatalf("dealt %d damage, want one hit of %d", got, mv.Damage)
	}
	if s.Hitstop == 0 {
		t.Fatal("no hitstop, so this is not the case being tested")
	}
	if s.Players[0].StateFrame != mv.Startup {
		t.Fatalf("state frame %d, want it parked on the spawn frame %d",
			s.Players[0].StateFrame, mv.Startup)
	}
	if live(&s) != 0 {
		t.Fatal("the fireball survived a hit it landed on its own spawn frame")
	}

	// Through the hitstop and out the far side of the move.
	after := s.Players[1].Health
	for range mv.Total() + 30 {
		s.Advance([2]uint16{0, 0})
		if n := live(&s); n != 0 {
			t.Fatalf("frame %d: %d projectile(s) appeared from the same input", s.Frame, n)
		}
	}
	if s.Players[1].Health != after {
		t.Errorf("health moved again: %d then %d", after, s.Players[1].Health)
	}
}

// bothFire has both players throw the fireball on the same frames, player 1 mirrored.
func bothFire(t *testing.T) GameState {
	t.Helper()
	s := New()
	for _, d := range []uint8{2, 3} {
		s.Advance([2]uint16{pad[d], mirror(pad[d])})
	}
	s.Advance([2]uint16{pad[6] | InLP, mirror(pad[6]) | InLP})
	for live(&s) < 2 {
		if s.Frame > 60 {
			t.Fatal("the two fireballs never both flew")
		}
		s.Advance([2]uint16{0, 0})
	}
	return s
}

func slotOf(s *GameState, owner int32) int {
	for i := range s.Projectiles {
		if s.Projectiles[i].Active != 0 && s.Projectiles[i].Owner == owner {
			return i
		}
	}
	return -1
}

func TestAProjectileSpawnsWithItsDurability(t *testing.T) {
	s := fireball(t)
	if got, want := s.Projectiles[0].Hits, char().Moves[2].Proj.Durability; got != want {
		t.Errorf("spawned with %d hits, want the spec's %d", got, want)
	}
}

// Two of the same strength meet, both go, and neither player is touched.
func TestEqualFireballsCancel(t *testing.T) {
	s := bothFire(t)
	full := [2]int32{s.Players[0].Health, s.Players[1].Health}

	clashed := false
	for range 120 {
		s.Advance([2]uint16{0, 0})
		clashed = clashed || s.Players[0].Events&EventClash != 0 && s.Players[1].Events&EventClash != 0
	}
	if !clashed {
		t.Error("no clash event on both owners")
	}
	if live(&s) != 0 {
		t.Errorf("%d fireballs survived meeting their equal", live(&s))
	}
	if s.Players[0].Health != full[0] || s.Players[1].Health != full[1] {
		t.Errorf("health went %v -> [%d %d]; a cancelled fireball hit somebody", full, s.Players[0].Health, s.Players[1].Health)
	}
}

// A stronger one spends a hit on the weaker, keeps flying, and lands.
func TestAStrongerFireballGoesThrough(t *testing.T) {
	s := bothFire(t)
	strong, weak := slotOf(&s, 0), slotOf(&s, 1)
	s.Projectiles[strong].Hits = 2
	full := s.Players[1].Health

	for s.Projectiles[weak].Active != 0 {
		if s.Frame > 200 {
			t.Fatal("the weaker fireball never met the stronger")
		}
		s.Advance([2]uint16{0, 0})
	}
	if s.Projectiles[strong].Active == 0 || s.Projectiles[strong].Hits != 1 {
		t.Fatalf("the stronger fireball is active=%d with %d hits, want flying on 1",
			s.Projectiles[strong].Active, s.Projectiles[strong].Hits)
	}

	for range 120 {
		s.Advance([2]uint16{0, 0})
		if s.Players[1].Health < full {
			return
		}
	}
	t.Error("the surviving fireball never hit player 1")
}

// withProj swaps the fixture fireball's flight for one test.
func withProj(t *testing.T, edit func(p *ProjectileSpec)) {
	t.Helper()
	c := char()
	saved := c.Moves[2].Proj
	t.Cleanup(func() { c.Moves[2].Proj = saved })
	edit(&c.Moves[2].Proj)
}

// A lobbed shot rises, falls under its own gravity, and is gone when it reaches the floor.
func TestALobbedProjectileArcsIntoTheFloor(t *testing.T) {
	withProj(t, func(p *ProjectileSpec) {
		p.Speed, p.SpeedY, p.Gravity = FromInt(1), FromInt(3), -One/4
		p.Life = 200
	})
	s := fireball(t)
	spawnY := s.Projectiles[0].Y

	peak := spawnY
	for s.Projectiles[0].Active != 0 {
		if s.Projectiles[0].Life < 100 {
			t.Fatal("the lob was still flying after 100 frames; gravity is not pulling it down")
		}
		peak = max(peak, s.Projectiles[0].Y)
		s.Advance([2]uint16{0, 0})
	}
	if peak <= spawnY {
		t.Errorf("peaked at %d, no higher than the spawn %d", peak, spawnY)
	}
	if s.Projectiles[0].Life <= 1 {
		t.Error("the lob ran out of life rather than landing")
	}
	if s.Projectiles[0].Y >= GroundY {
		t.Errorf("ended at y %d, above the floor", s.Projectiles[0].Y)
	}
}

// A shot straight up still mirrors its box by its owner's facing.
func TestAVerticalShotMirrorsByItsOwner(t *testing.T) {
	withProj(t, func(p *ProjectileSpec) {
		p.Speed, p.SpeedY = 0, FromInt(2)
		p.Box = Box{X: FromInt(4), Y: 0, W: FromInt(10), H: FromInt(10)}
	})
	s := bothFire(t)
	sp := &char().Moves[2].Proj
	for owner, facing := range [2]int32{1, -1} {
		pr := &s.Projectiles[slotOf(&s, int32(owner))]
		if got, want := s.ProjectileBox(slotOf(&s, int32(owner))), sp.Box.World(pr.X, pr.Y, facing); got != want {
			t.Errorf("player %d's box is %+v, want %+v", owner, got, want)
		}
	}
}

// A projectile with rehit hits on contact, then once per interval until its hits run out, and none
// of those hits uses up the juggle.
func TestAProjectileHitsAgainOnItsInterval(t *testing.T) {
	const rehit = 10
	hits := func(n int32) (frames []uint32, s GameState) {
		c := char()
		saved := *c
		defer func() { *c = saved }()
		mv := &c.Moves[2]
		mv.Proj.Speed, mv.Proj.Rehit, mv.Proj.Durability = One, n, 3
		mv.Knockbacks, mv.NumKnockbacks = [MaxKeyframes][2]Fix{{0, FromInt(3)}}, 1

		s = fireball(t)
		s.Players[1].X = s.Players[0].X + FromInt(60)
		for range 200 {
			before := s.Players[1].Health
			s.Advance([2]uint16{0, 0})
			if s.Players[1].Health < before {
				frames = append(frames, s.Frame)
			}
			if len(frames) == 3 && s.Players[1].Juggle != 0 {
				t.Fatalf("juggle = %d after three hits of one projectile", s.Players[1].Juggle)
			}
		}
		return frames, s
	}

	once, _ := hits(0)
	if len(once) != 1 {
		t.Fatalf("without rehit: %d hits, want 1", len(once))
	}
	got, s := hits(rehit)
	if len(got) != 3 || live(&s) != 0 {
		t.Fatalf("hits on %v with %d projectiles left, want 3 hits and none", got, live(&s))
	}
	if got[0] != once[0] {
		t.Errorf("first hit on frame %d, want contact on %d", got[0], once[0])
	}
	every := uint32(rehit + char().Moves[2].Hitstop)
	if got[1]-got[0] != every || got[2]-got[1] != every {
		t.Errorf("hits on %v, want one every %d frames", got, every)
	}
}

// Once its interval is over, the projectile hits on the frame it is touched, not on a fixed beat.
func TestAProjectileHitsAsSoonAsItMay(t *testing.T) {
	c := char()
	saved := *c
	t.Cleanup(func() { *c = saved })
	mv := &c.Moves[2]
	mv.Proj.Speed, mv.Proj.Rehit, mv.Proj.Durability, mv.Hitstop = 0, 10, 3, 0

	for away := 11; away < 22; away++ {
		s := fireball(t)
		pr := &s.Projectiles[slotOf(&s, 0)]
		inside, outside := pr.X, pr.X+FromInt(90)
		step := func(x Fix) bool {
			before := s.Players[1].Health
			s.Players[1].X, s.Players[1].VX = x, 0
			s.Advance([2]uint16{0, 0})
			return s.Players[1].Health < before
		}
		if !step(inside) {
			t.Fatal("no hit on contact")
		}
		for range away {
			step(outside)
		}
		if !step(inside) {
			t.Errorf("touched %d frames after the first hit and missed", away+1)
		}
	}
}

// The hits of one projectile walk through the move's knockbacks like the hits of a punch.
func TestAProjectileLaunchesPerHit(t *testing.T) {
	c := char()
	saved := *c
	t.Cleanup(func() { *c = saved })
	mv := &c.Moves[2]
	mv.Proj.Speed, mv.Proj.Rehit, mv.Proj.Durability, mv.Hitstop = 0, 5, 3, 0
	mv.Knockbacks, mv.NumKnockbacks = [MaxKeyframes][2]Fix{{0, FromInt(2)}, {0, FromInt(3)}, {0, FromInt(5)}}, 3

	s := fireball(t)
	s.Players[1].X = s.Projectiles[slotOf(&s, 0)].X
	var got []Fix
	for range 40 {
		before := s.Players[1].Health
		s.Advance([2]uint16{0, 0})
		if s.Players[1].Health < before {
			got = append(got, s.Players[1].VY)
		}
	}
	if want := []Fix{FromInt(2), FromInt(3), FromInt(5)}; !slices.Equal(got, want) {
		t.Errorf("launched at %v, want %v", got, want)
	}
}
