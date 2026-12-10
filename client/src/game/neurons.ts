import type {Graphics} from 'pixi.js'

/** Kai's neurons: layers of nodes joined like a network diagram, flat grey and white (D167). */

interface Point {x: number; y: number}

const NODE_COLOR = 0xe8ecf2
const LINE_COLOR = 0x8a94a6

/** Keeps a tall network a diagram and not a solid mesh. */
const REACH = 30

/** Frames the chain takes to shoot out, to pull back, and how long it holds on to what it hit. */
const GROW = 3
const SHRINK = 6
const HOLD = 12

/** How much of the chain is out on this frame of its move, 0 to 1. */
export function chainLength(stateFrame: number, startup: number, active: number, hit: boolean): number {
  const last = startup + active - 1 + (hit ? HOLD : 0)
  const out = Math.min(1 - (startup - stateFrame) / GROW, 1 - (stateFrame - last) / SHRINK)
  return Math.max(0, Math.min(1, out))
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

/** Joins every node to the next layer's nodes within REACH px of its height, then draws the nodes over the lines. */
function drawLayers(g: Graphics, layers: Point[][]): void {
  layers.slice(1).forEach((layer, l) => {
    for (const a of layers[l]) {
      for (const b of layer) if (Math.abs(a.y - b.y) < REACH) g.moveTo(a.x, a.y).lineTo(b.x, b.y)
    }
  })
  g.stroke({color: LINE_COLOR, width: 1})
  for (const p of layers.flat()) g.circle(p.x, p.y, 2)
  g.fill(NODE_COLOR)
}

export function drawNetwork(g: Graphics, x: number, y: number, w: number, h: number): void {
  drawLayers(g, nodes(w, h).map((layer) => layer.map((p) => ({x: x + p.x, y: y + p.y}))))
}

/** A thin network stretched from one point to another: single nodes and pairs, in turn. */
export function drawChain(g: Graphics, from: Point, to: Point): void {
  const dx = to.x - from.x
  const dy = to.y - from.y
  const long = Math.hypot(dx, dy)
  const steps = 2 * Math.max(1, Math.round(long / 28))
  drawLayers(g, Array.from({length: steps + 1}, (_, i) => {
    const x = from.x + (dx * i) / steps
    const y = from.y + (dy * i) / steps
    return i % 2 === 0 ? [{x, y}] : [-5, 5].map((o) => ({x: x - (dy / long) * o, y: y + (dx / long) * o}))
  }))
}
