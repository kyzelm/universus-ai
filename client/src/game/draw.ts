import {type Application, Container, Graphics, Sprite, Text, type Texture} from 'pixi.js'
import {MAX_ROLLBACK, TIMELINE, type Netplay} from '../net/netplay'
import {
  BAR_UNITS,
  type Box,
  COUNTER_NAMES,
  EVENT_BLOCK,
  EVENT_HIT,
  EVENT_KNOCKDOWN,
  EVENT_SLAM,
  EVENT_SUPER,
  EVENT_THROWN,
  type Limits,
  type PlayerSnapshot,
  type Snapshot,
  stageGeometry,
} from '../sim/wasm'
import {seconds} from './hud'
import {ATTACK, THROWN, type Sheet} from './sprites'

/** Everything Pixi draws: the scene, built once, and one draw per displayed frame. */

/** 398x224, as near 16:9 as whole pixels get at the CPS3 board's height (D138, D142): one sprite pixel is one screen pixel at rest. */
export const VIEW_W = 398
export const VIEW_H = 224

/** Pixels per sim unit; the screen spans the sim's 166-unit camera at rest (D140, D142). */
const SCALE = 2.4
const GROUND_PX = 204
/** The floor's back edge, drawn above the feet so fighters stand on the floor and not at its edge. */
const FLOOR_BACK_PX = GROUND_PX - 12
/** Stage art is 320 px tall with the feet on y=300: the sky above the screen is there for zooming out. */
const STAGE_FEET = 300
/** The camera zooms out to this much, to keep a jump's head and both fighters on screen (D141). */
const ZOOM_MIN = 0.8
/** Sim units kept in view above the higher fighter's feet, and beside each; 20 keeps the round-start distance unzoomed. */
const HEAD_ROOM = 50
const SIDE_ROOM = 20
/** Screen pixels at the top a head should stay under; small, so a head may pass behind the bars. */
const TOP_PX = 8
/** How long the zoom takes to close most of the way to where it is heading, in ms. */
const ZOOM_EASE_MS = 200

/** Debug box colours, the convention every fighting game debug view uses. */
const PUSH_COLOR = 0x4a8ce0
const HURT_COLOR = 0x4ae08c
const HIT_COLOR = 0xe0574a

/** Effect colours, one per event flag. */
const EVENT_COLORS: readonly (readonly [number, number])[] = [
  [EVENT_HIT, 0xffe08a],
  [EVENT_BLOCK, 0x8ac8ff],
  [EVENT_THROWN, 0xffa84a],
  [EVENT_KNOCKDOWN, 0xff7a4a],
  [EVENT_SUPER, 0xd08aff],
]

/** How long a spark lives, in display frames. */
const SPARK_FRAMES = 10
const SPARK_RADIUS = 8

/** How long the super flash fades for, in display frames. */
const FLASH_FRAMES = 20

/** The rollback visualiser (01 Thesis/Supervisor Deliverables.md). */
const STRIP_COL = 1
const STRIP_H = 5
const STRIP_DEPTH_H = 10
const STRIP_X = 6
const STRIP_Y = VIEW_H - 16

/** Clean, predicted, corrected — indexed by the FRAME_* constants. */
const STRIP_COLORS = [0x3a7a4a, 0xd8a53a, 0xe0574a]

/** What the loop hands the scene besides the snapshot. */
export interface Overlay {
  net: Netplay | null
  /** Replaces the round announcement when set. */
  banner: string
  /** The lab's readouts, or null outside training. */
  lab: {inputs: string[]; advantage: string; dummy: string} | null
}

export interface Scene {
  /** Starts a spark for every event flag in bits, at that seat's fighter. */
  spark(snap: Snapshot, seat: number, bits: number): void
  draw(snap: Snapshot, o: Overlay): void
  setHud(text: string): void
  /** Drops what belonged to the match that just ended and seats the next one's characters. */
  reset(chars: readonly [number, number]): void
}

