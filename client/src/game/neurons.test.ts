import {expect, test} from 'vitest'

import {chainLength, nodes} from './neurons'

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
