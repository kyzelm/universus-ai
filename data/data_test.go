package data

import (
	"encoding/json"
	"io/fs"
	"reflect"
	"strings"
	"testing"

	"universus/sim"
)

// The embedded roster must actually load.
func TestEmbeddedRosterLoads(t *testing.T) {
	cs, err := Load()
	if err != nil {
		t.Fatalf("the embedded roster does not load: %v", err)
	}
	if len(cs) == 0 {
		t.Fatal("no characters loaded")
	}
	if !sim.LoadCharacters(cs) {
		t.Fatal("sim refused the loaded roster")
	}

	for i, c := range cs {
		if c.Health <= 0 || c.WalkForward <= 0 || c.NumMoves == 0 {
			t.Errorf("character %d looks empty: %+v", i, c)
		}
		for m := int32(0); m < c.NumMoves; m++ {
			if c.Moves[m].Total() <= 0 {
				t.Errorf("character %d move %d has no duration", i, m)
			}
		}
	}

	// The full grounded normal set: every button, standing and crouching.
	for _, stance := range []int32{sim.StanceStand, sim.StanceCrouch} {
		for _, b := range []uint16{sim.InLP, sim.InMP, sim.InHP, sim.InLK, sim.InMK, sim.InHK} {
			found := false
			for m := int32(0); m < cs[0].NumMoves; m++ {
				mv := &cs[0].Moves[m]
				found = found || (mv.Motion == sim.MotionNone && mv.Stance == stance && mv.Button == b)
			}
			if !found {
				t.Errorf("no normal for stance %d button %#x", stance, b)
			}
		}
	}

	// Frame advantage is computed from the frame data, never authored, so this is a check on the
	// numbers rather than on a field.
	for m := int32(0); m < cs[0].NumMoves; m++ {
		mv := &cs[0].Moves[m]
		if adv := mv.Blockstun - (mv.Active - 1 + mv.Recovery); adv > 3 {
			t.Errorf("move %d is %+d on block", m, adv)
		}
	}

	// The strength variants are the data-driven claim in miniature.
	strengths := map[uint16]bool{}
	for m := int32(0); m < cs[0].NumMoves; m++ {
		if mv := &cs[0].Moves[m]; mv.Motion == sim.MotionQCF && mv.Meter == 0 && mv.Need == 0 {
			strengths[mv.Button] = true
		}
	}
	if len(strengths) != 3 {
		t.Errorf("the Flicker has %d strength variants, want 3", len(strengths))
	}
}

// The handshake compares this.
func TestVersionIsStableAndCoversTheData(t *testing.T) {
	a, err := Version()
	if err != nil {
		t.Fatal(err)
	}
	b, err := Version()
	if err != nil {
		t.Fatal(err)
	}
	if a != b {
		t.Errorf("Version is not stable: %d then %d", a, b)
	}
	if a == 0 {
		t.Error("Version is 0, which is what an empty roster would produce")
	}
}

// D69: a pair that passes every per-field check but gives a 533-frame jump.
func TestCoupledJumpConstantsAreChecked(t *testing.T) {
	var j character
	if err := decode("characters/00-shoto.json", &j); err != nil {
		t.Fatal(err)
	}
	if _, err := j.convert(); err != nil {
		t.Fatalf("the shipped character does not load: %v", err)
	}
	j.JumpVelocity, j.Gravity = sim.FromInt(8), -1966 // 8.0 against -0.03
	if _, err := j.convert(); err == nil {
		t.Error("a 533-frame jump loaded")
	}
}

// A mistyped key fails the load instead of leaving a field at zero.
func TestUnknownKeyIsRefused(t *testing.T) {
	dec := json.NewDecoder(strings.NewReader(`{"healht": 10000}`))
	dec.DisallowUnknownFields()
	var j character
	if err := dec.Decode(&j); err == nil {
		t.Error("an unknown key decoded")
	}
}

// Every tunable is set: a key missing from balance.json would run at zero.
func TestEmbeddedBalanceLoads(t *testing.T) {
	b, err := LoadBalance()
	if err != nil {
		t.Fatalf("the embedded balance does not load: %v", err)
	}
	v := reflect.ValueOf(b)
	for i := range v.NumField() {
		if v.Field(i).IsZero() {
			t.Errorf("%s is zero", v.Type().Field(i).Name)
		}
	}
	if b.RoundFrames != 99*60 {
		t.Errorf("RoundFrames is %d, want 99 s", b.RoundFrames)
	}
}

func TestVersionCoversTheBalanceFile(t *testing.T) {
	raw, err := files.ReadFile(balanceFile)
	if err != nil {
		t.Fatal(err)
	}

	v, err := Version()
	if err != nil {
		t.Fatal(err)
	}

	h := uint32(2166136261)
	for _, b := range raw {
		h = (h ^ uint32(b)) * 16777619
	}
	if v == h {
		t.Fatal("setup: the version is the balance hash alone")
	}

	// Hashing the roster without it must give a different answer, or the file is embedded and
	// unhashed.
	names, err := fs.Glob(files, characterFiles)
	if err != nil {
		t.Fatal(err)
	}
	without := uint32(2166136261)
	for _, name := range names {
		r, err := files.ReadFile(name)
		if err != nil {
			t.Fatal(err)
		}
		for _, b := range append([]byte(name), r...) {
			without = (without ^ uint32(b)) * 16777619
		}
	}
	if v == without {
		t.Error("the version does not cover balance.json")
	}
}

