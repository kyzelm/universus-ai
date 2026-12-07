import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest'
import {FALLBACK_MS, negotiate, socketURL, type Connectors, type Signal} from './room'
import type {Connection, Peer} from './peer'

/** Drains pending microtasks and any timer due now. */
const flush = () => vi.advanceTimersByTimeAsync(0)

/** What this end picked in the character select: its own fighter only. */
const PICK = 1

function fakeSignal() {
  const sent: string[] = []
  const relayed: ArrayBuffer[] = []
  const state = {closed: false}
  let text: (t: string) => void = () => {}
  let binary: (d: ArrayBuffer) => void = () => {}

  const relayPeer: Peer = {send: (d) => relayed.push(d), close: () => {}, open: true}

  const signal: Signal = {
    send: (t) => sent.push(t),
    onText: (cb) => (text = cb),
    onBinary: (cb) => (binary = cb),
    asPeer: () => relayPeer,
    close: () => (state.closed = true),
  }

  return {
    signal,
    sent,
    relayed,
    state,
    arrive: (t: string) => text(t),
    arriveBinary: (d: ArrayBuffer) => binary(d),
  }
}

function fakeConnectors() {
  const accepted: string[] = []
  const state = {closed: false, offers: 0, answers: 0}
  const channel: Peer = {send: () => {}, close: () => {}, open: true}

  let connect!: (p: Peer) => void
  const conn: Connection = {
    localBlob: 'local-blob',
    ready: new Promise<Peer>((resolve) => (connect = resolve)),
    accept: async (blob) => void accepted.push(blob),
    close: () => (state.closed = true),
  }

  const connectors: Connectors = {
    host: async () => {
      state.offers++
      return conn
    },
    guest: async (offer) => {
      state.answers++
      accepted.push(offer)
      return conn
    },
  }

  return {connectors, accepted, state, channel, connect: () => connect(channel)}
}

