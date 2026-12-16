/** Sprite sheets: Aseprite's export read into per-tag texture runs. */

import {Assets, Rectangle, Texture} from 'pixi.js'

import {STATE_NAMES} from '../sim/wasm'

interface Rect {x: number; y: number; w: number; h: number}

/** Aseprite's JSON export, trimmed, plus the move table the generator adds (D113). */
export interface SheetMeta {
  /** `frame` is the drawing's pixels on the sheet, `spriteSourceSize` where they sit in the cell. */
  frames: {frame: Rect; spriteSourceSize: Rect; sourceSize: {w: number; h: number}}[]
  meta: {
    size: {w: number; h: number}
    origin: {x: number; y: number}
    frameTags: {name: string; from: number; to: number}[]
    moveTags: string[]
    /** Move index to the tag the other fighter plays while this move throws them, or ''. */
    thrownTags: string[]
  }
}

export interface Sheet {
  /**
   * The sheet's origin as a Pixi anchor, so a sprite placed at the fighter's simulated position
   * lands with its feet there.
   */
  readonly anchor: {x: number; y: number}
  /**
   * The texture a fighter in this state is on; `thrownBy` is the other fighter's `thrownTag`, `from`
   * the `tag` it was in before this one, `airborne` whether it is above the floor, `hit` whether its
   * move has connected, `crouched` whether the stun it is in was taken crouching.
   */
  texture(
    state: number, stateFrame: number, moveIndex: number, thrownBy: string, from: string, airborne: boolean,
    hit: boolean, crouched?: boolean,
  ): Texture
  /** The tag of this state or move, before anything that depends on the other fighter. */
  tag(state: number, moveIndex: number): string
  /** The tag this fighter's current move puts the other fighter in, or '' if it is not throwing. */
  thrownTag(state: number, moveIndex: number): string
  /**
   * This move's projectile on a match frame, from its `<tag>_shot` run (D184). One the fighter's own
   * drawing shows has a `<tag>_left` run instead, for when its owner has `left` the move.
   */
  shot(moveIndex: number, frame: number, left: boolean): Texture | null
  /** This move's drawing with `left` frames of its super freeze to go, from its `<tag>_freeze` run (D214), or null. */
  freeze(moveIndex: number, left: number): Texture | null
}

export const ATTACK = STATE_NAMES.indexOf('attack')
export const BLOCKSTUN = STATE_NAMES.indexOf('blockstun')
export const THROWN = STATE_NAMES.indexOf('thrown')

/** State to tag. */
const STATE_TAG: Record<string, string> = {
  idle: 'idle',
  walkF: 'walk_f',
  walkB: 'walk_b',
  crouch: 'crouch',
  dash: 'dash',
  backdash: 'dash_b',
  prejump: 'prejump',
  air: 'jump',
  attack: '', // the move names it, not the state
  hitstun: 'hitstun',
  blockstun: 'blockstun',
  landing: 'landing',
  thrown: 'thrown',
  knockdown: 'knockdown',
}

/** Tags that cycle for as long as the state lasts. */
const LOOPS = new Set(['idle', 'walk_f', 'walk_b'])

/** Which frame of a run a fighter `stateFrame` frames in shows: straight through, then cycling from `loopFrom`. */
export function frameOf(stateFrame: number, length: number, loopFrom: number): number {
  const f = Math.max(stateFrame, 0)
  return f < length ? f : loopFrom + ((f - loopFrom) % (length - loopFrom))
}

/** The tag a fighter in this state draws from, or '' if there is none. */
export function tagFor(meta: SheetMeta, state: number, moveIndex: number, thrownBy = ''): string {
  if (state === ATTACK) return meta.meta.moveTags[moveIndex] ?? ''
  // A tech, or a throw that outlasts the thrower's move, has no thrower and plays plain `thrown`.
  if (state === THROWN && thrownBy) return thrownBy
  return STATE_TAG[STATE_NAMES[state]] ?? ''
}

/** Every tag the sheet is asked for but does not carry, deduplicated. */
export function missingTags(meta: SheetMeta): string[] {
  const have = new Set(meta.meta.frameTags.map((t) => t.name))
  const want = new Set<string>()

  for (const name of STATE_NAMES) {
    const tag = STATE_TAG[name]
    if (tag === undefined) want.add(`<state ${name} has no tag>`)
    else if (tag) want.add(tag)
  }
  for (const tag of meta.meta.moveTags) want.add(tag)

  return [...want].filter((t) => !have.has(t)).sort()
}

