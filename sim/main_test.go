package sim

import (
	"os"
	"testing"
)

// Sim tests run against a fixture, not against the shipped character file.
func TestMain(m *testing.M) {
	// Two entries, the second identical bar a smaller health pool.
	small := testCharacter()
	small.Health /= 2
	// It is also the entry without a dragon punch.
	small.NumMoves--
	// And the entry without a projectile, for the same reason.
	small.Moves[2].Proj = ProjectileSpec{}

	if !LoadCharacters([]Character{testCharacter(), small}) {
		panic("fixture roster rejected")
	}
	LoadBalance(testBalance())
	os.Exit(m.Run())
}

// The balance fixture, in round numbers for the same reason as the character one.
func testBalance() Balance {
	return Balance{
		SuperMax: 2 * BarUnits,

		// The pair window, in frames.
		PairFrames: 4,

		// Wider than the screen, so the screen-edge walls are reachable without the stage ends
		// getting there first.
		StageHalfWidth:  FromInt(320),
		ThrowWallRoom:   FromInt(48),
		CameraHalfWidth: FromInt(200),
		CameraMargin:    FromInt(60),
		StartX:          FromInt(60),

		ChipPercent: 10,

		// The scaling table is the shipped shape.
		ComboScale:       [ComboScaleSteps]int32{100, 100, 80, 70, 60, 50, 40, 30, 20, 10},
		StarterLight:     80,
		StarterMedium:    90,
		StarterHeavy:     100,
		MinDamagePercent: 10,

		// Deliberately not the shipped 125.
		CounterHitPercent: 150,
		CounterHitstun:    5,
		PunishHitstun:     10,

		// Half: a 200-damage move absorbed deals exactly 100, which is checkable without running
		// the formula the code runs.
		ArmorDamagePercent: 50,

		SuperDealtPercent: 50,
		SuperTakenPercent: 25,
		SuperOnSpecial:    200,

		// The design's own five-frame tech window.
		ThrowTechFrames:   5,
		ThrowSafeFrames:   6,
		ThrowTechRecovery: 15,
		ThrowTechPush:     20,
		ThrowAdvantage:    4,

		// A knockdown of 30 frames: long enough to be an oki window, short enough that a test can
		// sit through one.
		KnockdownFrames: 30,

		// Knockback in round numbers: a unit a frame on hit, two on block, and half of it left
		// every frame, so the whole slide is exactly twice the initial push and the arithmetic is
		// checkable by hand.
		KnockbackHit:   One,
		KnockbackBlock: FromInt(2),
		KnockbackDecay: 50,

		// Two juggle hits, and half as much gravity again for each of them.
		JuggleLimit:          2,
		JuggleGravityPercent: 50,

		// Round flow in round numbers again, and a round long enough that no other test in the
		// package can time one out by accident.
		RoundFrames:  3600,
		RoundsToWin:  2,
		MaxRounds:    5,
		KOFreeze:     10,
		RoundEndHold: 20,
		IntroFrames:  30,

		// The scripted opponent, at the shipped shape and round distances.
		AIDecisionFrames:    8,
		AICloseRange:        FromInt(40),
		AIMidRange:          FromInt(110),
		AIAntiAirRange:      FromInt(70),
		AIThrowPercent:      25,
		AIProjectilePercent: 50,
		AIReversalPercent:   30,
		AIReaction:          10,
		AIBlockPercent:      90,
		AIRandomPercent:     8,
	}
}