describe('room negotiation', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  it('hosts: offers, takes the answer, and plays P2P when the channel opens', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()

    const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
    sig.arrive('host')
    await flush()

    expect(rtc.state.offers).toBe(1)
    expect(sig.sent).toEqual(['local-blob'])

    sig.arrive('their-answer')
    sig.arrive('pick 0')
    await flush()
    expect(rtc.accepted).toEqual(['their-answer'])

    rtc.connect()
    await flush()

    const s = await session
    expect(s.kind).toBe('p2p')
    expect(s.seat).toBe(0)
    expect(s.peer).toBe(rtc.channel)
    // The verdict goes out, then the room is no longer needed.
    expect(sig.sent).toEqual(['local-blob', 'p2p 1,0'])
    expect(sig.state.closed).toBe(true)
  })

  // D15. The channel that never opens is the whole reason the relay exists.
  it('hosts: falls back to the relay after five seconds and says so', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()
    const got: ArrayBuffer[] = []

    const session = negotiate(sig.signal, (d) => got.push(d), PICK, rtc.connectors)
    sig.arrive('host')
    await flush()
    sig.arrive('their-answer')
    sig.arrive('pick 0')

    await vi.advanceTimersByTimeAsync(FALLBACK_MS - 1)
    expect(sig.sent).toEqual(['local-blob'])

    await vi.advanceTimersByTimeAsync(1)
    const s = await session

    expect(s.kind).toBe('relay')
    expect(sig.sent).toEqual(['local-blob', 'relay 1,0'])
    // The socket is the transport now, so it stays open and the peer connection does not.
    expect(sig.state.closed).toBe(false)
    expect(rtc.state.closed).toBe(true)

    // Binary frames on the room are the match from here on.
    const packet = new Uint8Array([1, 2, 3]).buffer
    sig.arriveBinary(packet)
    expect(got).toEqual([packet])
  })

  it('joins: answers the offer and takes seat 1', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()

    const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
    sig.arrive('guest')
    await flush()

    // Nothing is sent before the offer arrives — there is nothing to answer yet.
    expect(sig.sent).toEqual([])

    sig.arrive('their-offer')
    await flush()
    expect(rtc.accepted).toEqual(['their-offer'])
    // The answer, then its own fighter and nobody else's.
    expect(sig.sent).toEqual(['local-blob', 'pick 1'])

    rtc.connect()
    sig.arrive('p2p 0,1')
    await flush()

    const s = await session
    expect(s.kind).toBe('p2p')
    expect(s.seat).toBe(1)
  })

  /** The host decides for both, and a guest whose own channel did open still plays over the relay. */
  it('joins: follows the relay verdict even with a working channel', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()

    const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
    sig.arrive('guest')
    await flush()
    sig.arrive('their-offer')
    await flush()

    rtc.connect()
    sig.arrive('relay 0,1')
    await flush()

    expect((await session).kind).toBe('relay')
  })

  it('joins: refuses a P2P verdict it cannot honour', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()

    const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
    sig.arrive('guest')
    await flush()
    sig.arrive('their-offer')
    await flush()

    sig.arrive('p2p 0,1') // and the channel never opens here
    const failed = expect(session).rejects.toThrow(/never connected/)
    await vi.advanceTimersByTimeAsync(FALLBACK_MS)
    await failed
  })

  /** The host seats both picks, the way it picks the transport. */
  it('joins: plays the pair the host seated', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()

    const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
    sig.arrive('guest')
    await flush()
    sig.arrive('their-offer')
    await flush()

    rtc.connect()
    sig.arrive('p2p 0,1')
    await flush()

    expect((await session).chars).toEqual([0, 1])
  })

  it('hosts: seats itself as P1 and the guest\'s pick as P2', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()

    const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
    sig.arrive('host')
    await flush()
    sig.arrive('their-answer')
    sig.arrive('pick 2')
    await flush()
    rtc.connect()
    await flush()

    expect((await session).chars).toEqual([1, 2])
    expect(sig.sent).toEqual(['local-blob', 'p2p 1,2'])
  })

  // A guest that sends no pick is running a different build.
  it('hosts: refuses a pick that is not one', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()

    const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
    sig.arrive('host')
    await flush()
    sig.arrive('their-answer')
    sig.arrive('pick x')
    await expect(session).rejects.toThrow(/where a character belongs/)
  })

  // A verdict that parses as a transport and not as a pair is a peer running a different build, and
  // the match it would start is one that desyncs on frame 0 with nothing to point at.
  it('joins: refuses a verdict with no pair in it', async () => {
    const sig = fakeSignal()
    const rtc = fakeConnectors()

    const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
    sig.arrive('guest')
    await flush()
    sig.arrive('their-offer')
    await flush()

    rtc.connect()
    sig.arrive('p2p')
    await expect(session).rejects.toThrow(/where a character pair belongs/)
  })

  /** A queued match is recorded server-side and its id rides on the role frame. */
  it('carries the match id when the pairing was recorded', async () => {
    for (const [opening, want] of [
      ['guest 42', 42],
      ['guest', 0],
    ] as const) {
      const sig = fakeSignal()
      const rtc = fakeConnectors()

      const session = negotiate(sig.signal, () => {}, PICK, rtc.connectors)
      sig.arrive(opening) // the role frame is what carries the id
      await flush()
      sig.arrive('their-offer')
      await flush()

      rtc.connect()
      sig.arrive('p2p 0,1')
      await flush()

      expect((await session).matchID).toBe(want)
    }
  })

  it('fails on a room that does not speak the protocol', async () => {
    const sig = fakeSignal()
    const session = negotiate(sig.signal, () => {}, PICK, fakeConnectors().connectors)

    sig.arrive('room full')
    await expect(session).rejects.toThrow(/where a role belongs/)
  })
})

describe('socketURL', () => {
  // A page on https may not open a ws:// socket, which is exactly the case a remote session runs
  // in.
  it('takes scheme and address from the page, and lets ?relay override', () => {
    expect(socketURL('/ws?room=AB', new URL('http://box:5173/'))).toBe('ws://box:5173/ws?room=AB')
    expect(socketURL('/ws?room=AB', new URL('https://tunnel.test/'))).toBe('wss://tunnel.test/ws?room=AB')
    expect(socketURL('/ws/queue?mode=casual', new URL('https://tunnel.test/?relay=ws://localhost:8080'))).toBe(
      'ws://localhost:8080/ws/queue?mode=casual',
    )
  })
})
