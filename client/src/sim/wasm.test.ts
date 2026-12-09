import {readFileSync} from 'node:fs'
import {beforeAll, expect, test} from 'vitest'
import '../../public/wasm_exec.js'
import {
  BAR_UNITS,
  EVENT_HIT,
  eventsAt,
  initSim,
  readSnapshot,
  reset,
} from './wasm'

// The Go build and the TypeScript reader agree on a byte layout or they do not.
beforeAll(async () => {
  // Relative to the vitest root (client/); import.meta.url is an http URL here.
  const wasm = readFileSync('public/main.wasm')
  await initSim(wasm)
})

// Input bits, mirroring sim/state.go.
const LEFT = 1 << 2
const RIGHT = 1 << 3
const LP = 1 << 4

test('frame 0 is readable before the first advance', () => {
  reset()
  const s = readSnapshot()
  expect(s.frame).toBe(0)
  expect(s.camX).toBe(0)
  // startX from the embedded balance file.
  expect(s.players.map((p) => [p.x, p.y, p.facing])).toEqual([
    [-60, 0, 1],
    [60, 0, -1],
  ])
  // Health comes from the embedded character file.
  expect(s.players[0].health).toBeGreaterThan(0)
})

// The bars are drawn against these, so a character with more health than another must say so.
test('limits follow the characters of the match', () => {
  for (const chars of [[0, 1], [1, 0]] as [number, number][]) {
    reset(false, false, chars)
    const full = readSnapshot().players.map((p) => p.health)
    expect(sim.limits().health).toEqual(full)
  }
  expect(sim.limits().superMax % BAR_UNITS).toBe(0)
  expect(sim.limits().roundsToWin).toBeGreaterThan(0)
})

// The meter is read from the same block as health and one field further along.
test('the super meter crosses the boundary', () => {
  reset()
  const start = readSnapshot()

  expect(start.players.map((p) => p.super)).toEqual([0, 0])

  // Same walk-in as the hit test: they start out of range of everything, and holding away walks the
  // defender back out of it again.
  const walkIn = () => {
    for (let i = 0; i < 60; i++) sim.advance(RIGHT, LEFT)
  }

  // A blocked normal costs nothing.
  walkIn()
  for (let i = 0; i < 40; i++) sim.advance(i === 0 ? LP : 0, RIGHT)
  const blocked = readSnapshot()
  expect(blocked.players[1].health).toBe(start.players[1].health)

  // Landing one builds Super for both of them, at different rates.
  walkIn()
  const before = readSnapshot().players[1].health
  for (let i = 0; i < 40; i++) {
    sim.advance(i === 0 ? LP : 0, 0)
    if (readSnapshot().players[1].health < before) break
  }
  const hit = readSnapshot()
  expect(hit.players[0].super).toBeGreaterThan(0)
  expect(hit.players[1].super).toBeGreaterThan(0)
  expect(hit.players[0].super).toBeGreaterThan(hit.players[1].super)
  expect(hit.players[0].super).toBeLessThanOrEqual(sim.limits().superMax)

  // The combo readout is read from two fields further along the same block, so a wrong offset here
  // would draw the pushbox width as a hit count.
  expect(hit.players[1].combo).toBe(1)
  expect(hit.players[1].counter).toBe(0) // an idle defender is no counter hit
  expect(hit.players[0].combo).toBe(0)
  // A missed throw draws its own clip from this (D160).
  expect(hit.players[0].hasHit).toBe(1)
  expect(hit.players[1].hasHit).toBe(0)
})

// The overlay is only worth having if it shows the boxes the sim collides.
test('boxes cross the boundary and follow the frame data', () => {
  reset()
  let s = readSnapshot()
  expect(s.players[0].hurtboxes.length).toBe(1)
  expect(s.players[0].hitboxes).toEqual([])
  expect(s.players[0].pushbox.w).toBeGreaterThan(0)

  // The jab is 4 startup, 3 active: a hitbox appears and then goes away.
  sim.advance(LP, 0)
  let sawHitbox = false
  for (let i = 0; i < 13; i++) {
    sim.advance(0, 0)
    s = readSnapshot()
    if (s.players[0].hitboxes.length > 0) sawHitbox = true
  }
  expect(sawHitbox).toBe(true)
  expect(readSnapshot().players[0].hitboxes).toEqual([])
})

