declare class Go {
  importObject: WebAssembly.Imports

  run(instance: WebAssembly.Instance): Promise<void>
}

/** The sim, as sim/wasm/main.go registers it; call it directly where this file adds nothing. */
declare global {
  let sim: {
    /** One frame from two input bitfields, then the snapshot is refreshed. */
    advance(p1: number, p2: number): void
    /** Restores the state at the start of `frame`. */
    rewind(frame: number): boolean
    eventsAt(frame: number): number
    reset(training?: boolean, ai?: boolean, c0?: number, c1?: number): void
    /** FNV-1a over the packed state. */
    checksum(): number
    /** Hash of the embedded character data. */
    dataVersion(): number
    numCharacters(): number
    characterName(i: number): string
    stageHalfWidth(): number
    cameraHalfWidth(): number
    /** What the bars are drawn against; read after every reset, since the characters can change. */
    limits(): Limits
    snapshotPtr(): number
    snapshotLen(): number
    noop(): void
    quit(): void
  }
}

/** 16.16 fixed-point scale. */
const ONE = 65536

/** Snapshot layout — the contract with sim/snapshot.go, which cannot check it from its side. */
const MAX_BOXES = 4
const BOX = 4 * 4
const HIT_OFF = 72 + MAX_BOXES * BOX
const PLAYER_SIZE = 13 * 4 + BOX + 2 * (4 + MAX_BOXES * BOX)
const HEADER = 10 * 4
const PROJ_OFF = HEADER + 2 * PLAYER_SIZE
const PROJ_SIZE = BOX + 3 * 4

/** Mirrors the state constants in sim/fighter.go, for the debug readout. */
export const STATE_NAMES = [
  'idle',
  'walkF',
  'walkB',
  'crouch',
  'dash',
  'backdash',
  'prejump',
  'air',
  'attack',
  'hitstun',
  'blockstun',
  'landing',
  'thrown',
  'knockdown',
]

/** Round phases, mirroring sim/round.go. */
export const PHASE_FIGHT = 0
export const PHASE_KO = 1
export const PHASE_ROUND_END = 2
export const PHASE_INTRO = 3
export const PHASE_MATCH_END = 4

/** No winner: a draw round, or a match that is still being played. */
export const NOBODY = -1

/** A bar of super meter, mirroring BarUnits in sim/resource.go. */
export const BAR_UNITS = 1000

/** Counter-hit classes, mirroring sim/damage.go. */
export const COUNTER_NAMES = ['', 'COUNTER', 'PUNISH COUNTER']

/** Effect flags, mirroring sim/events.go. */
export const EVENT_HIT = 1 << 0
export const EVENT_BLOCK = 1 << 1
export const EVENT_THROWN = 1 << 2
export const EVENT_KNOCKDOWN = 1 << 3
export const EVENT_SUPER = 1 << 4
export const EVENT_ATTACK = 1 << 5
export const EVENT_FIREBALL = 1 << 6
export const EVENT_JUMP = 1 << 7
export const EVENT_LAND = 1 << 8
export const EVENT_KO = 1 << 9
export const EVENT_FIGHT = 1 << 10
export const EVENT_CLASH = 1 << 11
export const EVENT_SLAM = 1 << 12

/** How many frames of events the sim keeps, mirroring sim/rollback.go. */
export const EVENT_RING = 64

export interface Box {
  x: number
  y: number
  w: number
  h: number
}

export interface PlayerSnapshot {
  x: number
  y: number
  facing: number
  moveIndex: number
  state: number
  stateFrame: number
  health: number
  super: number
  /** Hits taken without recovering; 0 when not in a combo. */
  combo: number
  /** Class of the most recent hit taken — index into COUNTER_NAMES. */
  counter: number
  /** 1 while this player may act. */
  actionable: number
  /** Hits the current move has landed; 0 for a move that has not connected. */
  hasHit: number
  crouched: number
  pushbox: Box
  hurtboxes: Box[]
  hitboxes: Box[]
}

export interface ProjectileSnapshot {
  box: Box
  /** The seat that fired it, and the move in that fighter's list. */
  owner: number
  move: number
  facing: number
}

export interface Snapshot {
  frame: number
  camX: number
  hitstop: number
  /** Frames of super freeze left. */
  freeze: number
  /** Round phase — one of the PHASE_* constants. */
  phase: number
  /** The round clock, in frames. */
  timer: number
  /** Rounds won, per seat. */
  wins: number[]
  /** Who took the round just decided, or NOBODY for a draw. */
  roundWinner: number
  /** Match winner once the phase is PHASE_MATCH_END, NOBODY until then. */
  winner: number
  players: PlayerSnapshot[]
  /** Live projectiles, packed from the front. */
  projectiles: ProjectileSnapshot[]
}

let mem: WebAssembly.Memory
let view: DataView
let loading: Promise<void> | undefined

/** Fetches and starts the sim. */
export function loadSim(): Promise<void> {
  return (loading ??= fetchAndInit())
}

