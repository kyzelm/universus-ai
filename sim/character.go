package sim

import (
	"fmt"
	"strings"
)

// Character data: frame data, damage, boxes and speeds.

// Fixed caps. Static data, so generous is free — but bounded, because a loader that can grow these
// is a loader that can produce two different sims.
const (
	MaxCharacters = 4
	MaxMoves      = 32
	MaxKeyframes  = 8
	MaxBoxes      = 4
)

// Attack levels: what must be done to block it.
const (
	LevelMid = iota
	LevelHigh
	LevelLow
	LevelOverhead
)

// Cancel categories — the bitmask a move carries saying what it may be cancelled into once it has
// connected (03 Game Design/Combat System.md, D34).
const (
	CancelChain   uint16 = 1 << 0 // another normal
	CancelSpecial uint16 = 1 << 1
	CancelSuper   uint16 = 1 << 2

	// CancelTarget is a target combo.
	CancelTarget uint16 = 1 << 3
)

// After is a bitmask over move indices, so the move list must fit in it.
const _ = uint32(1) << (MaxMoves - 1)

// Stances a move can be performed from.
const (
	StanceStand = iota
	StanceCrouch
	StanceAir
)

// Box is an axis-aligned rectangle in character-local space.
type Box struct {
	X, Y, W, H Fix
}

// UnmarshalJSON reads [x, y, w, h].
func (b *Box) UnmarshalJSON(raw []byte) error {
	parts := strings.Split(strings.Trim(strings.TrimSpace(string(raw)), "[]"), ",")
	dst := [...]*Fix{&b.X, &b.Y, &b.W, &b.H}
	if len(parts) != len(dst) {
		return fmt.Errorf("sim: box %s wants [x, y, w, h]", raw)
	}
	for i, p := range parts {
		if err := dst[i].UnmarshalJSON([]byte(strings.TrimSpace(p))); err != nil {
			return err
		}
	}
	if b.Empty() {
		return fmt.Errorf("sim: box %s has no area", raw)
	}
	return nil
}

// Empty reports a box that should not participate in collision.
func (b Box) Empty() bool { return b.W <= 0 || b.H <= 0 }

// World places a local box at a world position for a given facing.
func (b Box) World(x, y Fix, facing int32) Box {
	if facing < 0 {
		// Forward is -x, so the box reflects about the character's own origin.
		return Box{X: x - b.X - b.W, Y: y + b.Y, W: b.W, H: b.H}
	}
	return Box{X: x + b.X, Y: y + b.Y, W: b.W, H: b.H}
}

// Overlaps is rectangle intersection on integers.
func (b Box) Overlaps(o Box) bool {
	if b.Empty() || o.Empty() {
		return false
	}
	return b.X < o.X+o.W && o.X < b.X+b.W &&
		b.Y < o.Y+o.H && o.Y < b.Y+b.H
}

// Keyframe is the box set from its frame until the next keyframe.
type Keyframe struct {
	Frame   int32
	NumHurt int32
	NumHit  int32

	// HitNum is which hit of a multi-hit move these hitboxes are, 1-based and non-decreasing
	// through the move.
	HitNum int32
	Hurt   [MaxBoxes]Box
	Hit    [MaxBoxes]Box
}

// HitNumber is HitNum with the zero value read as the first hit.
func (k *Keyframe) HitNumber() int32 { return max(k.HitNum, 1) }

// ProjectileSpec is the projectile a move fires, if it fires one.
type ProjectileSpec struct {
	// Speed is forward units per frame, SpeedY upward units per frame at spawn.
	Speed, SpeedY Fix
	// Gravity is added to the vertical speed every frame, negative like a fighter's; 0 flies straight.
	Gravity Fix
	Life    int32

	// Spawn is where it appears, relative to the owner's origin and mirrored by their facing.
	SpawnX, SpawnY Fix
	Box            Box

	// Durability is how many enemy projectiles it can meet before it is gone.
	Durability int32

	// Rehit is the frames between hits of a projectile that hits until its durability runs out, or
	// 0 for one that hits once.
	Rehit int32
}

// Exists reports whether the move fires a projectile at all.
func (p *ProjectileSpec) Exists() bool { return p.Life > 0 }