/** Builds the stage, back to front. `sheets` is the whole roster, by index. */
export function createScene(
  app: Application, sheets: Sheet[], chars: readonly [number, number], stage: Texture, showBoxes: boolean,
  training: boolean, debug: boolean,
): Scene {
  // The world scrolls under a fixed camera; the stage layer does not.
  const world = new Container()
  // Balance data, read once from the sim so the view frames what it collides.
  const {stageHalf, camHalf} = stageGeometry()
  // The screen is the sim's camera, to within a pixel (16:9 at 224 is not a whole width); balance
  // data that disagrees more would hide fighters.
  if (Math.abs(2 * camHalf * SCALE - VIEW_W) > 1) throw new Error(`cameraHalfWidth ${camHalf} does not fill a ${VIEW_W} px screen`)
  // The bars' full scale, re-read on reset because a new match can bring new characters.
  let lim = sim.limits()
  // The zoom eases toward its target; zoomAt 0 makes the next draw jump straight there.
  let zoom = 1
  let zoomAt = 0
  // How far a slam still jolts the screen, in px: it starts at the slam's hitstop, so a heavier one shakes harder (D213).
  let shake = 0
  app.stage.addChild(world)

  world.addChild(new Graphics().rect(-2000, FLOOR_BACK_PX, 4000, 200).fill(0x2a2f38))

  // The background is part of the world, so the sim's camera scrolls it with the fighters.
  const backdrop = new Sprite(stage)
  backdrop.anchor.set(0.5, 0)
  backdrop.y = GROUND_PX - STAGE_FEET
  world.addChild(backdrop)

  // Fighters go under the overlay: boxes are a thing drawn *on* a character.
  const fighters = [new Sprite(), new Sprite()]
  const bodies = new Container({sortableChildren: true, children: fighters})
  // The state each fighter is in and the one before it: the only thing the view remembers, for a
  // stand-up that plays over the start of idle (D151).
  const inTag = ['', '']
  const cameFrom = ['', '']
  world.addChild(bodies)
  // Each seat's sheet, set again on every reset because an online match is seated on connect().
  let seats: Sheet[] = []
  const cast = (pair: readonly [number, number]) => {
    seats = pair.map((c) => sheets[c])
    fighters.forEach((f, i) => f.anchor.set(seats[i].anchor.x, seats[i].anchor.y))
  }
  cast(chars)

  // Projectiles fly in front of both fighters; the pool grows to the most that were ever up at once.
  const shots = new Container<Sprite>()
  world.addChild(shots)

  const boxes = new Graphics()
  boxes.visible = showBoxes
  world.addChild(boxes)

  // Sparks live in the world, not on the stage.
  const sparkLayer = new Graphics()
  world.addChild(sparkLayer)

  // The super flash sits over the world and under the bars.
  const flash = new Graphics().rect(0, 0, VIEW_W, VIEW_H).fill(0xffffff)
  flash.alpha = 0
  app.stage.addChild(flash)
  let flashLife = 0

  const bars = [new Graphics(), new Graphics()]
  bars.forEach((b) => app.stage.addChild(b))

  const addText = (x: number, y: number, ax: number, ay: number, fontSize: number,
    fill = 0x8a94a6, fontWeight: 'bold' | 'normal' = 'normal'): Text => {
    const t = new Text({text: '', style: {fill, fontFamily: 'monospace', fontSize, fontWeight}})
    t.position.set(x, y)
    t.anchor.set(ax, ay)
    app.stage.addChild(t)
    return t
  }

  // The combo readout, one per seat.
  const combos = [0, 1].map((seat) =>
    addText(seat ? VIEW_W - 6 : 6, 24, seat, 0, 7, 0xe0c04a, 'bold'))

  // The round clock and the announcement.
  const timer = addText(VIEW_W / 2, 3, 0.5, 0, 14, 0xe8ecf2, 'bold')
  const announce = addText(VIEW_W / 2, 80, 0.5, 0.5, 16, 0xe8ecf2, 'bold')

  const strip = new Graphics()
  app.stage.addChild(strip)
  const stripKey = addText(STRIP_X, STRIP_Y + STRIP_H + 1, 0, 0, 5)
  const hud = addText(4, 34, 0, 0, 6)

  // The lab overlay. One column per seat, at the edges the fighters spend least time against.
  const inputCols = training ? [addText(4, 96, 0, 0, 6), addText(VIEW_W - 4, 96, 1, 0, 6)] : null
  // Over the column for the seat it drives, so what the dummy is doing and what it is pressing read
  // as one thing.
  const dummyText = training ? addText(VIEW_W - 4, 88, 1, 0, 6) : null
  // Named for the frame advantage on screen, not the netplay one.
  const advText = training ? addText(VIEW_W / 2, 22, 0.5, 0, 8) : null

  const sparks: {x: number; y: number; life: number; color: number}[] = []

  return {
    spark(snap, seat, bits) {
      const p = snap.players[seat]
      for (const [bit, color] of EVENT_COLORS) {
        // ponytail: drawn where the fighter is now, not where they were on the event's own frame.
        if (bits & bit) sparks.push({x: p.x, y: p.y, life: SPARK_FRAMES, color})
      }
      if (bits & EVENT_SUPER) flashLife = FLASH_FRAMES
      if (bits & EVENT_SLAM) shake = snap.hitstop
    },

    setHud(text) {
      hud.text = text
    },

    reset(pair) {
      inTag.fill('')
      cameFrom.fill('')
      sparks.length = 0
      flashLife = 0
      shake = 0
      zoomAt = 0
      lim = sim.limits()
      cast(pair)
    },

    draw(snap, {net, banner, lab}) {
      // The sim's camera, zoomed out about the ground line when a fighter is high, held up or floored by a throw (D212), or the two are far apart.
      const [a, b] = snap.players
      const fitH = (GROUND_PX - TOP_PX) / ((Math.max(a.y, b.y) + HEAD_ROOM) * SCALE)
      const fitW = VIEW_W / ((Math.abs(a.x - b.x) + 2 * SIDE_ROOM) * SCALE)
      const thrown = inTag.some((tag, i) => tag === 'thrown' || (tag === 'knockdown' && cameFrom[i] === 'thrown'))
      const target = thrown ? ZOOM_MIN : Math.max(ZOOM_MIN, Math.min(1, fitH, fitW))
      // Eased in time, not per draw, so a 120 Hz screen zooms no faster than a 60 Hz one.
      const now = performance.now()
      zoom += (target - zoom) * (1 - Math.exp(-(now - zoomAt) / ZOOM_EASE_MS))
      zoomAt = now
      const z = zoom
      // A wider screen keeps further from the walls, so it never shows past them.
      const edge = stageHalf - camHalf / z
      const cx = Math.max(-edge, Math.min(edge, snap.camX))
      world.scale.set(z)
      // Rounded to device pixels: whole game pixels made the scaled ground saw up and down while zooming.
      const r = app.renderer.resolution
      const snapPx = (v: number) => Math.round(v * r) / r
      // Downwards only: above the ground there is stage to show, under the screen there is none.
      const jolt = shake % 2 ? 0 : shake / 2
      if (shake > 0) shake--
      world.position.set(snapPx(VIEW_W / 2 - cx * SCALE * z), snapPx(GROUND_PX * (1 - z) + jolt))

      flash.alpha = (0.6 * flashLife) / FLASH_FRAMES
      if (flashLife > 0) flashLife--

      sparkLayer.clear()
      for (let i = sparks.length - 1; i >= 0; i--) {
        const s = sparks[i]
        const t = s.life / SPARK_FRAMES
        sparkLayer
          .circle(s.x * SCALE, GROUND_PX - (s.y + 24) * SCALE, SPARK_RADIUS * (1.4 - t))
          .stroke({color: s.color, width: 1, alpha: t})
        if (--s.life <= 0) sparks.splice(i, 1)
      }

      // The animation is a function of the snapshot and of the state each fighter left.
      for (let i = 0; i < fighters.length; i++) {
        const p = snap.players[i]
        const f = fighters[i]
        const tag = seats[i].tag(p.state, p.moveIndex)
        if (tag !== inTag[i]) [cameFrom[i], inTag[i]] = [inTag[i], tag]
        // A thrown fighter plays the victim half of whichever grab the other fighter is in (D143).
        const o = snap.players[1 - i]
        const thrownBy = seats[1 - i].thrownTag(o.state, o.moveIndex)
        f.texture = seats[i].freeze(p.moveIndex, snap.freeze) ?? seats[i].texture(p.state, p.stateFrame, p.moveIndex, thrownBy, cameFrom[i], p.y > 0, p.hasHit > 0, p.crouched > 0)
        f.position.set(Math.round(p.x * SCALE), Math.round(GROUND_PX - p.y * SCALE))
        // Facing is the sim's, and it flips the sprite rather than the data.
        f.scale.set(p.facing, 1)
        // The attacker is in front, so the energy off his fist lands on the opponent and not behind them.
        // A held victim is in front of him, its drawing already cut where the thrower's arms go round it (D218).
        f.zIndex = p.state === ATTACK ? 1 : thrownBy && p.state === THROWN ? 2 : 0
      }

      for (const s of shots.children) s.visible = false
      snap.projectiles.forEach(({box, owner, move, facing}, i) => {
        const s = shots.children[i] ?? shots.addChild(new Sprite())
        const texture = seats[owner].shot(move, snap.frame, snap.players[owner].moveIndex !== move)
        if (!texture) return
        s.visible = true
        s.texture = texture
        s.anchor.set(seats[owner].anchor.x, seats[owner].anchor.y)
        s.position.set(Math.round((box.x + box.w / 2) * SCALE), Math.round(GROUND_PX - (box.y + box.h / 2) * SCALE))
        s.scale.set(facing, 1)
      })

      boxes.clear()
      if (boxes.visible) {
        for (const p of snap.players) drawBoxes(boxes, p)
        for (const {box} of snap.projectiles) drawHitbox(boxes, box)
      }
      setText(timer, `${seconds(snap.timer)}`)
      setText(announce, banner)

      for (let i = 0; i < bars.length; i++) {
        drawBars(bars[i], snap.players[i], i, snap.wins[i], lim)
        // The combo belongs to the player taking it.
        setCombo(combos[1 - i], snap.players[i])
      }

      // Rollback made visible.
      if (net && debug) {
        drawTimeline(strip, net)
        setText(stripKey, 'clean · predicted · corrected   ▏= rollback landed, height = depth')
      } else {
        strip.clear()
        setText(stripKey, '')
      }

      // Every frame, unlike the HUD: an input display that refreshed twice a second would not show
      // the input it exists to show.
      if (lab && inputCols && advText && dummyText) {
        for (let seat = 0; seat < inputCols.length; seat++) setText(inputCols[seat], lab.inputs[seat])
        setText(advText, lab.advantage)
        setText(dummyText, lab.dummy)
      }
    },
  }
}

