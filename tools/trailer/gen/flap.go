package main

import (
	"fmt"

	"universus/sim"
)

// hcb is the grabs' half-circle back.
func (r *run) hcb(b, p2 uint16) {
	for _, k := range []uint16{R, D | R, D, D | L, L | b} {
		r.step(1, k, p2)
	}
}

// soonest is the smallest delay for which f, run on a copy, reports true.
func (r *run) soonest(what string, n int, f func(c *run, d int) bool) int {
	for d := range n {
		c := *r
		if f(&c, d) {
			return d
		}
	}
	panic("no delay gives " + what)
}

// link presses b on the first frame it comes out and extends the combo.
func (r *run) link(b uint16, n int) {
	d := r.soonest("the link", 60, func(c *run, d int) bool {
		c.step(d, 0, 0)
		before := c.s.Players[1].Combo
		c.step(1, b, 0)
		return before > 0 && c.watch(16, 0) > before
	})
	r.step(d, 0, 0)
	r.step(1, b, 0)
	r.step(n, 0, 0)
}

// fill is off camera: blocked lariats until the gauge holds n.
func (r *run) fill(n int32) {
	for r.s.Players[0].Super < n {
		r.place(-20, 20)
		r.step(1, LP|MP, 0)
		r.step(50, 0, R)
		r.idle(2)
		if r.s.Phase != sim.PhaseFight {
			panic("the fill ended the round")
		}
	}
}

// finish is off camera: one seat's button, or its grab, until the round is over and the next one runs.
func (r *run) finish(seat int) {
	for round := r.s.Round; r.s.Round == round || r.s.Phase != sim.PhaseFight; {
		if r.s.Phase != sim.PhaseFight {
			r.step(1, 0, 0)
			continue
		}
		r.place(-20, 20)
		if seat == 0 {
			r.hcb(HP, 0)
		} else {
			r.step(1, 0, HP)
		}
		r.step(40, 0, 0)
		r.idle(2)
	}
}

func flap(r *run) {
	p2 := &r.s.Players[1]

	// Over a Spark with the belly flop, then the chop into the lariat.
	r.place(-40, 45)
	r.step(30, 0, 0)
	r.play("splash", func() {
		spark := func(c *run, i int) uint16 {
			return map[int]uint16{0: D, 1: D | L, 2: L | MP}[i]
		}
		// The jump and the press that land the splash and still leave the chop a link.
		best, score := [2]int{}, int32(-1)
		for jump := 0; jump < 30; jump++ {
			for press := 14; press < 44; press++ {
				c := *r
				hit := int32(0)
				for i := range 75 {
					in := uint16(0)
					if i >= jump && i < jump+5 {
						in = U | R
					}
					if i == jump+press {
						in = HP
					}
					c.step(1, in, spark(&c, i))
					if c.s.Players[1].Combo > 0 {
						hit = c.s.Players[1].Stun
						break
					}
				}
				if c.s.Players[0].Health == r.s.Players[0].Health && hit > 0 && int32(jump+press) > score {
					best, score = [2]int{jump, press}, int32(jump+press)
				}
			}
		}
		fmt.Println("  splash at", best)
		for i := 0; p2.Combo == 0 && i < 90; i++ {
			in := uint16(0)
			if i >= best[0] && i < best[0]+5 {
				in = U | R
			}
			if i == best[0]+best[1] {
				in = HP
			}
			r.step(1, in, spark(r, i))
		}
		r.link(MP, 0)
		r.link(LP|MP, 0)
		fmt.Println("  splash combo", r.watch(60, 0), r.move())
	})
	r.idle(20)
	r.place(-20, 20)

	r.step(30, 0, 0)
	r.play("driver", func() {
		r.hcb(LP, 0)
		r.step(130, 0, 0)
	})
	r.idle(20)
	r.fill(1000)
	r.place(-35, 35)

	// The EX lariat catches a jump.
	r.step(30, 0, 0)
	r.play("antiair", func() {
		jump := func(i int) uint16 {
			if i < 4 {
				return U | L
			}
			return 0
		}
		at := func(c *run, d, n int) {
			for i := range n {
				in := uint16(0)
				if i == d {
					in = LP | MP | HP
				}
				c.step(1, in, jump(i))
			}
		}
		d := 10 + r.soonest("the anti-air", 40, func(c *run, d int) bool {
			h := c.s.Players[1].Health
			at(c, d+10, d+10+14)
			return c.s.Players[1].Health < h
		})
		at(r, d, d+100)
		fmt.Println("  anti-air delay", d)
	})
	r.idle(20)
	r.fill(1000)
	r.place(-20, 20)
	r.step(30, 0, 0)
	r.play("attempt", func() {
		r.hcb(MP|HP, 0)
		r.step(170, 0, 0)
	})
	r.idle(20)
	r.finish(0)

	r.place(-35, 35)
	r.step(30, 0, 0)
	r.play("rush", func() {
		r.hcb(HK, R)
		r.step(160, 0, R)
	})
	r.idle(20)
	r.fill(1000)
	r.place(-60, 60)
	r.step(30, 0, 0)
	r.play("scoop", func() {
		r.hcb(MK|HK, 0)
		r.step(170, 0, 0)
	})
	r.idle(20)
	r.fill(2000)
	r.finish(1)

	r.place(-20, 20)
	// Rest-Pause takes Relu's punch and answers; the chop and the lariat link after it.
	r.step(30, 0, 0)
	r.play("armour", func() {
		d := r.soonest("the armoured punch", 40, func(c *run, d int) bool {
			h := c.s.Players[0].Health
			c.armoured(d)
			return c.s.Players[0].Health < h && c.s.Players[1].Combo == 1
		})
		r.armoured(d)
		r.link(MP, 0)
		r.link(LP|MP, 0)
		fmt.Println("  armour delay", d, "combo", r.watch(60, 0), "flap hp", r.s.Players[0].Health)
	})
	r.idle(20)
	// Off camera: a grab brings Relu down to where the super's last slam is the KO.
	r.place(-20, 20)
	r.hcb(HP, 0)
	r.idle(20)
	r.fill(3000)
	fmt.Println("before the finale: hp", p2.Health, "meter", r.s.Players[0].Super)
	if p2.Health <= 4500 || p2.Health > 6000 {
		panic("the super's last slam will not be the KO")
	}
	r.place(-40, 40)

	// Relu only blocks; the super does not care.
	r.step(30, 0, 0)
	r.play("finale", func() {
		r.step(20, 0, 0)
		for r.gap() > 42 {
			r.step(1, R, 0)
		}
		r.step(1, MK, R)
		r.step(45, 0, R)
		for r.gap() > 40 {
			r.step(1, R, 0)
		}
		for _, k := range []uint16{D, D | R, R, D, D | R, R | HK} {
			r.step(1, k, R)
		}
		for range 420 {
			h := p2.Health
			r.step(1, 0, R)
			if p2.Health != h || r.s.Freeze == 1 {
				fmt.Println("    f", r.frame(), r.move(), "hp", p2.Health, "freeze", r.s.Freeze, "phase", r.s.Phase)
			}
		}
	})
}

// armoured holds HP from frame 0 and has Relu punch at frame d, until the haymaker lands.
func (r *run) armoured(d int) {
	for i := 0; i < 60 && r.s.Players[1].Combo == 0; i++ {
		p1, p2 := uint16(0), uint16(0)
		if i < 24 {
			p1 = HP
		}
		if i == d {
			p2 = MP
		}
		r.step(1, p1, p2)
	}
}
