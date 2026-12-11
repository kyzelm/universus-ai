import type {Graphics} from 'pixi.js'

/** Kai's neurons: nodes joined like a network diagram, in whole pixels, in the violet of his drawn energy (D167, D179). */

interface Point {x: number; y: number}
interface Node extends Point {lit?: boolean}

const OUTLINE_COLOR = 0x2a1250
const LINE_COLOR = 0x8a3eff
const NODE_COLOR = 0xcfaeff
const PULSE_COLOR = 0xffffff

/** The Flickers: the one family whose chain is still drawn here and not in the sprite (D179). */
export const CHAINS = new Set(['236LK', '236MK', '236HK', '236K', '236KK'])
/** The fist of their extended punch, from the feet, in sim units. */
export const FIST = {x: 23, y: 36.5}
/** How wide the chain is, in pixels. */
const WIDE = 5

/** Keeps a tall network a diagram and not a solid mesh. */
const REACH = 30

/** Frames the chain takes to shoot out, to pull back, and how long it holds on to what it hit. */
const GROW = 3
const SHRINK = 6
const HOLD = 8

/** How much of the chain is out on this frame of its move, 0 to 1. */
export function chainLength(stateFrame: number, startup: number, active: number, hit: boolean): number {
  const last = startup + active - 1 + (hit ? HOLD : 0)
  const out = Math.min(1 - (startup - stateFrame) / GROW, 1 - (stateFrame - last) / SHRINK)
  return Math.max(0, Math.min(1, out))
}

/** Where a chain that connected ends: on the opponent, or just past the fist when they stand closer than that. */
export function chainEnd(fist: Point, foe: Point, facing: number): Point {
  return {x: fist.x + facing * Math.max(14, (foe.x - fist.x) * facing), y: foe.y + 30}
}

/** The layers of a network filling a box this many pixels big. */
export function nodes(w: number, h: number): Point[][] {
  const layers = Math.max(3, Math.round(w / 20) + 1)
  const rows = Math.max(2, Math.round(h / 24))
  return Array.from({length: layers}, (_, l) => {
    const n = l === 0 || l === layers - 1 ? rows : rows + 1
    return Array.from({length: n}, (_, i) => ({x: 3 + ((w - 6) * l) / (layers - 1), y: (h * (i + 0.5)) / n}))
  })
}

/** A straight line as the pixels it covers. */
export function pixels(a: Point, b: Point): Point[] {
  const [x, y] = [Math.round(a.x), Math.round(a.y)]
  const [dx, dy] = [Math.round(b.x) - x, Math.round(b.y) - y]
  const n = Math.max(1, Math.abs(dx), Math.abs(dy))
  return Array.from({length: n + 1}, (_, i) => ({x: x + Math.round((dx * i) / n), y: y + Math.round((dy * i) / n)}))
}

/** Squares on the pixel grid: the lines, then the nodes over them, all over one dark outline like the sprites have. */
function paint(g: Graphics, lines: [Point, Point][], dots: Node[]): void {
  const line = lines.flatMap(([a, b]) => pixels(a, b))
  const dot = dots.map((p) => ({...p, x: Math.round(p.x), y: Math.round(p.y)}))
  for (const p of line) g.rect(p.x - 1, p.y - 1, 3, 3)
  for (const p of dot) g.rect(p.x - 2, p.y - 2, 5, 5)
  g.fill(OUTLINE_COLOR)
  for (const p of line) g.rect(p.x, p.y, 1, 1)
  g.fill(LINE_COLOR)
  for (const lit of [false, true]) {
    const some = dot.filter((p) => !!p.lit === lit)
    for (const p of some) g.rect(p.x - 1, p.y - 1, 3, 3)
    if (some.length) g.fill(lit ? PULSE_COLOR : NODE_COLOR)
  }
}

/** Joins every node to the next layer's nodes within REACH px of its height. */
function drawLayers(g: Graphics, layers: Node[][]): void {
  paint(g, layers.slice(1).flatMap((layer, l) => layers[l].flatMap((a) =>
    layer.filter((b) => Math.abs(a.y - b.y) < REACH).map((b): [Point, Point] => [a, b]))), layers.flat())
}

/** A network filling a box: its nodes drift, and a pulse runs through its layers. */
export function drawNetwork(g: Graphics, frame: number, x: number, y: number, w: number, h: number): void {
  const layers = nodes(w, h)
  const pulse = Math.floor(frame / 3) % layers.length
  drawLayers(g, layers.map((layer, l) => layer.map((p, i) => (
    {x: x + p.x, y: y + p.y + 2 * Math.sin(frame * 0.25 + l * 2 + i * 3), lit: l === pulse}))))
}

/** A chain from one point to another, single nodes and pairs in turn: a wave and pulses run along it, and it tapers. */
export function chainLayers(from: Point, to: Point, frame: number, slack: number): Node[][] {
  const dx = to.x - from.x
  const dy = to.y - from.y
  const long = Math.hypot(dx, dy) || 1
  const steps = 2 * Math.max(1, Math.round(long / 22))
  return Array.from({length: steps + 1}, (_, i) => {
    const t = i / steps
    const wave = slack * WIDE * Math.sin(Math.PI * t) * Math.sin(i * 1.3 - frame * 0.9)
    const lit = (i + 4 * steps - Math.floor(frame / 2)) % 4 === 0
    const at = (o: number) => ({x: from.x + dx * t - (dy / long) * o, y: from.y + dy * t + (dx / long) * o, lit})
    const half = WIDE * (1.2 - 0.7 * t)
    return i % 2 === 0 ? [at(wave)] : [at(wave - half), at(wave + half)]
  })
}

/** Slack while it shoots out or pulls back, taut at full length. */
export function drawChain(g: Graphics, from: Point, to: Point, frame: number, out: number): void {
  drawLayers(g, chainLayers(from, to, frame, out < 1 ? 1 : 0.35))
}

/** Short branches turning around the fist, where the chain grows from. */
export function drawKnot(g: Graphics, fist: Point, frame: number): void {
  const branches = Array.from({length: 5}, (_, k): [Point, Node] => {
    const a = (k * 2 * Math.PI) / 5 + frame * 0.2
    const long = 7 + 3 * Math.sin(frame * 0.7 + k * 2)
    const at = (r: number) => ({x: fist.x + Math.cos(a) * r, y: fist.y + Math.sin(a) * r})
    return [at(4), {...at(4 + long), lit: (k + Math.floor(frame / 3)) % 5 < 2}]
  })
  paint(g, branches, branches.map(([, end]) => end))
}