/** Three seconds of frames, oldest on the left, coloured by what each was simulated from. */
function drawTimeline(g: Graphics, net: Netplay): void {
  g.clear()
  const end = net.frame - 1
  const first = end - TIMELINE + 1

  g.rect(STRIP_X, STRIP_Y - STRIP_DEPTH_H, TIMELINE * STRIP_COL, STRIP_DEPTH_H + STRIP_H).fill({
    color: 0x0e1014,
    alpha: 0.55,
  })

  let runStart = 0
  let runKind = -1

  const flush = (until: number) => {
    if (runKind < 0) return
    const x = STRIP_X + runStart * STRIP_COL
    g.rect(x, STRIP_Y, (until - runStart) * STRIP_COL, STRIP_H).fill(STRIP_COLORS[runKind])
  }

  for (let i = 0; i < TIMELINE; i++) {
    const packed = net.sample(first + i)
    const kind = packed < 0 ? -1 : packed & 3
    if (kind !== runKind) {
      flush(i)
      runStart = i
      runKind = kind
    }

    // Ticks are drawn per frame rather than per run.
    const depth = packed < 0 ? 0 : packed >> 2
    if (depth > 0) {
      const h = (depth / MAX_ROLLBACK) * STRIP_DEPTH_H
      g.rect(STRIP_X + i * STRIP_COL, STRIP_Y - h, STRIP_COL, h).fill(0xe8ecf2)
    }
  }
  flush(TIMELINE)

  // The confirmed line: everything to its right is a prediction that can still be taken back, which
  // is also the line effects are fired up to.
  const c = net.confirmed - first
  if (c >= 0 && c < TIMELINE) {
    g.rect(STRIP_X + c * STRIP_COL, STRIP_Y - 3, 1, STRIP_H + 6).fill(0xe8ecf2)
  }
}

