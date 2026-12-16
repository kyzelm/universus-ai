import {playEvents} from './sound'
import {Application, Assets, type Texture} from 'pixi.js'
import {CLEAN, createLink, type Impairment, type Link} from '../net/impair'
import {createNetplay, depthP99, type Netplay} from '../net/netplay'
import type {Peer} from '../net/peer'
import {eventsAt, loadSim, NOBODY, PHASE_MATCH_END, readSnapshot, reset, roster, type Setup} from '../sim/wasm'
import type {Bot} from './bot'
import {encodeLog} from './log'
import {awaitStanding, uploadResult, type Standing} from '../net/report'
import {createClock, STEP_MS} from './clock'
import {createScene, VIEW_H, VIEW_W} from './draw'
import {createEvents} from './events'
import {createDummy, type DummyMode} from './dummy'
import {announcement, averageDepth, costByDepth, costHud, localHud, netHud} from './hud'
import {createInput} from './input'
import {loadSheet} from './sprites'
import {advantageText, createLab} from './lab'
import {createSamples} from './stats'
import {STAGES} from '../stages'
import {fitScale} from '../arcade'

/** The loop: input, the fixed step, netplay, and what gets reported. */

/** Displayed frames between HUD refreshes, counted off the display and not off the sim frame. */
const HUD_EVERY = 30

/** Samples behind the HUD's cost line, ten seconds: sorting a whole session for it would slow the frames being measured. */
const HUD_WINDOW = 600

/** Frames between pings. */
const PING_EVERY = 30

/** Silence that counts as a disconnect (02 Architecture/Transport and Connectivity.md). */
const DISCONNECT_MS = 3000

export interface Game {
  /** The session so far in the replay log format. */
  inputLog(): Blob
  /** Switch from local play to netplay over a connected peer. */
  connect(peer: Peer, seat: 0 | 1, session?: MatchSession): void
  /** Feed a packet in. */
  receive(data: ArrayBuffer): void
  /** True in the lab. */
  readonly training: boolean
  /** The characters this run was started with. */
  readonly chars: [number, number]
  /** Starts the match over, in the same mode. */
  restart(): void
  /** Picks what the dummy does with seat 2. */
  setDummy(mode: DummyMode): void
  /** Stops or restarts the sim while the Esc menu is open; ignored once connected, since netplay cannot wait. */
  pause(on: boolean): void
  /**
   * The figures the HUD draws, as plain numbers, for the measurement harness (01 Thesis/Measurement
   * Methodology.md).
   */
  measure(): Record<string, unknown>
  /** Sets the artificial network conditions applied to arriving packets. */
  impair(cfg: Impairment): void
  dispose(): void
}

/** How a match ended, for the result screen. */
export interface MatchResult {
  /** The winning seat. */
  winner: 0 | 1
  /** Whether the local player won, online only. */
  won?: boolean
  /** What the ladder made of it, once the server has said. */
  standing?: Standing
}

/** What the room agreed on, as the game needs it. */
export interface MatchSession {
  chars?: [number, number]
  matchID?: number
  transport?: 'p2p' | 'relay'
}

/** How a run is started; everything is optional and off by default. */
export interface GameOptions {
  bot?: Bot
  training?: boolean
  ai?: boolean
  chars?: [number, number]
  /** The backdrop's name, one of STAGES; random when absent. */
  stage?: string
  showBoxes?: boolean
  /** Draws the HUD text and the rollback strip. */
  debug?: boolean
  /** Waits for connect() before simulating anything: an online match has no local half. */
  hold?: boolean
  /** Input pairs from a log, played instead of the keyboard. */
  replay?: readonly number[]
  onResult?(r: MatchResult): void
}

