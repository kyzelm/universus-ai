/** A rolling window of timing samples. */
export interface Samples {
  push(v: number): void

  /** Nearest-rank percentile, 0-100. */
  percentile(p: number): number

  readonly count: number
}

/** Ten minutes of frames: a whole measured cell, not the last few seconds of it. */
const SESSION = 60 * 60 * 10

export function createSamples(capacity = SESSION): Samples {
  const buf = new Float64Array(capacity)
  let n = 0
  let next = 0
  // Sorted once per change, not once per query: the HUD and the time sync ask far more often than samples arrive.
  let sorted: Float64Array | null = null

  return {
    push(v) {
      buf[next] = v
      next = (next + 1) % capacity
      if (n < capacity) n++
      sorted = null
    },
    percentile(p) {
      if (n === 0) return NaN
      sorted ??= buf.slice(0, n).sort()
      const rank = Math.ceil((p / 100) * n)
      return sorted[Math.min(Math.max(rank, 1), n) - 1]
    },
    get count() {
      return n
    },
  }
}