/** Sim coordinates are feet-origin, y up; the canvas is y down. */
function toScreen(b: Box): [number, number, number, number] {
  return [b.x * SCALE, GROUND_PX - (b.y + b.h) * SCALE, b.w * SCALE, b.h * SCALE]
}

function drawBoxes(g: Graphics, p: PlayerSnapshot): void {
  g.rect(...toScreen(p.pushbox)).stroke({color: PUSH_COLOR, width: 1})
  for (const b of p.hurtboxes) {
    g.rect(...toScreen(b)).fill({color: HURT_COLOR, alpha: 0.2}).stroke({color: HURT_COLOR, width: 1})
  }
  for (const b of p.hitboxes) drawHitbox(g, b)
}

function drawHitbox(g: Graphics, b: Box): void {
  g.rect(...toScreen(b)).fill({color: HIT_COLOR, alpha: 0.3}).stroke({color: HIT_COLOR, width: 1})
}

const BAR_W = 150

const EMPTY_COLOR = 0x2a2f38

const WIN_COLOR = 0xe8ecf2

const HEALTH_COLOR = 0xd8c15a

const SUPER_COLOR = 0xc86ee0

/** Health, then the super meter. */
function drawBars(g: Graphics, p: PlayerSnapshot, seat: number, wins: number, lim: Limits): void {
  const x = seat === 0 ? 6 : VIEW_W - 6 - BAR_W

  g.clear()
  g.rect(x, 5, BAR_W, 7).fill(EMPTY_COLOR)
  // Drains from the centre outward, so both bars empty toward the middle.
  const w = BAR_W * clamp01(p.health / lim.health[seat])
  g.rect(seat === 0 ? x + BAR_W - w : x, 5, w, 7).fill(HEALTH_COLOR)

  drawGauge(g, x, 14, 4, seat, p.super, lim.superMax / BAR_UNITS, SUPER_COLOR)

  // Round wins, as pips beside the health bar.
  for (let i = 0; i < lim.roundsToWin; i++) {
    const px = seat === 0 ? x + BAR_W + 4 + i * 6 : x - 4 - i * 6
    g.circle(px, 8.5, 2).fill(i < wins ? WIN_COLOR : EMPTY_COLOR)
  }
}