/** Slices a loaded sheet into per-tag texture runs. */
export function buildSheet(meta: SheetMeta, base: Texture): Sheet {
  const missing = missingTags(meta)
  if (missing.length > 0) {
    throw new Error(`sprites: sheet is missing ${missing.length} tag(s): ${missing.join(', ')}`)
  }

  const textures = new Map<string, Texture[]>()
  for (const tag of meta.meta.frameTags) {
    const run: Texture[] = []
    for (let i = tag.from; i <= tag.to; i++) {
      const {frame: f, spriteSourceSize: t, sourceSize: c} = meta.frames[i]
      run.push(new Texture({
        source: base.source,
        frame: new Rectangle(f.x, f.y, f.w, f.h),
        orig: new Rectangle(0, 0, c.w, c.h),
        trim: new Rectangle(t.x, t.y, t.w, t.h),
      }))
    }
    textures.set(tag.name, run)
  }

  // A one-shot tag holds its last frame, or goes on into its `<tag>_loop` run if the sheet has one (D148).
  const runs = new Map<string, {run: Texture[]; loopFrom: number}>()
  for (const [name, run] of textures) {
    const tail = textures.get(`${name}_loop`) ?? []
    const loopFrom = LOOPS.has(name) ? 0 : tail.length ? run.length : run.length - 1
    runs.set(name, {run: [...run, ...tail], loopFrom})
  }

  const idle = runs.get('idle')!
  const cell = meta.frames[0].sourceSize

  return {
    anchor: {x: meta.meta.origin.x / cell.w, y: meta.meta.origin.y / cell.h},
    texture(state, stateFrame, moveIndex, thrownBy, from, airborne, hit, crouched) {
      // Startup validation means every tag resolves, so the fallbacks below are for the two things
      // it cannot cover.
      let tag = tagFor(meta, state, moveIndex, thrownBy)
      // A hit in the air has its own reaction, if the sheet has one (D153).
      if (tag === 'hitstun' && airborne && runs.has('hitstun_air')) tag = 'hitstun_air'
      // A block taken crouching is a low block and has its own run, if the sheet has one (D196).
      if (tag === 'blockstun' && crouched && runs.has('blockstun_crouch')) tag = 'blockstun_crouch'
      // A move that has not connected plays its `<tag>_whiff` run, if the sheet has one (D160).
      if (state === ATTACK && !hit && runs.has(`${tag}_whiff`)) tag = `${tag}_whiff`
      // A knockdown after a throw starts on the floor, because the throw drew the fall (D155).
      if (tag === 'knockdown' && from === 'thrown' && runs.has('knockdown_floor')) tag = 'knockdown_floor'
      // Idle opens with the `<from>_end` run of what it came from (D151), a move with its `<from>_to_<move>` run (D187).
      const open = textures.get(tag === 'idle' ? `${from}_end` : `${from}_to_${tag}`)
      if (open && stateFrame < open.length) return open[Math.max(stateFrame, 0)]
      // A crouching move or block recovers crouched (D200, D205), so its crouch skips the ease down from standing.
      if (tag === 'crouch' && (meta.meta.moveTags.includes(from) || from === 'blockstun')) stateFrame += textures.get('crouch')!.length
      const {run, loopFrom} = runs.get(tag) ?? idle
      return run[frameOf(stateFrame, run.length, loopFrom)]
    },
    shot(moveIndex, frame, left) {
      const tag = meta.meta.moveTags[moveIndex]
      const run = textures.get(`${tag}_shot`) ?? (left ? textures.get(`${tag}_left`) : undefined)
      return run ? run[frame % run.length] : null
    },
    freeze(moveIndex, left) {
      const run = textures.get(`${meta.meta.moveTags[moveIndex]}_freeze`)
      return run && left > 0 ? run[Math.max(run.length - left, 0)] : null
    },
    tag: (state, moveIndex) => tagFor(meta, state, moveIndex),
    thrownTag(state, moveIndex) {
      return state === ATTACK ? (meta.meta.thrownTags[moveIndex] ?? '') : ''
    },
  }
}

const metas = new Map<string, Promise<SheetMeta>>()

/** One character's sheet JSON, fetched once for the menu and the match alike. */
export function sheetMeta(name: string): Promise<SheetMeta> {
  let p = metas.get(name)
  if (!p) {
    p = fetch(`/sprites/${name}.json`).then((res) => {
      if (!res.ok) throw new Error(`sprites: /sprites/${name}.json (${res.status})`)
      return res.json() as Promise<SheetMeta>
    })
    metas.set(name, p)
  }
  return p
}

/** Fetches and slices one character's sheet. */
export async function loadSheet(name: string): Promise<Sheet> {
  const meta = await sheetMeta(name)
  const base: Texture = await Assets.load(`/sprites/${name}.png`)
  // The renderer draws at display resolution, so sprites are magnified on the GPU now, not by the
  // browser's CSS scale.
  base.source.scaleMode = 'nearest'
  return buildSheet(meta, base)
}
