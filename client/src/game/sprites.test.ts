import {Texture} from 'pixi.js'
import {expect, test} from 'vitest'

import {buildSheet, frameOf, missingTags, type SheetMeta} from './sprites'

test('a run plays through, then cycles from loopFrom', () => {
  const at = (length: number, loopFrom: number) => [0, 1, 2, 3, 4, 5, 6].map((f) => frameOf(f, length, loopFrom))
  expect(at(3, 0)).toEqual([0, 1, 2, 0, 1, 2, 0]) // a loop
  expect(at(3, 2)).toEqual([0, 1, 2, 2, 2, 2, 2]) // a one-shot holds its last frame
  expect(at(5, 2)).toEqual([0, 1, 2, 3, 4, 2, 3]) // a one-shot, then its _loop run
  expect(frameOf(-3, 3, 0)).toBe(0)
})

test('a projectile draws its _shot run, or its _left run once its owner is in another move', () => {
  const box = {x: 0, y: 0, w: 1, h: 1}
  const meta: SheetMeta = {
    frames: [],
    meta: {
      size: box, origin: box, frameTags: [], moveTags: ['fly', 'stay', 'none'], thrownTags: [],
    },
  }
  for (const name of [...missingTags(meta), 'fly_shot', 'stay_left']) {
    const from = meta.frames.length
    const n = name === 'fly_shot' ? 2 : 1
    for (let i = 0; i < n; i++) meta.frames.push({frame: {...box, x: from + i}, spriteSourceSize: box, sourceSize: box})
    meta.meta.frameTags.push({name, from, to: from + n - 1})
  }
  const sheet = buildSheet(meta, Texture.EMPTY)
  const x = (move: number, frame: number, left: boolean) => sheet.shot(move, frame, left)?.frame.x
  const fly = meta.meta.frameTags.find((t) => t.name === 'fly_shot')!.from

  expect([0, 1, 2].map((f) => x(0, f, false))).toEqual([fly, fly + 1, fly])
  expect(x(0, 0, true)).toBe(fly)
  expect(x(1, 0, false)).toBeUndefined() // its body still draws it
  expect(x(1, 0, true)).toBe(fly + 2)
  expect(x(2, 0, true)).toBeUndefined()
})