/** One segmented gauge. */
function drawGauge(
  g: Graphics,
  x: number,
  y: number,
  h: number,
  seat: number,
  value: number,
  bars: number,
  color: number,
): void {
  const gap = 1
  const segW = (BAR_W - gap * (bars - 1)) / bars

  for (let i = 0; i < bars; i++) {
    // Fills away from the outside edge of the screen, like health.
    const index = seat === 0 ? bars - 1 - i : i
    const sx = x + index * (segW + gap)
    const filled = clamp01(value / BAR_UNITS - i) * segW

    g.rect(sx, y, segW, h).fill(EMPTY_COLOR)
    g.rect(seat === 0 ? sx + segW - filled : sx, y, filled, h).fill(color)
  }
}

/** Assigning re-lays out the text, so only do it when it actually changed. */
function setText(t: Text, text: string): void {
  if (t.text !== text) t.text = text
}

function clamp01(v: number): number {
  return Math.max(0, Math.min(1, v))
}

/** Reads as "COUNTER · 3 hits", or nothing at all outside a combo. */
function setCombo(t: Text, defender: PlayerSnapshot): void {
  const parts = []
  if (defender.combo > 0) {
    if (COUNTER_NAMES[defender.counter]) parts.push(COUNTER_NAMES[defender.counter])
    parts.push(`${defender.combo} hit${defender.combo === 1 ? '' : 's'}`)
  }
  setText(t, parts.join(' · '))
}
