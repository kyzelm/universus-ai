import {expect, test} from 'vitest'

import {chainEnd, chainLayers, chainLength, nodes, pixels} from './neurons'

test('the chain shoots out before the hit and pulls back after it', () => {
  const at = (f: number) => chainLength(f, 18, 3, false)
  expect([14, 18, 20, 27].map(at)).toEqual([0, 1, 1, 0])
  for (const f of [16, 23]) {
    expect(at(f)).toBeGreaterThan(0)
    expect(at(f)).toBeLessThan(1)
  }
})

test('a chain that connected holds on before it pulls back', () => {
  const at = (f: number) => chainLength(f, 18, 3, true)
  expect([20, 28, 35].map(at)).toEqual([1, 1, 0])
  expect(at(31)).toBeGreaterThan(0)
  expect(at(31)).toBeLessThan(1)
})

test('a network fills its box, and a bigger box holds more of it', () => {
  const small = nodes(48, 34)
  expect(small.length).toBeGreaterThanOrEqual(2)
  for (const {x, y} of small.flat()) {
    expect(x).toBeGreaterThanOrEqual(0)
    expect(x).toBeLessThanOrEqual(48)
    expect(y).toBeGreaterThanOrEqual(0)
    expect(y).toBeLessThanOrEqual(34)
  }
  expect(nodes(96, 120).flat().length).toBeGreaterThan(small.flat().length)
})

test('a chain that connected ends on the opponent, but never behind the fist', () => {
  const fist = {x: 24, y: 40}
  expect(chainEnd(fist, {x: 70, y: 0}, 1).x).toBe(70)
  expect(chainEnd(fist, {x: 25, y: 0}, 1).x).toBe(38)
  expect(chainEnd({x: -24, y: 40}, {x: -25, y: 0}, -1).x).toBe(-38)
})

test('a line is whole pixels with no gap', () => {
  const line = pixels({x: 0.4, y: 0.2}, {x: 10.3, y: 4.8})
  expect(line[0]).toEqual({x: 0, y: 0})
  expect(line.at(-1)).toEqual({x: 10, y: 5})
  for (const [i, p] of line.entries()) {
    expect(Number.isInteger(p.x) && Number.isInteger(p.y)).toBe(true)
    if (i > 0) expect(Math.max(Math.abs(p.x - line[i - 1].x), Math.abs(p.y - line[i - 1].y))).toBe(1)
  }
})

test('a chain moves every frame and still joins the fist to its end', () => {
  const at = (frame: number) => chainLayers({x: 0, y: 0}, {x: 60, y: 10}, frame, 1)
  for (const frame of [0, 7, 30]) {
    expect(at(frame)[0][0]).toMatchObject({x: 0, y: 0})
    expect(at(frame).at(-1)![0].x).toBeCloseTo(60)
    expect(at(frame).at(-1)![0].y).toBeCloseTo(10)
  }
  expect(at(1)).not.toEqual(at(2))
})
