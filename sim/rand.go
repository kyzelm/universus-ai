package sim

// Deterministic randomness.
// ponytail: not math/rand.

// seed is any nonzero constant.
const seed uint32 = 0x9E3779B9

// Rand returns the next value in the sequence and advances the state.
func (s *GameState) Rand() uint32 {
	// Zero is xorshift's fixed point: it would return zero forever.
	if s.RNG == 0 {
		s.RNG = seed
	}
	s.RNG = xorshift(s.RNG)
	return s.RNG
}

func xorshift(x uint32) uint32 {
	x ^= x << 13
	x ^= x >> 17
	x ^= x << 5
	return x
}

// scale maps a 32-bit draw onto [0, n) with a multiply rather than a %.
func scale(x, n uint32) uint32 { return uint32((uint64(x) * uint64(n)) >> 32) }

// RandN returns a value in [0, n).
func (s *GameState) RandN(n uint32) uint32 {
	if n == 0 {
		return 0 // and the generator does not advance
	}
	return scale(s.Rand(), n)
}