test('a connecting hit costs health and freezes both fighters', () => {
  reset()
  const full = readSnapshot().players[1].health

  // They start 120 units apart and the jab reaches 34, so walk in first.
  for (let i = 0; i < 60; i++) sim.advance(RIGHT, LEFT)

  let sawHitstop = false
  for (let i = 0; i < 40; i++) {
    sim.advance(LP, 0)
    if (readSnapshot().hitstop > 0) sawHitstop = true
  }

  const s = readSnapshot()
  expect(s.players[1].health).toBeLessThan(full)
  expect(sawHitstop).toBe(true)
})

/** The event flags across the real boundary, packed and unpacked. */
test('a hit reports an event on the frame it landed', () => {
  reset()
  for (let i = 0; i < 60; i++) sim.advance(RIGHT, LEFT)

  let hitFrame = -1
  for (let i = 0; i < 40 && hitFrame < 0; i++) {
    sim.advance(LP, 0)
    const s = readSnapshot()
    // The frame that produced this snapshot is the one before its counter.
    if (eventsAt(s.frame - 1)[1] & EVENT_HIT) hitFrame = s.frame - 1
  }

  expect(hitFrame).toBeGreaterThan(0)
  // On the defender and nobody else, and gone the frame after.
  expect(eventsAt(hitFrame)[0]).toBe(0)
  expect(eventsAt(hitFrame + 1)[1] & EVENT_HIT).toBe(0)
})

test('the same inputs produce the same snapshot bytes', () => {
  const play = () => {
    reset()
    for (let f = 0; f < 600; f++) sim.advance((f * 7) % 13 & 0xf, (f * 11) % 17 & 0xf)
    return JSON.stringify(readSnapshot())
  }
  expect(play()).toBe(play())
})

/**
 * The lab's frame advantage readout is measured off this field, so it has to be the sim's answer
 * and not a state list kept on this side.
 */
test('actionability crosses the boundary', () => {
  reset()
  expect(readSnapshot().players.map((p) => p.actionable)).toEqual([1, 1])

  sim.advance(LP, 0)
  expect(readSnapshot().players.map((p) => p.actionable)).toEqual([0, 1])

  // The jab runs out and hands back control.
  let free = 0
  for (free = 1; free < 60; free++) {
    sim.advance(0, 0)
    if (readSnapshot().players[0].actionable === 1) break
  }
  expect(free).toBeLessThan(60)
})

/**
 * Vs-AI is the mode that demos with no network and no second machine, so the one thing worth
 * checking across the boundary is that asking for it produces an opponent.
 */
test('an AI seat plays without anybody pressing anything', () => {
  reset(false, true)

  let attacked = false
  let moved = false
  const startX = readSnapshot().players[1].x
  for (let f = 0; f < 600 && !(attacked && moved); f++) {
    sim.advance(0, 0)
    const p2 = readSnapshot().players[1]
    if (p2.moveIndex >= 0) attacked = true
    if (p2.x !== startX) moved = true
  }

  expect(moved).toBe(true)
  expect(attacked).toBe(true)

  // And a match with no AI stays still, which is what says the two are the same sim in different
  // modes rather than two behaviours of one.
  reset()
  for (let f = 0; f < 600; f++) sim.advance(0, 0)
  expect(readSnapshot().players[1].moveIndex).toBe(-1)
})

/**
 * The characters cross the boundary as a pair of indices and land in `GameState`, which is why they
 * have to be right before frame 0 rather than applied afterwards.
 */
test('a run plays the characters it was reset with', () => {
  const health = (chars: [number, number]) => {
    reset(false, false, chars)
    const {players} = readSnapshot()
    return [players[0].health, players[1].health]
  }

  const [shoto] = health([0, 0])
  const [grappler] = health([1, 1])
  expect(grappler).toBeGreaterThan(shoto)

  // And each seat is set from its own index rather than both from the first.
  expect(health([0, 1])).toEqual([shoto, grappler])
  expect(health([1, 0])).toEqual([grappler, shoto])

  // A roster the sim does not have is the first entry, not a fighter who cannot move.
  expect(sim.numCharacters()).toBe(2)
})