/** Starts the sim, the render loop and the input layer. */
export async function startGame(parent: HTMLElement, o: GameOptions = {}): Promise<Game> {
  const {bot, training = false, ai = false, showBoxes = false, debug = false, replay} = o
  const onResult = o.onResult ?? (() => {})
  let chars = o.chars ?? ([0, 0] as [number, number])
  /** True while nothing may be simulated: before an online match connects, after a replay ends. */
  let holding = o.hold ?? false
  /** How many replay frames have been played. */
  let played = 0
  await loadSim()
  // The characters arrive from the URL, so they are user input and clamped here.
  const count = sim.numCharacters()
  chars = [chars[0] % count, chars[1] % count]
  reset(training, ai, chars)

  // Every character's sheet, by roster index: an online match learns its pair only on connect().
  const sheets = await Promise.all(roster().map((c) => loadSheet(c.name.toLowerCase())))

  const app = new Application()
  await app.init({width: VIEW_W, height: VIEW_H, background: 0x14161a, antialias: false})
  parent.appendChild(app.canvas)

  // Sharp bilinear: drawn at the next whole number of device pixels per game pixel, so every pixel
  // is the same size, then shrunk smoothly by the browser to fill the window.
  const fit = () => {
    const k = fitScale()
    app.canvas.style.width = `${VIEW_W * k}px`
    app.canvas.style.height = `${VIEW_H * k}px`
    parent.style.setProperty('--row', `${k}px`)
    app.renderer.resize(VIEW_W, VIEW_H, Math.ceil(k * devicePixelRatio))
  }
  fit()
  addEventListener('resize', fit)

  // The stage is view-only: one picture behind the fighters, never in GameState.
  const stageName = o.stage ?? STAGES[Math.floor(Math.random() * STAGES.length)]
  const stage: Texture = await Assets.load(`/stages/${stageName}.png`)
  const scene = createScene(app, sheets, chars, stage, showBoxes, training, debug)
  const lab = training ? createLab() : null
  const dummy = training ? createDummy() : null

  const input = createInput()
  const clock = createClock()
  let stepCost = createSamples()
  let stepRecent = createSamples(HUD_WINDOW)

  // Wall-clock time between displayed frames.
  let frameCost = createSamples()
  let frameRecent = createSamples(HUD_WINDOW)
  let longFrames = 0

  let net: Netplay | null = null
  let link: Link | null = null
  // The match this session was recorded as, and whether it has ended.
  let matchID = 0
  let ended = false
  let disposed = false
  let transport: 'p2p' | 'relay' | undefined
  /** Which seat this end is driving, once connected. */
  let mySeat: 0 | 1 = 0
  /** The peer stopped sending. */
  let opponentLeft = false
  let paused = false
  /** What the server made of the upload, for the HUD. */
  let uploadStatus = ''
  let ticks = 0
  let hudTicks = 0

  // Every playtest is a free regression log, and the corpus is worth more than any single test in
  // here — but only if it is actually recorded.
  const recorded: number[] = []

  /** The session so far in the replay log format. */
  const logBytes = (): ArrayBuffer => {
    const src = net ? net.log : recorded
    const setup: Setup = net ? {training: false, ai: false, chars} : {training, ai, chars}
    return encodeLog(setup, sim.dataVersion(), src)
  }

  /** Uploads a finished ranked or casual match, then waits for the ladder. */
  const report = (n: Netplay, id: number, winner: 0 | 1, result: MatchResult) => {
    const s = n.stats
    void uploadResult(id, {
      // The sim counts seats from 0 and the server from 1.
      winner: winner + 1,
      // The frames the log actually contains, which is what the server replays and counts — not the
      // frame this end had simulated to, which on a disconnect runs past the last confirmed input.
      endFrame: n.log.length / 2,
      chars,
      disconnect: opponentLeft,
      transport,
      rttMs: s.rtt.count ? Math.round(s.rtt.percentile(50)) : 0,
      rollbackAvg: averageDepth(s),
      inputLog: new Uint8Array(logBytes()),
      checksums: n.checksums(),
    })
      .then((status) => {
        uploadStatus = status
        return awaitStanding(id)
      })
      .then((standing) => {
        if (!disposed) onResult({...result, standing})
      })
  }

  // Effects fire from state, on confirmed frames, and never from inside the sim.
  const pump = createEvents(eventsAt)

  app.ticker.add((ticker) => {
    frameCost.push(ticker.deltaMS)
    frameRecent.push(ticker.deltaMS)
    // A frame that took longer than one and a half steps is one the display did not get.
    if (ticker.deltaMS > STEP_MS * 1.5) longFrames++

    // Once the opponent has gone the match is over (D51).
    for (let i = opponentLeft || holding || (paused && !net) ? 0 : clock.tick(ticker.deltaMS); i > 0; i--) {
      // A replay is a device too: the log's pair for this frame, and the end of the log is the end.
      if (replay && played * 2 >= replay.length) {
        holding = true
        break
      }
      const [keys, p2] = replay ? [replay[played * 2], replay[played * 2 + 1]] : input.poll()
      played++
      // The bot is a device: it stands in for the local player's keyboard and is read once per
      // fixed step, exactly where the keyboard is read.
      const p1 = bot ? bot.poll() : keys
      // So is the dummy, in the other seat.
      const p2in = dummy ? dummy.poll(readSnapshot(), p2) : p2

      const t0 = performance.now()
      if (net) {
        // WASD is always the local player, whichever seat they are in.
        net.step(p1)
        if (++ticks % PING_EVERY === 0) net.ping()
      } else {
        sim.advance(p1, p2in)
        // What the sim was fed, dummy included.
        recorded.push(p1, p2in)
      }
      const ms = performance.now() - t0
      stepCost.push(ms)
      stepRecent.push(ms)

      // Per simulated frame, not per displayed one.
      lab?.step(readSnapshot(), [p1, p2in])
    }

    const snap = readSnapshot()

    // Under netplay the confirmed line lags the simulated frame by the rollback window.
    pump.drain(net ? net.confirmed : snap.frame - 1, ({seat, bits}) => {
      scene.spark(snap, seat, bits)
      playEvents(bits)
    })

    // Three seconds of silence is a disconnect and the match ends there (02 Architecture/Transport
    // and Connectivity.md).
    if (net && !opponentLeft && net.silentMs() > DISCONNECT_MS) {
      opponentLeft = true
    }

    // The result goes up once the match is over and the frame is settled.
    const finished = snap.phase === PHASE_MATCH_END && snap.winner !== NOBODY &&
      (net === null || net.confirmed >= snap.frame)
    if (!ended && (finished || opponentLeft)) {
      ended = true
      const winner = (opponentLeft ? mySeat : snap.winner) as 0 | 1
      const result: MatchResult = net ? {winner, won: winner === mySeat} : {winner}
      onResult(result)
      if (net && matchID) report(net, matchID, winner, result)
    }

    scene.draw(snap, {
      net,
      // The disconnect takes the screen over.
      banner: opponentLeft
        ? 'OPPONENT DISCONNECTED\nYOU WIN'
        : replay && holding
          ? 'REPLAY ENDED'
          : announcement(snap),
      lab: lab && dummy && {
        inputs: [0, 1].map((seat) => lab.history(seat).join('\n')),
        advantage: advantageText(lab.advantage()),
        dummy: `DUMMY ${dummy.mode().toUpperCase()}`,
      },
    })

    // ponytail: no interpolation.
    if (debug && hudTicks++ % HUD_EVERY === 0) {
      const top = net ? netHud(net, link, uploadStatus) : localHud(snap)
      scene.setHud(`${top}\n${costHud(stepRecent, frameRecent, longFrames)}`)
    }
  })

  return {
    training,

    // A getter, not the value: connect() replaces the pair with the room's, and a field captured
    // here would still be reporting what this end picked.
    get chars() {
      return chars
    },

    restart() {
      ended = false
      played = 0
      holding = false
      reset(training, ai, chars)
      pump.reset()
      lab?.reset()
      scene.reset(chars)
      recorded.length = 0
    },

    setDummy(mode) {
      dummy?.setMode(mode)
    },

    pause(on) {
      paused = on
    },

    inputLog() {
      return new Blob([logBytes()], {type: 'application/octet-stream'})
    },

    connect(peer, seat, session) {
      // Never into a training match: the mode is in the state, so two ends that disagreed about it
      // would desync on frame 0.
      chars = (session?.chars ?? chars).map((c) => c % count) as [number, number]
      // Zero for a private match by code, which is not recorded.
      matchID = session?.matchID ?? 0
      transport = session?.transport
      mySeat = seat
      holding = false
      ended = false
      opponentLeft = false
      reset(false, false, chars)
      // The match restarts at frame 0, so what has been fired restarts with it.
      pump.reset()
      scene.reset(chars)
      ticks = 0
      longFrames = 0
      // Both ends of a measured run open the same URL, so the seat is the only thing that can make
      // the two input streams differ.
      bot?.reseed(seat + 1)
      net = createNetplay(sim, (data) => peer.send(data), seat)
      // Every arriving packet goes through the impairment layer, whatever it is set to.
      link = createLink((data) => net?.receive(data), CLEAN)
      net.hello()
    },

    receive(data) {
      if (link) link.receive(data)
      else net?.receive(data)
    },

    measure: () => ({
      connected: net !== null,
      frame: net ? net.frame : readSnapshot().frame,
      advantage: net?.advantage ?? 0,
      rttP50: net?.stats.rtt.percentile(50) ?? NaN,
      rttP99: net?.stats.rtt.percentile(99) ?? NaN,
      rollbacks: net?.stats.rollbacks ?? 0,
      mispredicted: net?.stats.mispredicted ?? 0,
      depthP99: net ? depthP99(net.stats.depths) : 0,
      frames: net?.stats.frames ?? 0,
      stalls: net?.stats.stalls ?? 0,
      skipped: net?.stats.skipped ?? 0,
      verified: net?.stats.verified ?? 0,
      desyncs: net?.stats.desyncs ?? 0,
      desyncFrame: net?.stats.desyncFrame ?? -1,
      dropped: net?.stats.dropped ?? 0,
      simP50: stepCost.percentile(50),
      simP99: stepCost.percentile(99),
      byDepth: costByDepth(stepCost, net),
      displayP50: frameCost.percentile(50),
      displayP99: frameCost.percentile(99),
      longFrames,
      impaired: link ? link.cfg : null,
      lost: link?.stats.dropped ?? 0,
    }),

    impair(cfg) {
      link?.set(cfg)
      // The cost numbers belong to the condition that produced them.
      stepCost = createSamples()
      stepRecent = createSamples(HUD_WINDOW)
      frameCost = createSamples()
      frameRecent = createSamples(HUD_WINDOW)
      longFrames = 0
      net?.resetStats()
    },

    dispose() {
      disposed = true
      input.dispose()
      link?.dispose()
      // The Go runtime keeps running: quit() cannot be undone and loadSim is cached, so a remount
      // would have no sim.
      removeEventListener('resize', fit)
      // Not `true`: that also empties Pixi's global pools, under any other game still running (StrictMode's second mount).
      app.destroy({removeView: true}, {children: true})
    },
  }
}
