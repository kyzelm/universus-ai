// Command gen scripts a fighter against a Relu dummy, checks every hit in the native sim, and writes
// the input log, the segment frame ranges and the sound cues the trailer is cut from. Run from the
// repo root through tools/trailer/run.sh. usage: gen relu|flap <out prefix>
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"universus/data"
	"universus/sim"
	"universus/sim/replaylog"
)

const (
	U, D, L, R             = uint16(sim.InUp), uint16(sim.InDown), uint16(sim.InLeft), uint16(sim.InRight)
	LP, MP, HP, LK, MK, HK = uint16(sim.InLP), uint16(sim.InMP), uint16(sim.InHP), uint16(sim.InLK), uint16(sim.InMK), uint16(sim.InHK)
)

var clips = []struct {
	bit  int32
	name string
}{
	{sim.EventHit, "hit"}, {sim.EventBlock, "block"}, {sim.EventThrown, "throw"},
	{sim.EventKnockdown, "knockdown"}, {sim.EventSuper, "super"}, {sim.EventAttack, "swing"},
	{sim.EventFireball, "fireball"}, {sim.EventJump, "jump"}, {sim.EventLand, "land"},
	{sim.EventKO, "ko"}, {sim.EventFight, "fight"}, {sim.EventClash, "block"},
	{sim.EventSlam, "knockdown"},
}

type cue struct {
	Frame int    `json:"frame"`
	Clip  string `json:"clip"`
}

type seg struct {
	Name  string `json:"name"`
	Start int    `json:"start"`
	End   int    `json:"end"`
}

type run struct {
	s     sim.GameState
	in    [][2]uint16
	cues  []cue
	segs  []seg
	moves []string
}

// trailers is who each trailer is about: the first seat's index in data/characters, and its script.
var trailers = map[string]struct {
	char   int32
	file   string
	script func(*run)
}{
	"relu": {0, "00-shoto", relu},
	"flap": {1, "01-grappler", flap},
}

func (r *run) frame() int { return len(r.in) }

func (r *run) step(n int, p1, p2 uint16) {
	for range n {
		i := [2]uint16{p1, p2}
		r.s.Advance(i)
		r.in = append(r.in, i)
		for seat := range 2 {
			for _, c := range clips {
				if r.s.Players[seat].Events&c.bit != 0 {
					// The frame index the view draws this state at: the input that produced it is frame-1.
					r.cues = append(r.cues, cue{len(r.in), c.name})
				}
			}
		}
	}
}

func (r *run) qcf(b uint16) { r.step(1, D, 0); r.step(1, D|R, 0); r.step(1, R|b, 0) }
func (r *run) qcb(b uint16) { r.step(1, D, 0); r.step(1, D|L, 0); r.step(1, L|b, 0) }
func (r *run) gap() int     { return int(r.s.Players[1].X-r.s.Players[0].X) >> sim.FracBits }
func (r *run) x(i int) int  { return int(r.s.Players[i].X) >> sim.FracBits }
func (r *run) move() string {
	if m := r.s.Players[0].MoveIndex; m >= 0 {
		return r.moves[m]
	}
	return "-"
}

// idle waits until both can act again, then n more frames.
func (r *run) idle(n int) {
	for i := 0; i < 240 && !(sim.Actionable(r.s.Players[0].State) && sim.Actionable(r.s.Players[1].State) && r.s.Players[1].Combo == 0); i++ {
		r.step(1, 0, 0)
	}
	r.step(n, 0, 0)
}

// place walks both fighters to x0 and x1.
func (r *run) place(x0, x1 int) {
	towards := func(i, x int) uint16 {
		switch {
		case r.x(i) < x-1:
			return R
		case r.x(i) > x+1:
			return L
		}
		return 0
	}
	for i := 0; i < 300; i++ {
		a, b := towards(0, x0), towards(1, x1)
		if a == 0 && b == 0 {
			break
		}
		r.step(1, a, b)
	}
}

// approach walks the first seat forward until the gap is at most g.
func (r *run) approach(g int) {
	for i := 0; i < 300 && r.gap() > g; i++ {
		r.step(1, R, 0)
	}
}

// play records one named segment and reports what it did.
func (r *run) play(name string, f func()) {
	h0, m0, start := r.s.Players[1].Health, r.s.Players[0].Super, r.frame()
	f()
	end := r.frame()
	r.segs = append(r.segs, seg{name, start, end})
	fmt.Printf("%-10s f%5d-%5d  dmg %5d  hp %5d  meter %4d->%4d  gap %d  x %d,%d\n",
		name, start, end, h0-r.s.Players[1].Health, r.s.Players[1].Health, m0, r.s.Players[0].Super, r.gap(), r.x(0), r.x(1))
}

// watch plays n frames and returns the longest combo seen.
func (r *run) watch(n int, p1 uint16) int32 {
	best := int32(0)
	for range n {
		r.step(1, p1, 0)
		best = max(best, r.s.Players[1].Combo)
	}
	return best
}

func main() {
	t, ok := trailers[os.Args[1]]
	if !ok {
		panic("no trailer for " + os.Args[1])
	}
	if err := data.Install(); err != nil {
		panic(err)
	}
	var j struct {
		Moves []struct {
			ID string `json:"id"`
		} `json:"moves"`
	}
	b, _ := os.ReadFile("data/characters/" + t.file + ".json")
	if err := json.Unmarshal(b, &j); err != nil {
		panic(err)
	}
	u := sim.Setup{Chars: [2]int32{t.char, 0}}
	r := &run{s: sim.NewStateOf(u)}
	for _, m := range j.Moves {
		r.moves = append(r.moves, m.ID)
	}

	for r.s.Phase != sim.PhaseFight || r.s.Timer != sim.BalanceOf().RoundFrames-1 {
		r.step(1, 0, 0)
	}
	fmt.Println("fight at", r.frame())

	t.script(r)

	v, err := data.Version()
	if err != nil {
		panic(err)
	}
	out := os.Args[2]
	if err := os.WriteFile(out+".inputs", replaylog.Encode(u, v, r.in), 0o644); err != nil {
		panic(err)
	}
	meta, _ := json.MarshalIndent(map[string]any{"frames": r.frame(), "segments": r.segs, "cues": r.cues}, "", " ")
	if err := os.WriteFile(out+".json", meta, 0o644); err != nil {
		panic(err)
	}
	fmt.Println("frames", r.frame(), "winner", r.s.Winner, "phase", r.s.Phase, "wins", r.s.Wins)
}