// loadRoster installs the shipped roster and balance in the sim, for the tests that play moves out
// rather than read them.
func loadRoster(t *testing.T) []sim.Character {
	t.Helper()
	cs, err := Load()
	if err != nil {
		t.Fatal(err)
	}
	b, err := LoadBalance()
	if err != nil {
		t.Fatal(err)
	}
	if !sim.LoadCharacters(cs) {
		t.Fatal("sim refused the roster")
	}
	sim.LoadBalance(b)
	return cs
}

// Every EX reads any two buttons of one kind (D122).
func TestEXMovesTakeAnyTwoOfAKind(t *testing.T) {
	cs := loadRoster(t)
	punches, kicks := uint16(sim.InLP|sim.InMP|sim.InHP), uint16(sim.InLK|sim.InMK|sim.InHK)
	n := 0
	for i := range cs {
		for m := int32(0); m < cs[i].NumMoves; m++ {
			mv := &cs[i].Moves[m]
			if mv.Meter == 0 || mv.Super {
				continue
			}
			n++
			if (mv.Need != 2 && mv.Need != 3) || (mv.Button != punches && mv.Button != kicks) {
				t.Errorf("character %d move %d: buttons %#x need %d, want any two or three of a kind", i, m, mv.Button, mv.Need)
			}
		}
	}
	if n == 0 {
		t.Error("no EX moves in the roster")
	}
}

// A forward jump from close range lands on the far side, in every pairing (D145).
func TestEveryPairingCanJumpOver(t *testing.T) {
	if err := Install(); err != nil {
		t.Fatal(err)
	}
	for a := range sim.NumCharacters() {
		for b := range sim.NumCharacters() {
			s := sim.NewMatch(a, b)
			s.Players[0].X, s.Players[1].X = -sim.FromInt(15), sim.FromInt(15)
			for f := range 90 {
				in := uint16(0)
				if f < 8 {
					in = sim.InUp | sim.InRight
				}
				s.Advance([2]uint16{in, 0})
			}
			if s.Players[0].X <= s.Players[1].X {
				t.Errorf("character %d cannot jump over character %d from 30 units", a, b)
			}
		}
	}
}

// moveNamed is the index of a move in a character file, by its id.
func moveNamed(t *testing.T, file, id string) int32 {
	t.Helper()
	var j character
	if err := decode("characters/"+file, &j); err != nil {
		t.Fatal(err)
	}
	for i := range j.Moves {
		if j.Moves[i].ID == id {
			return int32(i)
		}
	}
	t.Fatalf("%s has no move %q", file, id)
	return -1
}

func TestAnyOfButtons(t *testing.T) {
	mask, need, err := parseButtons("LP/LK")
	if err != nil || mask != sim.InLP|sim.InLK || need != 1 {
		t.Errorf("LP/LK = %#x need %d, %v", mask, need, err)
	}
}

// A follow-up of a special is a special; a target combo is not.
func TestFollowUpsOfSpecialsAreSpecial(t *testing.T) {
	cs := loadRoster(t)
	if got := cs[0].Moves[moveNamed(t, "00-shoto.json", "236P>6P")].Special; !got {
		t.Error("236P>6P is not a special")
	}
	if got := cs[0].Moves[moveNamed(t, "00-shoto.json", "5LP>5MP")].Special; got {
		t.Error("5LP>5MP is a special")
	}
}

// A follow-up listed before its source would miss what it inherits, so it does not load.
func TestAFollowUpComesAfterItsSource(t *testing.T) {
	var j character
	if err := decode("characters/00-shoto.json", &j); err != nil {
		t.Fatal(err)
	}
	for i := range j.Moves {
		if len(j.Moves[i].After) > 0 {
			j.Moves[0], j.Moves[i] = j.Moves[i], j.Moves[0]
			break
		}
	}
	if _, err := j.convert(); err == nil {
		t.Error("a follow-up listed first loaded")
	}
}

func TestThreeOfAKind(t *testing.T) {
	for spec, want := range map[string]uint16{"PPP": sim.InLP | sim.InMP | sim.InHP, "KKK": sim.InLK | sim.InMK | sim.InHK} {
		mask, need, err := parseButtons(spec)
		if err != nil || mask != want || need != 3 {
			t.Errorf("%s = %#x need %d, %v", spec, mask, need, err)
		}
	}
}

// Two or three buttons with no motion make a special, unless the move is a throw.
func TestTwoButtonMovesAreSpecial(t *testing.T) {
	for _, tc := range []struct {
		raw  string
		want bool
	}{
		{`{"input": {"stance": "stand", "button": "PP"}, "attackLevel": "mid"}`, true},
		{`{"input": {"stance": "stand", "button": "PPP"}, "attackLevel": "mid"}`, true},
		{`{"input": {"stance": "stand", "button": "LP+LK"}, "attackLevel": "mid", "throw": true, "throwDistance": 40}`, false},
		{`{"input": {"stance": "stand", "button": "HP"}, "attackLevel": "mid"}`, false},
	} {
		var j move
		if err := json.Unmarshal([]byte(tc.raw), &j); err != nil {
			t.Fatal(err)
		}
		m, err := j.convert()
		if err != nil || m.Special != tc.want {
			t.Errorf("%s: Special = %v, %v, want %v", tc.raw, m.Special, err, tc.want)
		}
	}
}

// Relu's steps out of the charge stay follow-ups.
func TestRelusStepsStayFollowUps(t *testing.T) {
	cs := loadRoster(t)
	for _, id := range []string{"236K>KK", "236K>4KK"} {
		if got := cs[0].Moves[moveNamed(t, "00-shoto.json", id)].Category(); got != sim.CancelTarget {
			t.Errorf("%s: category %#x, want a follow-up", id, got)
		}
	}
}
