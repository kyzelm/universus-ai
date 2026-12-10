package sim

// Projectiles.

// MaxProjectiles is the pool for the whole match, both players.
const MaxProjectiles = 4

// Projectile is one thing in flight.
type Projectile struct {
	// Active is 0 for a free slot.
	Active int32

	Owner int32
	// Move indexes the owner's move list.
	Move int32

	X, Y   Fix
	VX, VY Fix
	// Facing is the owner's at spawn, so the box mirrors even for a shot with no horizontal speed.
	Facing int32
	Life   int32
	// Hits is the durability left: one is lost per enemy projectile met per frame.
	Hits int32
	// Wait is the frames until a projectile with Rehit may hit again.
	Wait int32
}

// spec is the projectile data of the move that fired it.
func (s *GameState) spec(pr *Projectile) *ProjectileSpec {
	c := CharacterAt(s.Players[pr.Owner].Char)
	if pr.Move < 0 || pr.Move >= c.NumMoves {
		return nil
	}
	return &c.Moves[pr.Move].Proj
}

// ProjectileBox is the world-space hitbox of slot i, or an empty box if the slot is free.
func (s *GameState) ProjectileBox(i int) Box {
	pr := &s.Projectiles[i]
	if pr.Active == 0 {
		return Box{}
	}
	sp := s.spec(pr)
	if sp == nil {
		return Box{}
	}
	return sp.Box.World(pr.X, pr.Y, pr.Facing)
}

// advanceProjectiles is step 5: move what is in flight, expire it, spawn what this frame's moves
// produce, then let enemy projectiles wear each other down.
func (s *GameState) advanceProjectiles() {
	for i := range s.Projectiles {
		pr := &s.Projectiles[i]
		if pr.Active == 0 {
			continue
		}

		// Gravity before moving, the order a fighter's integrate uses.
		if sp := s.spec(pr); sp != nil {
			pr.VY += sp.Gravity
		}
		pr.X += pr.VX
		pr.Y += pr.VY
		pr.Life--
		pr.Wait = max(pr.Wait-1, 0)

		// Out of life, past either wall, or into the floor; a zoomed-out view shows past the camera (D141).
		// ponytail: no ceiling; a shot that leaves the top is ended by its life.
		if pr.Life <= 0 || pr.X < -balance.StageHalfWidth || pr.X > balance.StageHalfWidth || pr.Y < GroundY {
			pr.Active = 0
		}
	}

	for i := range s.Players {
		p := &s.Players[i]
		mv := p.move()
		// The spawn frame is the move's first active frame, which is data the move already carries.
		if mv == nil || !mv.Proj.Exists() || p.StateFrame != mv.Startup {
			continue
		}
		s.spawn(int32(i), p.MoveIndex, mv)
	}

	// After spawning, so a fireball thrown into one already there meets it; before hit detection, so
	// one that is spent here cannot also hit.
	s.clashProjectiles()
}

// clashProjectiles costs every overlapping pair of enemy projectiles a hit each, finding all the
// pairs before spending any so slot order cannot pick a survivor.
func (s *GameState) clashProjectiles() {
	var boxes [MaxProjectiles]Box
	for i := range s.Projectiles {
		boxes[i] = s.ProjectileBox(i)
	}

	var spent [MaxProjectiles]int32
	for i := range s.Projectiles {
		for j := i + 1; j < MaxProjectiles; j++ {
			if boxes[i].Empty() || boxes[j].Empty() || s.Projectiles[i].Owner == s.Projectiles[j].Owner {
				continue
			}
			if boxes[i].Overlaps(boxes[j]) {
				spent[i]++
				spent[j]++
			}
		}
	}

	for i := range s.Projectiles {
		pr := &s.Projectiles[i]
		if spent[i] == 0 {
			continue
		}
		s.Players[pr.Owner].Events |= EventClash
		pr.Hits -= spent[i]
		if pr.Hits <= 0 {
			pr.Active = 0
		}
	}
}

// spawn puts a projectile in the first free slot.
func (s *GameState) spawn(owner, move int32, mv *Move) {
	p := &s.Players[owner]

	for i := range s.Projectiles {
		pr := &s.Projectiles[i]
		if pr.Active != 0 {
			continue
		}
		*pr = Projectile{
			Active: 1,
			Owner:  owner,
			Move:   move,
			X:      p.X + p.forward(mv.Proj.SpawnX),
			Y:      p.Y + mv.Proj.SpawnY,
			VX:     p.forward(mv.Proj.Speed),
			VY:     mv.Proj.SpeedY,
			Facing: p.Facing,
			Life:   mv.Proj.Life,
			Hits:   mv.Proj.Durability,
		}
		p.Events |= EventFireball
		return
	}
}

// resolveProjectiles is the projectile half of steps 6 and 7.
func (s *GameState) resolveProjectiles(in [2]uint16) {
	var hurts [MaxBoxes]Box

	for i := range s.Projectiles {
		pr := &s.Projectiles[i]
		if pr.Active == 0 {
			continue
		}

		defender := int(1 - pr.Owner)
		box := s.ProjectileBox(i)
		if box.Empty() {
			continue
		}

		n := s.Hurtboxes(defender, &hurts)
		for d := int32(0); d < n; d++ {
			if !box.Overlaps(hurts[d]) {
				continue
			}
			c := CharacterAt(s.Players[pr.Owner].Char)
			mv := &c.Moves[pr.Move]
			// A fireball obeys the juggle limit like anything else, and obeys it *before* it is
			// spent.
			if s.juggled(defender, mv) {
				break
			}
			if pr.Wait > 0 {
				break // between hits
			}
			s.applyHit(int(pr.Owner), defender, mv, mv.Proj.Durability-pr.Hits+1, in[defender])
			pr.Hits--
			pr.Wait = mv.Proj.Rehit
			if pr.Wait == 0 || pr.Hits <= 0 {
				pr.Active = 0
			}
			break
		}
	}
}
