import {expect, test} from 'vitest'

import {frameOf} from './sprites'

test('a run plays through, then cycles from loopFrom', () => {
  const at = (length: number, loopFrom: number) => [0, 1, 2, 3, 4, 5, 6].map((f) => frameOf(f, length, loopFrom))
  expect(at(3, 0)).toEqual([0, 1, 2, 0, 1, 2, 0]) // a loop
  expect(at(3, 2)).toEqual([0, 1, 2, 2, 2, 2, 2]) // a one-shot holds its last frame
  expect(at(5, 2)).toEqual([0, 1, 2, 3, 4, 2, 3]) // a one-shot, then its _loop run
  expect(frameOf(-3, 3, 0)).toBe(0)
})