// Move is an attack: three integers and box data, per the design note.
type Move struct {
	Startup  int32
	Active   int32
	Recovery int32

	Damage    int32
	Hitstun   int32
	Blockstun int32
	Hitstop   int32

	Level  int32
	Stance int32

	// Button is the set of buttons the move reads and Need how many of them must be down, 0 for
	// all.
	Button uint16
	Need   int32

	// Motion is the directional sequence the move requires, or MotionNone for a normal.
	Motion Motion

	// LaunchVX and LaunchVY are the velocity the move gives the character on its first frame,
	// forward-relative.
	// ponytail: one impulse per move, not per keyframe.
	LaunchVX, LaunchVY Fix

	// Stop is the move frame from which a grounded move stands still, 0 for never.
	Stop int32

	// Knockbacks is the velocity [x, y] each hit of the move gives the defender, forward-relative: one
	// entry per hit, the last one repeating, none for the balance default.
	Knockbacks    [MaxKeyframes][2]Fix
	NumKnockbacks int32

	// BlockPush replaces the balance block pushback when set; negative pulls the defender in.
	BlockPush Fix

	// JuggleLimit is the juggle count at or above which this move refuses to connect with an
	// airborne defender.
	JuggleLimit int32

	// Landing is the recovery owed on touchdown by a move that was still in the air when it ended.
	Landing int32

	// InvulnStart and InvulnEnd bound the frames on which the move has no hurtboxes at all, in the
	// move's own frames and half-open.
	// ponytail: one window, whole-body.
	InvulnStart, InvulnEnd int32

	// Knockdown marks a move that puts the defender on the floor when its hitstun runs out.
	Knockdown int32

	// Throw marks a throw: unblockable, refused against anyone airborne, in stun or backdashing, and escapable
	// by teching (03 Game Design/Movement and Defense.md).
	Throw int32
	// ThrowDistance is where a throw holds its victim, in front of the thrower's feet (D156).
	ThrowDistance Fix
	// ThrowTime is how many frames longer both fighters are in a throw that connected, so a long slam leaves the
	// advantage alone, and ThrowHits the frames after the catch on which the victim hits the floor, each taking its
	// share of the damage; none takes it all on the catch (D213).
	ThrowTime int32
	ThrowHits [MaxThrowHits]int32

	// Meter is the move's cost in super meter units: an EX special or a super.
	Meter int32

	// Armor is how many hits the move absorbs while it is coming out.
	// ponytail: armour covers startup and the active frames, and the recovery is exposed.
	Armor int32

	// Super is 1 for the character's super.
	Super int32

	// CancelInto is the set of categories this move may be cancelled into once it has connected —
	// zero for the moves that do not cancel, which is the default and the majority.
	CancelInto uint16

	// Special marks a move that counts as a special without a motion: a follow-up of one, or a two-of-a-kind press.
	Special int32

	// After makes the move a follow-up.
	After uint32

	// Whiff lets the follow-up come out whether or not the source connected.
	Whiff int32

	// Hold makes the follow-up ask for its buttons to be down rather than freshly pressed.
	Hold int32

	// WindowStart and WindowEnd bound the source frames the follow-up may come out on, half-open.
	WindowStart, WindowEnd int32

	// Dir is the facing-relative numpad direction the follow-up's button must be pressed with, or 0
	// for none.
	// ponytail: follow-ups only.
	Dir uint8

	NumKeys int32
	Keys    [MaxKeyframes]Keyframe

	// Proj is the projectile this move fires, if any.
	Proj ProjectileSpec
}

// IsSpecial reports a special, EX or super, or a follow-up of one.
func (m *Move) IsSpecial() bool { return m.Motion != MotionNone || m.Special != 0 }

// IsThrow reports a throw.
func (m *Move) IsThrow() bool { return m.Throw != 0 }

// KnocksDown reports a move that ends with the defender on the ground.
func (m *Move) KnocksDown() bool { return m.Knockdown != 0 }

// presses is how many of Button's bits must be down.
func (m *Move) presses() int32 {
	if m.Need > 0 {
		return m.Need
	}
	return count(m.Button)
}

// Armored reports a move that absorbs hits on the way out.
func (m *Move) Armored() bool { return m.Armor > 0 }

// Category is the cancel category the move *is*, as opposed to the ones it cancels into.
func (m *Move) Category() uint16 {
	if m.After != 0 {
		return CancelTarget
	}
	if m.Super != 0 {
		return CancelSuper
	}
	if m.IsSpecial() {
		return CancelSpecial
	}
	return CancelChain
}

// Launches reports whether the move sets its own velocity.
func (m *Move) Launches() bool { return m.LaunchVX != 0 || m.LaunchVY != 0 }

// Invulnerable reports whether the move is invulnerable on the given frame of itself.
func (m *Move) Invulnerable(frame int32) bool {
	return frame >= m.InvulnStart && frame < m.InvulnEnd
}

// Total is the move's full duration in frames.
func (m *Move) Total() int32 { return m.Startup + m.Active + m.Recovery }

// Advantage values are computed, never authored.

// OnHit is the frame advantage when the move connects on its first active frame.
func (m *Move) OnHit() int32 { return m.Hitstun - (m.Active - 1 + m.Recovery) }

// OnBlock is the same for a blocked hit.
func (m *Move) OnBlock() int32 { return m.Blockstun - (m.Active - 1 + m.Recovery) }

// BoxesAt returns the box set in effect on the given frame of the move.
func (m *Move) BoxesAt(frame int32) *Keyframe {
	var cur *Keyframe
	for i := int32(0); i < m.NumKeys; i++ {
		if m.Keys[i].Frame > frame {
			break
		}
		cur = &m.Keys[i]
	}
	return cur
}

// Character is one fighter's complete data.
type Character struct {
	Name string

	Health int32

	WalkForward Fix
	WalkBack    Fix

	DashDistance     Fix
	DashFrames       int32
	BackdashDistance Fix
	BackdashFrames   int32

	JumpVelocity  Fix
	JumpForwardVX Fix
	Gravity       Fix
	PreJumpFrames int32

	Pushbox    Box
	AirPushbox Box // the pushbox while airborne, its bottom cut so a jump clears a body sooner (D150)
	StandHurt  Box
	CrouchHurt Box
	AirHurt    Box

	NumMoves int32
	Moves    [MaxMoves]Move
}

// The loaded roster.
var (
	characters    [MaxCharacters]Character
	numCharacters int32

	// Returned for an out-of-range index.
	zeroCharacter Character
)

// LoadCharacters installs the roster.
func LoadCharacters(cs []Character) bool {
	if len(cs) == 0 || len(cs) > MaxCharacters {
		return false
	}
	characters = [MaxCharacters]Character{}
	copy(characters[:], cs)
	numCharacters = int32(len(cs))
	return true
}

// CharacterAt returns a roster entry, or the zero character for an out-of-range index.
func CharacterAt(i int32) *Character {
	if i < 0 || i >= numCharacters {
		return &zeroCharacter
	}
	return &characters[i]
}

// NumCharacters is how many are loaded.
func NumCharacters() int32 { return numCharacters }
