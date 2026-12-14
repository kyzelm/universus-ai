import {Texture} from 'pixi.js'
import {expect, test} from 'vitest'

import {STATE_NAMES} from '../sim/wasm'
import {ATTACK, BLOCKSTUN, buildSheet, frameOf, missingTags, type SheetMeta} from './sprites'

test('a run plays through, then cycles from loopFrom', () => {
  const at = (length: number, loopFrom: number) => [0, 1, 2, 3, 4, 5, 6].map((f) => frameOf(f, length, loopFrom))
  expect(at(3, 0)).toEqual([0, 1, 2, 0, 1, 2, 0]) // a loop
  expect(at(3, 2)).toEqual([0, 1, 2, 2, 2, 2, 2]) // a one-shot holds its last frame
  expect(at(5, 2)).toEqual([0, 1, 2, 3, 4, 2, 3]) // a one-shot, then its _loop run
  expect(frameOf(-3, 3, 0)).toBe(0)
})

const box = {x: 0, y: 0, w: 1, h: 1}

/** A sheet of one-frame tags, with `extra` tags of the lengths given, and where each tag starts. */
function sheetOf(moveTags: string[], extra: Record<string, number>) {
  const meta: SheetMeta = {
    frames: [],
    meta: {size: box, origin: box, frameTags: [], moveTags, thrownTags: []},
  }
  const at: Record<string, number> = {}
  for (const name of [...missingTags(meta), ...Object.keys(extra)]) {
    const n = extra[name] ?? 1
    at[name] = meta.frames.length
    for (let i = 0; i < n; i++) {
      meta.frames.push({frame: {...box, x: at[name] + i}, spriteSourceSize: box, sourceSize: box})
    }
    meta.meta.frameTags.push({name, from: at[name], to: at[name] + n - 1})
  }
  return {sheet: buildSheet(meta, Texture.EMPTY), at}
}

test('a move opens with its _to_ run when it comes out of the move that run is for', () => {
  const {sheet, at} = sheetOf(['tap', 'poke', 'held'], {tap_to_held: 2, crouch_end: 1})
  const x = (frame: number, from: string) => sheet.texture(ATTACK, frame, 2, '', from, false, false).frame.x

  expect([0, 1, 2].map((f) => x(f, 'tap'))).toEqual([at.tap_to_held, at.tap_to_held + 1, at.held])
  expect(x(0, 'poke')).toBe(at.held)
  expect(sheet.texture(0, 0, 0, '', 'crouch', false, false).frame.x).toBe(at.crouch_end)
  expect(sheet.tag(ATTACK, 0)).toBe('tap')
})

test('a projectile draws its _shot run, or its _left run once its owner is in another move', () => {
  const {sheet, at} = sheetOf(['fly', 'stay', 'none'], {fly_shot: 2, stay_left: 1})
  const x = (move: number, frame: number, left: boolean) => sheet.shot(move, frame, left)?.frame.x
  const fly = at.fly_shot

  expect([0, 1, 2].map((f) => x(0, f, false))).toEqual([fly, fly + 1, fly])
  expect(x(0, 0, true)).toBe(fly)
  expect(x(1, 0, false)).toBeUndefined() // its body still draws it
  expect(x(1, 0, true)).toBe(at.stay_left)
  expect(x(2, 0, true)).toBeUndefined()
})

test('a block taken crouching draws blockstun_crouch, whatever came before it; any other block blockstun', () => {
  const {sheet, at} = sheetOf([], {blockstun_crouch: 1})
  const x = (from: string, crouched: boolean) => sheet.texture(BLOCKSTUN, 0, -1, '', from, false, false, crouched).frame.x

  expect(x('walk_b', true)).toBe(at.blockstun_crouch)
  expect(x('crouch', false)).toBe(at.blockstun)
})

test('a crouching move recovers into the crouch loop, not the ease down from standing', () => {
  const {sheet, at} = sheetOf(['2MK'], {crouch: 3, crouch_loop: 2})
  const x = (from: string) => sheet.texture(STATE_NAMES.indexOf('crouch'), 0, -1, '', from, false, false).frame.x

  expect(x('2MK')).toBe(at.crouch_loop)
  expect(x('blockstun')).toBe(at.crouch_loop)
  expect(x('idle')).toBe(at.crouch)
})