func testCharacter() Character {
	c := Character{
		Health: 1000,

		WalkForward: One * 2,
		WalkBack:    One,

		DashDistance:   FromInt(40),
		DashFrames:     10,
		BackdashFrames: 20,

		BackdashDistance: FromInt(30),

		JumpVelocity:  FromInt(8),
		JumpForwardVX: FromInt(2),
		Gravity:       -One / 2, // 8.0 up at 0.5 down: 32 frames airborne, exactly
		PreJumpFrames: 4,

		Pushbox:    Box{X: FromInt(-12), Y: 0, W: FromInt(24), H: FromInt(48)},
		AirPushbox: Box{X: FromInt(-12), Y: 0, W: FromInt(24), H: FromInt(48)},
		StandHurt:  Box{X: FromInt(-12), Y: 0, W: FromInt(24), H: FromInt(48)},
		CrouchHurt: Box{X: FromInt(-12), Y: 0, W: FromInt(24), H: FromInt(32)},
		AirHurt:    Box{X: FromInt(-12), Y: FromInt(4), W: FromInt(24), H: FromInt(40)},

		NumMoves: 18,
	}

	// A standing jab: 4 startup, 3 active, 6 recovery.
	c.Moves[0] = Move{
		Startup: 4, Active: 3, Recovery: 6,
		Damage: 100, Hitstun: 14, Blockstun: 11, Hitstop: 6,
		Level: LevelMid, Stance: StanceStand, Button: InLP,
		CancelInto: CancelSpecial | CancelSuper,
		NumKeys:    3,
	}
	c.Moves[0].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[0].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[0].Keys[1] = Keyframe{Frame: 4, NumHurt: 1, NumHit: 1}
	c.Moves[0].Keys[1].Hurt[0] = c.StandHurt
	c.Moves[0].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(30), W: FromInt(28), H: FromInt(12)}
	c.Moves[0].Keys[2] = Keyframe{Frame: 7, NumHurt: 1}
	c.Moves[0].Keys[2].Hurt[0] = c.StandHurt

	// A crouching low, so the block-level tests have something that must be blocked crouching.
	c.Moves[1] = Move{
		Startup: 5, Active: 2, Recovery: 9,
		Damage: 80, Hitstun: 12, Blockstun: 9, Hitstop: 5,
		Level: LevelLow, Stance: StanceCrouch, Button: InLK,
		CancelInto: CancelSuper,
		NumKeys:    2,
	}
	c.Moves[1].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[1].Keys[0].Hurt[0] = c.CrouchHurt
	c.Moves[1].Keys[1] = Keyframe{Frame: 5, NumHurt: 1, NumHit: 1}
	c.Moves[1].Keys[1].Hurt[0] = c.CrouchHurt
	c.Moves[1].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(2), W: FromInt(28), H: FromInt(10)}

	// A special on the same button as the jab, which is the case that matters.
	c.Moves[2] = Move{
		Startup: 6, Active: 3, Recovery: 10,
		Damage: 200, Hitstun: 20, Blockstun: 14, Hitstop: 8,
		Level: LevelMid, Stance: StanceStand, Button: InLP, Motion: MotionQCF,
		NumKeys: 2,
	}
	c.Moves[2].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[2].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[2].Keys[1] = Keyframe{Frame: 6, NumHurt: 1}
	c.Moves[2].Keys[1].Hurt[0] = c.StandHurt

	// Everything that hits is the projectile.
	c.Moves[2].Proj = ProjectileSpec{
		Speed:  FromInt(4),
		Life:   60,
		SpawnX: FromInt(20),
		SpawnY: FromInt(20),
		Box:    Box{X: 0, Y: 0, W: FromInt(20), H: FromInt(14)},

		Durability: 1,
	}

	// A launcher: rises on its own velocity, gravity brings it back.
	c.Moves[3] = Move{
		Startup: 3, Active: 8, Recovery: 25,
		Damage: 300, Hitstun: 20, Blockstun: 14, Hitstop: 10,
		Level: LevelMid, Stance: StanceStand, Button: InHP,
		LaunchVX: FromInt(2), LaunchVY: FromInt(8),
		NumKeys: 2,
	}
	c.Moves[3].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[3].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[3].Keys[1] = Keyframe{Frame: 3, NumHurt: 1, NumHit: 1}
	c.Moves[3].Keys[1].Hurt[0] = c.AirHurt
	c.Moves[3].Keys[1].Hit[0] = Box{X: FromInt(4), Y: FromInt(28), W: FromInt(26), H: FromInt(30)}

	// The same, but far too short to land in.
	c.Moves[4] = Move{
		Startup: 2, Active: 2, Recovery: 2,
		Damage: 100, Hitstun: 12, Blockstun: 9, Hitstop: 5,
		Level: LevelMid, Stance: StanceStand, Button: InHK,
		LaunchVY: FromInt(8),
		Landing:  5,
		NumKeys:  1,
	}
	c.Moves[4].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[4].Keys[0].Hurt[0] = c.AirHurt

	// An advancing normal: horizontal only, never leaves the ground.
	c.Moves[5] = Move{
		Startup: 4, Active: 3, Recovery: 8,
		Damage: 150, Hitstun: 14, Blockstun: 11, Hitstop: 6,
		Level: LevelMid, Stance: StanceStand, Button: InMK,
		LaunchVX: FromInt(3),
		NumKeys:  1,
	}
	c.Moves[5].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[5].Keys[0].Hurt[0] = c.StandHurt

	// An air normal.
	c.Moves[6] = Move{
		Startup: 3, Active: 4, Recovery: 8,
		Damage: 200, Hitstun: 16, Blockstun: 12, Hitstop: 8,
		Level: LevelOverhead, Stance: StanceAir, Button: InLP,
		Landing: 4,
		NumKeys: 2,
	}
	c.Moves[6].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[6].Keys[0].Hurt[0] = c.AirHurt
	c.Moves[6].Keys[1] = Keyframe{Frame: 3, NumHurt: 1, NumHit: 1}
	c.Moves[6].Keys[1].Hurt[0] = c.AirHurt
	c.Moves[6].Keys[1].Hit[0] = Box{X: FromInt(10), Y: FromInt(16), W: FromInt(26), H: FromInt(20)}

	// An invincible reversal: no hurtboxes at all for its startup and the first two active frames,
	// so an attack that would beat it on frames alone loses to it anyway.
	c.Moves[7] = Move{
		Startup: 5, Active: 4, Recovery: 20,
		Damage: 250, Hitstun: 20, Blockstun: 14, Hitstop: 8,
		Level: LevelMid, Stance: StanceStand, Button: InMP,
		InvulnStart: 0, InvulnEnd: 7,
		NumKeys: 3,
	}
	c.Moves[7].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[7].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[7].Keys[1] = Keyframe{Frame: 5, NumHurt: 1, NumHit: 1}
	c.Moves[7].Keys[1].Hurt[0] = c.StandHurt
	c.Moves[7].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(30), W: FromInt(28), H: FromInt(12)}
	// The hitbox goes away when the active window does.
	c.Moves[7].Keys[2] = Keyframe{Frame: 9, NumHurt: 1}
	c.Moves[7].Keys[2].Hurt[0] = c.StandHurt

	// The super, on any punch and the fireball's motion doubled.
	c.Moves[8] = Move{
		Startup: 6, Active: 3, Recovery: 12,
		Damage: 400, Hitstun: 20, Blockstun: 14, Hitstop: 8,
		Level: LevelMid, Stance: StanceStand, Button: InLP | InMP | InHP, Need: 1, Motion: MotionQCFx2,
		Super:   true,
		Meter:   BarUnits,
		NumKeys: 3,
	}
	c.Moves[8].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[8].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[8].Keys[1] = Keyframe{Frame: 6, NumHurt: 1, NumHit: 1}
	c.Moves[8].Keys[1].Hurt[0] = c.StandHurt
	c.Moves[8].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(20), W: FromInt(30), H: FromInt(20)}
	c.Moves[8].Keys[2] = Keyframe{Frame: 9, NumHurt: 1}
	c.Moves[8].Keys[2].Hurt[0] = c.StandHurt

	// Slot 9 is empty.

	// A throw, on two buttons.
	c.Moves[10] = Move{
		Startup: 5, Active: 3, Recovery: 20,
		Damage: 400, Hitstun: 40, Hitstop: 8, ThrowDistance: FromInt(30),
		Level: LevelMid, Stance: StanceStand, Button: InLP | InLK,
		Throw:     true,
		Knockdown: true,
		NumKeys:   2,
	}
	c.Moves[10].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[10].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[10].Keys[1] = Keyframe{Frame: 5, NumHurt: 1, NumHit: 1}
	c.Moves[10].Keys[1].Hurt[0] = c.StandHurt
	c.Moves[10].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(10), W: FromInt(22), H: FromInt(30)}

	// A sweep: the fixture's knockdown strike.
	c.Moves[11] = Move{
		Startup: 5, Active: 2, Recovery: 9,
		Damage: 80, Hitstun: 12, Blockstun: 9, Hitstop: 5,
		Level: LevelLow, Stance: StanceCrouch, Button: InHK,
		Knockdown: true,
		NumKeys:   2,
	}
	c.Moves[11].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[11].Keys[0].Hurt[0] = c.CrouchHurt
	c.Moves[11].Keys[1] = Keyframe{Frame: 5, NumHurt: 1, NumHit: 1}
	c.Moves[11].Keys[1].Hurt[0] = c.CrouchHurt
	c.Moves[11].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(2), W: FromInt(28), H: FromInt(10)}

	// The anti-air launcher: it throws the *defender* into the air and stays on the ground itself,
	// which is the only shape a juggle can be tested from.
	c.Moves[12] = Move{
		Startup: 4, Active: 3, Recovery: 8,
		Damage: 200, Hitstun: 16, Blockstun: 12, Hitstop: 6,
		Level: LevelMid, Stance: StanceStand, Button: InLK,
		Knockbacks: [MaxKeyframes][2]Fix{{0, FromInt(6)}}, NumKnockbacks: 1,
		NumKeys: 3,
	}
	c.Moves[12].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[12].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[12].Keys[1] = Keyframe{Frame: 4, NumHurt: 1, NumHit: 1}
	c.Moves[12].Keys[1].Hurt[0] = c.StandHurt
	c.Moves[12].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(10), W: FromInt(28), H: FromInt(40)}
	// The hitbox ends with the active window.
	c.Moves[12].Keys[2] = Keyframe{Frame: 7, NumHurt: 1}
	c.Moves[12].Keys[2].Hurt[0] = c.StandHurt

	// The armoured move.
	c.Moves[13] = Move{
		Startup: 12, Active: 3, Recovery: 20,
		Damage: 200, Hitstun: 20, Blockstun: 12, Hitstop: 6,
		Level: LevelMid, Stance: StanceStand, Button: InHP | InHK,
		Meter:     400,
		Armor:     1,
		Knockdown: true,
		NumKeys:   3,
	}
	c.Moves[13].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[13].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[13].Keys[1] = Keyframe{Frame: 12, NumHurt: 1, NumHit: 1}
	c.Moves[13].Keys[1].Hurt[0] = c.StandHurt
	c.Moves[13].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(0), W: FromInt(34), H: FromInt(46)}
	c.Moves[13].Keys[2] = Keyframe{Frame: 15, NumHurt: 1}
	c.Moves[13].Keys[2].Hurt[0] = c.StandHurt

	// The EX special: move 2's motion on any two punches.
	c.Moves[14] = Move{
		Startup: 4, Active: 3, Recovery: 8,
		Damage: 300, Hitstun: 18, Blockstun: 12, Hitstop: 8,
		Level: LevelMid, Stance: StanceStand, Button: InLP | InMP | InHP, Need: 2,
		Motion:  MotionQCF,
		Meter:   400,
		NumKeys: 3,
	}
	c.Moves[14].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[14].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[14].Keys[1] = Keyframe{Frame: 4, NumHurt: 1, NumHit: 1}
	c.Moves[14].Keys[1].Hurt[0] = c.StandHurt
	c.Moves[14].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(0), W: FromInt(34), H: FromInt(46)}
	c.Moves[14].Keys[2] = Keyframe{Frame: 7, NumHurt: 1}
	c.Moves[14].Keys[2].Hurt[0] = c.StandHurt

	// Slot 15 is empty.

	// A dragon punch: invincible, airborne, and on the motion that must beat the quarter-circle.
	c.Moves[17] = Move{
		Startup: 4, Active: 8, Recovery: 30,
		Damage: 200, Hitstun: 20, Blockstun: 14, Hitstop: 10,
		Level: LevelMid, Stance: StanceStand, Button: InLP,
		Motion:      MotionDP,
		InvulnStart: 0, InvulnEnd: 8,
		Knockdown: true,
		LaunchVX:  FromInt(2), LaunchVY: FromInt(8),
		NumKeys: 2,
	}
	c.Moves[17].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[17].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[17].Keys[1] = Keyframe{Frame: 4, NumHurt: 1, NumHit: 1}
	c.Moves[17].Keys[1].Hurt[0] = c.AirHurt
	c.Moves[17].Keys[1].Hit[0] = Box{X: FromInt(4), Y: FromInt(-4), W: FromInt(28), H: FromInt(70)}

	// A command throw: the grappler's move, and the fixture's second throw.
	c.Moves[16] = Move{
		Startup: 5, Active: 3, Recovery: 20,
		Damage: 400, Hitstun: 40, Hitstop: 8, ThrowDistance: FromInt(30),
		Level: LevelMid, Stance: StanceStand, Button: InHP,
		Motion:    MotionHCB,
		Throw:     true,
		Knockdown: true,
		NumKeys:   2,
	}
	c.Moves[16].Keys[0] = Keyframe{Frame: 0, NumHurt: 1}
	c.Moves[16].Keys[0].Hurt[0] = c.StandHurt
	c.Moves[16].Keys[1] = Keyframe{Frame: 5, NumHurt: 1, NumHit: 1}
	c.Moves[16].Keys[1].Hurt[0] = c.StandHurt
	c.Moves[16].Keys[1].Hit[0] = Box{X: FromInt(12), Y: FromInt(10), W: FromInt(22), H: FromInt(30)}

	return c
}

// jabFirstHit is what move 0 actually deals as the clean opening hit of a combo.
const jabFirstHit = 80

// char is the fixture as the sim sees it, for tests that need its numbers.
func char() *Character { return CharacterAt(0) }
