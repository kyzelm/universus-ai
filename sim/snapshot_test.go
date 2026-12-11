package sim

import "testing"

func u32(b []byte) uint32 {
	return uint32(b[0]) | uint32(b[1])<<8 | uint32(b[2])<<16 | uint32(b[3])<<24
}

func i32(b []byte) int32 { return int32(u32(b)) }

// The layout is a contract with the TypeScript reader, which has no way to check it.
func TestSnapshotLayout(t *testing.T) {
	s := New()
	s.Frame = 0x01020304
	s.Hitstop = 7
	s.CamX = FromInt(-60)
	s.Players[0].X = FromInt(-25)
	s.Players[0].Y = FromInt(10)
	s.Players[1].Health = 4321
	s.Players[1].HasHit = 2
	s.Phase = PhaseRoundEnd
	s.Timer = 1234
	s.Wins = [2]int32{1, 0}
	s.RoundWinner = 0
	s.Winner = RoundNobody

	b := make([]byte, SnapshotSize)
	s.WriteSnapshot(b)

	if got := u32(b); got != 0x01020304 {
		t.Errorf("frame = %#x", got)
	}
	if got := i32(b[4:]); got != int32(FromInt(-60)) {
		t.Errorf("camX = %d", got)
	}
	if got := i32(b[8:]); got != 7 {
		t.Errorf("hitstop = %d", got)
	}

	for _, f := range []struct {
		name string
		at   int
		want int32
	}{
		{"phase", 12, PhaseRoundEnd},
		{"timer", 16, 1234},
		{"wins[0]", 20, 1},
		{"wins[1]", 24, 0},
		{"round winner", 28, 0},
		{"match winner", 32, RoundNobody},
	} {
		if got := i32(b[f.at:]); got != f.want {
			t.Errorf("%s at offset %d = %d, want %d", f.name, f.at, got, f.want)
		}
	}

	p0 := b[headerSize:]
	if got := i32(p0); got != int32(FromInt(-25)) {
		t.Errorf("p0 X = %d", got)
	}
	if got := i32(p0[4:]); got != int32(FromInt(10)) {
		t.Errorf("p0 Y = %d", got)
	}
	if got := i32(p0[8:]); got != 1 {
		t.Errorf("p0 facing = %d", got)
	}
	if got := i32(p0[12:]); got != -1 {
		t.Errorf("p0 move index = %d, want -1 when not attacking", got)
	}

	p1 := b[headerSize+PlayerSnapshotSize:]
	if got := i32(p1[8:]); got != -1 {
		t.Errorf("p1 facing = %d, want -1", got)
	}
	if got := i32(p1[24:]); got != 4321 {
		t.Errorf("p1 health = %d", got)
	}
	if got := i32(p1[44:]); got != 2 {
		t.Errorf("p1 hasHit = %d, want 2", got)
	}
}

// The buffer is reused every frame, so a frame with fewer boxes than the last must not leave the
// previous frame's values behind for the view to find.
func TestSnapshotLeavesNoStaleBoxes(t *testing.T) {
	b := make([]byte, SnapshotSize)

	// A frame with a live hitbox.
	s := New()
	s.Advance([2]uint16{InLP, 0})
	for s.Players[0].StateFrame < char().Moves[0].Startup {
		s.Advance([2]uint16{0, 0})
	}
	s.WriteSnapshot(b)

	hitOff := headerSize + 68 + MaxBoxes*boxSize
	if u32(b[hitOff:]) == 0 {
		t.Fatal("setup: expected a hitbox")
	}

	// ...then an idle frame, into the same buffer.
	idle := New()
	idle.WriteSnapshot(b)

	if got := u32(b[hitOff:]); got != 0 {
		t.Errorf("hit count = %d after an idle frame", got)
	}
	for i, c := range b[hitOff+4 : hitOff+4+MaxBoxes*boxSize] {
		if c != 0 {
			t.Fatalf("hitbox byte %d is %#x: last frame's box is still there", i, c)
		}
	}
}

// The view draws projectiles from the snapshot like everything else, so they have to be in it.
func TestSnapshotCarriesProjectiles(t *testing.T) {
	b := make([]byte, SnapshotSize)

	s := New()
	s.WriteSnapshot(b)
	if got := u32(b[projOffset:]); got != 0 {
		t.Errorf("idle frame reports %d projectiles", got)
	}

	feed(&s, 2, 3)
	s.Advance([2]uint16{pad[6] | InLP, 0})
	for s.Players[0].StateFrame < char().Moves[2].Startup {
		s.Advance([2]uint16{0, 0})
	}
	s.WriteSnapshot(b)

	if got := u32(b[projOffset:]); got != 1 {
		t.Fatalf("%d projectiles in the snapshot, want 1", got)
	}
	if w := i32(b[projOffset+4+8:]); w <= 0 {
		t.Errorf("projectile box has width %d", w)
	}
	if got, want := i32(b[projOffset+4:]), int32(s.ProjectileBox(0).X); got != want {
		t.Errorf("box X = %d, want %d", got, want)
	}

	// The view picks the sprite by whose move it is and mirrors it, so those cross as well.
	pr := &s.Projectiles[0]
	pr.Owner, pr.Facing = 1, -1
	s.WriteSnapshot(b)
	for i, want := range []int32{1, pr.Move, -1} {
		if got := i32(b[projOffset+4+boxSize+i*4:]); got != want {
			t.Errorf("owner, move, facing: field %d = %d, want %d", i, got, want)
		}
	}
}
