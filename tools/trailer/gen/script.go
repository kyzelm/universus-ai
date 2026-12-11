package main

import (
	"fmt"
	"os"

	"universus/sim"
)

func script(r *run) {
	// Jab, hook, Blitz up close.
	r.play("normals", func() {
		r.approach(28)
		r.step(1, LP, 0)
		r.step(12, 0, 0)
		r.step(1, MP, 0)
		r.step(16, 0, 0)
		r.qcb(HP)
		fmt.Println("  normals combo", r.watch(50, 0), r.move())
	})
	r.idle(20)
	r.place(-60, 70)

	// Spark into Shoot across the screen.
	r.play("shoot", func() {
		r.qcf(MP)
		r.step(18, 0, 0)
		r.step(1, R|LP, 0)
		fmt.Println("  shoot", r.move(), r.watch(70, 0))
	})
	r.idle(20)
	r.place(-30, 30)

	// The charged Flicker pulls them in, the EX Blitz throws them up.
	r.play("flicker", func() {
		r.qcf(MK)
		for i := 0; i < 40 && r.s.Players[1].Combo == 0; i++ {
			r.step(1, MK, 0)
		}
		r.step(29, 0, 0)
		r.qcb(MP | HP)
		fmt.Println("  flicker combo", r.watch(70, 0), r.move())
	})
	r.idle(20)
	r.place(-60, 60)

	// Jump-in, crouching HP, Blitz.
	r.play("jumpin", func() {
		r.step(24, R, 0)
		r.step(10, 0, 0)
		r.step(4, U|R, 0)
		r.step(32, 0, 0)
		r.step(1, HK, 0)
		r.step(8, 0, 0)
		r.step(20, R, 0)
		r.step(1, D|HP, 0)
		r.step(20, 0, 0)
		r.qcb(HP)
		fmt.Println("  jumpin combo", r.watch(60, 0), r.move())
	})
	r.idle(20)
	r.place(-30, 30)

	r.play("throw", func() {
		r.approach(24)
		r.step(1, LP|LK, 0)
		r.step(60, 0, 0)
	})
	r.idle(20)
	r.place(-60, 60)

	// Off camera: blocked Shoots fill the gauge.
	for i := 0; i < 12 && r.s.Players[0].Super < 3000; i++ {
		r.place(-60, 70)
		r.qcf(MP)
		r.step(18, 0, 0)
		r.step(1, R|LP, 0)
		r.step(70, 0, R)
		r.idle(2)
	}
	fmt.Println("meter", r.s.Players[0].Super, "hp", r.s.Players[1].Health)
	r.place(-60, 60)

	r.play("finale", func() {
		best := int32(0)
		b, _ := os.ReadFile("testdata/kai-combo-hard.inputs")
		for o := 16 + 40*4; o+3 < len(b); o += 4 {
			h := r.s.Players[1].Health
			r.step(1, uint16(b[o])|uint16(b[o+1])<<8, 0)
			best = max(best, r.s.Players[1].Combo)
			if r.s.Players[1].Health != h {
				fmt.Println("    f", r.frame(), r.move(), "hp", r.s.Players[1].Health, "combo", r.s.Players[1].Combo, "round", r.s.Round)
			}
		}
		r.step(240, 0, 0)
		fmt.Println("  finale combo", best)
	})

	// Round 2: more of the moveset, cut in before the finale.
	for r.s.Round != 2 || r.s.Phase != sim.PhaseFight {
		r.step(1, 0, 0)
	}
	r.place(-30, 30)
	r.play("lightflick", func() {
		r.qcf(LK)
		fmt.Println("  light flicker hits", r.hits(40))
	})
	r.idle(20)
	r.place(-30, 30)
	r.play("steppunch", func() {
		r.qcf(LK)
		for i := 0; i < 15 && r.move() != "236K"; i++ {
			r.step(1, LK, 0)
		}
		r.step(5, LK, 0)
		r.step(1, LK|MK, 0)
		r.step(8, 0, 0)
		r.step(1, MP, 0)
		fmt.Println("  step punch", r.move(), "hits", r.hits(50))
	})
	r.idle(20)
	r.place(-50, 50)
	r.play("highflick", func() {
		// The earliest High Flicker that meets a forward jump.
		best := -1
		for d := 0; d < 40 && best < 0; d++ {
			c := r.s
			for i := 0; i < 70; i++ {
				in := [2]uint16{0, 0}
				if i < 4 {
					in[1] = U | L
				}
				switch i - d {
				case 0:
					in[0] = D
				case 1:
					in[0] = D | R
				case 2:
					in[0] = R | HK
				}
				h := c.Players[1].Health
				c.Advance(in)
				if c.Players[1].Health < h {
					best = d
					break
				}
			}
		}
		fmt.Println("  high flicker delay", best)
		for i := 0; i < best; i++ {
			p2 := uint16(0)
			if i < 4 {
				p2 = U | L
			}
			r.step(1, 0, p2)
		}
		for i, k := range []uint16{D, D | R, R | HK} {
			p2 := uint16(0)
			if best+i < 4 {
				p2 = U | L
			}
			r.step(1, k, p2)
		}
		fmt.Println("  high flicker hits", r.hits(60))
	})
	r.idle(30)
}

// hits plays n idle frames and counts the frames the opponent lost health.
func (r *run) hits(n int) (k int) {
	for range n {
		h := r.s.Players[1].Health
		r.step(1, 0, 0)
		if r.s.Players[1].Health < h {
			k++
		}
	}
	return k
}