async function fetchAndInit(): Promise<void> {
  const res = await fetch('/main.wasm')
  const type = res.headers.get('content-type')
  if (!res.ok || type !== 'application/wasm') {
    throw new Error(`sim: /main.wasm not served as wasm (${res.status}, ${type})`)
  }
  await initSim(res)
}

/** Starts the sim from an already-obtained module. */
export async function initSim(src: Response | BufferSource): Promise<void> {
  const go = new Go()
  const {instance} =
    src instanceof Response
      ? await WebAssembly.instantiateStreaming(src, go.importObject)
      : await WebAssembly.instantiate(src, go.importObject)

  // go.run resolves only when the sim calls quit, so it is deliberately not awaited.
  void go.run(instance)

  mem = instance.exports.mem as WebAssembly.Memory
  view = newView()
}

function newView(): DataView {
  return new DataView(mem.buffer, sim.snapshotPtr(), sim.snapshotLen())
}

/** The snapshot buffer. */
function snapshot(): DataView {
  if (view.buffer !== mem.buffer) view = newView()
  return view
}

/** What happened on a frame, per seat. */
export function eventsAt(frame: number): [number, number] {
  const packed = sim.eventsAt(frame)
  return [packed & 0xffff, (packed >>> 16) & 0xffff]
}

/** Everything about a match that is chosen before frame 0 and cannot be read back out of its input log. */
export interface Setup {
  training: boolean
  ai: boolean
  chars: [number, number]
}

/** Starts a fresh match. */
export function reset(training = false, ai = false, chars: [number, number] = [0, 0]): void {
  sim.reset(training, ai, chars[0], chars[1])
}

/** The roster, as the character select needs it. */
export function roster(): {index: number; name: string}[] {
  return Array.from({length: sim.numCharacters()}, (_, index) => ({
    index,
    name: sim.characterName(index),
  }))
}

/** Half the stage and half the screen, in units — balance data, read once. */
export function stageGeometry(): {stageHalf: number; camHalf: number} {
  return {stageHalf: sim.stageHalfWidth(), camHalf: sim.cameraHalfWidth() / ONE}
}

/** What the bars are drawn against, from the data rather than a copy of it. */
export interface Limits {
  /** Each seat's full health, for the characters the current match is played with. */
  health: [number, number]
  /** The whole gauge, in meter units. */
  superMax: number
  roundsToWin: number
}

function readBox(v: DataView, o: number): Box {
  return {
    x: v.getInt32(o, true) / ONE,
    y: v.getInt32(o + 4, true) / ONE,
    w: v.getInt32(o + 8, true) / ONE,
    h: v.getInt32(o + 12, true) / ONE,
  }
}

function readBoxList(v: DataView, countOffset: number): Box[] {
  const n = v.getUint32(countOffset, true)
  const out: Box[] = []
  for (let i = 0; i < n && i < MAX_BOXES; i++) {
    out.push(readBox(v, countOffset + 4 + i * BOX))
  }
  return out
}

// ponytail: allocates a small object graph per frame.
export function readSnapshot(): Snapshot {
  const v = snapshot()
  return {
    frame: v.getUint32(0, true),
    camX: v.getInt32(4, true) / ONE,
    hitstop: v.getInt32(8, true),
    phase: v.getInt32(12, true),
    timer: v.getInt32(16, true),
    wins: [v.getInt32(20, true), v.getInt32(24, true)],
    roundWinner: v.getInt32(28, true),
    winner: v.getInt32(32, true),
    freeze: v.getInt32(36, true),
    players: [0, 1].map((i) => {
      const o = HEADER + i * PLAYER_SIZE
      return {
        x: v.getInt32(o, true) / ONE,
        y: v.getInt32(o + 4, true) / ONE,
        facing: v.getInt32(o + 8, true),
        moveIndex: v.getInt32(o + 12, true),
        state: v.getInt32(o + 16, true),
        stateFrame: v.getInt32(o + 20, true),
        health: v.getInt32(o + 24, true),
        super: v.getInt32(o + 28, true),
        combo: v.getInt32(o + 32, true),
        counter: v.getInt32(o + 36, true),
        actionable: v.getInt32(o + 40, true),
        hasHit: v.getInt32(o + 44, true),
        crouched: v.getInt32(o + 48, true),
        pushbox: readBox(v, o + 52),
        hurtboxes: readBoxList(v, o + 68),
        hitboxes: readBoxList(v, o + HIT_OFF),
      }
    }),
    projectiles: Array.from({length: v.getUint32(PROJ_OFF, true)}, (_, i) => {
      const o = PROJ_OFF + 4 + i * PROJ_SIZE
      return {
        box: readBox(v, o),
        owner: v.getInt32(o + BOX, true),
        move: v.getInt32(o + BOX + 4, true),
        facing: v.getInt32(o + BOX + 8, true),
      }
    }),
  }
}
