import {useEffect, useRef, useState} from 'react'
import {play} from './audio'
import {decodeLog} from './game/log'
import {gridNav, useScreenScale} from './arcade'
import {account, matchHistory, replayLog, type PlayedMatch} from './net/account'
import {keyName, options, type Action} from './options'
import Options from './Options'
import {MODES, type Mode, type RunSetup} from './setup'

const MODE_LABELS: Record<Mode, string> = {
  local: 'local versus',
  ai: 'versus AI',
  training: 'training',
  online: 'online',
}

const MODE_HINTS: Record<Mode, string> = {
  local: 'two players, one machine',
  ai: 'a scripted opponent, no network',
  training: 'boxes, frame data, a five-mode dummy',
  online: 'rollback netcode, ranked, casual or a room code',
}

const TITLE = 'UNIVERSUS'

/** How long the VS screen holds once both seats have locked in. */
const VS_MS = 1500

/** The part of a sheet's JSON the menu reads. */
interface Sheet {
  frames: {frame: {x: number; y: number; w: number; h: number}}[]
  meta: {
    size: {w: number; h: number}
    origin: {x: number; y: number}
    frameTags: {name: string; from: number; to: number}[]
  }
}

const sheets = new Map<string, Promise<Sheet>>()

/** Each sheet's JSON, fetched once. */
function sheet(name: string): Promise<Sheet> {
  let p = sheets.get(name)
  if (!p) {
    p = fetch(`/sprites/${name}.json`).then((r) => r.json() as Promise<Sheet>)
    sheets.set(name, p)
  }
  return p
}

function idleTag(s: Sheet) {
  return s.meta.frameTags.find((t) => t.name === 'idle')
}

/** A fighter's idle loop, one cell per sim frame, its feet on the parent's position. */
export function Portrait({name, flip = false}: {name: string; flip?: boolean}) {
  const el = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let raf = 0
    let cancelled = false
    void sheet(name)
      .then((s) => {
        const idle = idleTag(s)
        if (cancelled || !idle || !el.current) return
        const div = el.current
        const {w, h} = s.frames[idle.from].frame
        const {x, y} = s.meta.origin
        div.style.width = `${w}px`
        div.style.height = `${h}px`
        div.style.marginLeft = `${-(flip ? w - x : x)}px`
        div.style.marginTop = `${-y}px`
        div.style.backgroundImage = `url(/sprites/${name}.png)`
        const start = performance.now()
        const tick = (now: number) => {
          const n = idle.to - idle.from + 1
          const f = s.frames[idle.from + (Math.floor(((now - start) * 60) / 1000) % n)].frame
          div.style.backgroundPosition = `${-f.x}px ${-f.y}px`
          raf = requestAnimationFrame(tick)
        }
        raf = requestAnimationFrame(tick)
      })
      .catch(() => {})
    return () => {
      cancelled = true
      cancelAnimationFrame(raf)
    }
  }, [name, flip])

  return (
    <div className="portrait">
      <div ref={el} className={flip ? 'flip' : ''} />
    </div>
  )
}

/** A grid cell's face: the first idle frame at half size, feet at (12, 52) so the head shows. */
function Icon({name}: {name: string}) {
  const el = useRef<HTMLDivElement>(null)

  useEffect(() => {
    void sheet(name)
      .then((s) => {
        const idle = idleTag(s)
        const div = el.current
        if (!idle || !div) return
        const f = s.frames[idle.from].frame
        const {origin, size} = s.meta
        div.style.backgroundImage = `url(/sprites/${name}.png)`
        div.style.backgroundSize = `${size.w / 2}px ${size.h / 2}px`
        div.style.backgroundPosition = `${12 - (f.x + origin.x) / 2}px ${52 - (f.y + origin.y) / 2}px`
      })
      .catch(() => {})
  }, [name])

  return <div ref={el} className="icon" />
}

type SelectAction = 'left' | 'right' | 'ok' | 'back'

/** What a key does on the select screen for one seat, from that seat's bindings (D127). */
function seatAction(seat: number, code: string): SelectAction | null {
  const b = options.keys[seat]
  if (code === b.left) return 'left'
  if (code === b.right) return 'right'
  if ([b.lp, b.mp, b.hp].includes(code)) return 'ok'
  if ([b.lk, b.mk, b.hk].includes(code)) return 'back'
  return null
}

interface SelectProps {
  mode: Mode
  roster: {index: number; name: string}[]
  scale: number
  onStart(setup: RunSetup): void
  onBack(): void
}

/**
 * Two seats, one grid. Local versus picks side by side; AI and training pick seat 1, then seat 2; online
 * picks only this player's fighter, and the opponent's is shown once a match is found.
 */
function Select({mode, roster, scale, onStart, onBack}: SelectProps) {
  const [cursors, setCursors] = useState<[number, number]>([0, Math.min(1, roster.length - 1)])
  const [locked, setLocked] = useState<[boolean, boolean]>([false, false])
  const solo = mode !== 'local'
  const online = mode === 'online'
  const done = locked[0] && (online || locked[1])
  const seat2 = mode === 'training' ? 'dummy' : mode === 'ai' ? 'cpu' : online ? 'opponent' : '2P'

  useEffect(() => {
    if (!done) return
    const mine = roster[cursors[0]].index
    // Online the second seat is a placeholder until the room seats the opponent's own pick.
    const chars: [number, number] = [mine, online ? mine : roster[cursors[1]].index]
    const t = setTimeout(() => onStart({mode, ai: mode === 'ai', chars}), VS_MS)
    return () => clearTimeout(t)
    // Nothing else changes once both seats lock, so these never restart the timer.
  }, [done, mode, online, roster, cursors, onStart])

  function act(seat: number, a: SelectAction) {
    if (done) return
    if (solo) seat = locked[0] ? 1 : 0
    if (a === 'back') {
      const undo = locked[seat] ? seat : solo && locked[0] ? 0 : -1
      play('back')
      if (undo >= 0) return setLocked((l) => (undo === 0 ? [false, l[1]] : [l[0], false]))
      if (!locked[0] && !locked[1]) onBack()
      return
    }
    if (locked[seat]) return
    if (a === 'ok') {
      play('confirm')
      return setLocked((l) => (seat === 0 ? [true, l[1]] : [l[0], true]))
    }
    const d = a === 'right' ? 1 : -1
    play('select')
    setCursors((c) => {
      const next: [number, number] = [c[0], c[1]]
      next[seat] = (c[seat] + d + roster.length) % roster.length
      return next
    })
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat) return
      for (const seat of [0, 1]) {
        const a = seatAction(seat, e.code)
        if (a) {
          e.preventDefault()
          return act(seat, a)
        }
      }
      const a = e.code === 'Enter' || e.code === 'Space' ? 'ok' : e.code === 'Escape' ? 'back' : null
      if (!a) return
      e.preventDefault()
      act(locked[0] ? 1 : 0, a)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  /** A click picks for whichever seat is still choosing. */
  function pick(i: number) {
    if (done) return
    const seat = locked[0] ? 1 : 0
    setCursors((c) => (seat === 0 ? [i, c[1]] : [c[0], i]))
    setLocked((l) => (seat === 0 ? [true, l[1]] : [l[0], true]))
    play('confirm')
  }

  // A lone player's second cursor waits until the first seat is decided; online it never comes.
  const shown = [true, !online && (!solo || locked[0])]

  return (
    <div className={`arcade select ${done ? 'done' : ''}`} key="select" style={{zoom: scale}}>
      <h1 className="heading">{MODE_LABELS[mode]}</h1>

      {[0, 1].map((seat) => (
        <div
          key={seat}
          className={`seat seat${seat} ${locked[seat] ? 'locked' : ''} ${shown[seat] ? '' : 'waiting'}`}
        >
          {online && seat === 1 ? (
            <b>?</b>
          ) : (
            <>
              <Portrait key={cursors[seat]} name={roster[cursors[seat]].name.toLowerCase()} flip={seat === 1} />
              <b>{roster[cursors[seat]].name}</b>
            </>
          )}
          <span>{seat === 1 ? seat2 : online ? 'you' : '1P'}</span>
        </div>
      ))}

      <div className="grid">
        {roster.map((c, i) => (
          <button key={c.index} type="button" aria-label={c.name} onClick={() => pick(i)}>
            <Icon name={c.name.toLowerCase()} />
            {[0, 1].map(
              (seat) =>
                shown[seat] &&
                cursors[seat] === i && (
                  <i
                    key={seat}
                    className={`cur cur${seat} ${locked[seat] ? 'locked' : ''}`}
                    data-tag={seat === 0 ? '1P' : '2P'}
                  />
                ),
            )}
          </button>
        ))}
      </div>

      {done && <p className="vs">VS</p>}

      <button type="button" className="back" onClick={() => act(locked[1] ? 1 : 0, 'back')}>
        back
      </button>
      <p className="blurb">punch select · kick back</p>
    </div>
  )
}

const MOVES: [string, string][] = [
  ['fireball', '↓↘→ + P'],
  ['uppercut', '→↓↘ + P  or →↓→'],
  ['super', '↓↘→↓↘→ + P or K'],
  ['ex special', 'motion + PP or KK'],
  ['throw', 'LP+LK or throw'],
]

const KEY_ROWS: [string, Action[]][] = [
  ['move', ['up', 'left', 'down', 'right']],
  ['punch', ['lp', 'mp', 'hp']],
  ['kick', ['lk', 'mk', 'hk']],
  ['throw', ['throw']],
]

/** A motion with its diagonal drawn as a turned arrow: the font has no diagonals. */
function motion(m: string) {
  return [...m].map((c, i) => (c === '↘' ? <i key={i} className="diag">→</i> : c))
}

/** The move list and both seats' keys, as a page of the arcade screen. */
export function Controls({onBack}: {onBack?: () => void}) {
  const back = useRef<HTMLButtonElement>(null)
  const inMenu = onBack !== undefined
  useEffect(() => {
    if (inMenu) back.current?.focus()
  }, [inMenu])

  return (
    <div className="pane" onKeyDown={(e) => gridNav(e, onBack)}>
      <h1 className="heading">controls</h1>
      <div className="table">
        {MOVES.map(([name, m]) => (
          <div key={name} className="tr">
            <span>{name}</span>
            <span className="wide">{motion(m)}</span>
          </div>
        ))}
        <div className="tr head">
          <span />
          <span>1P</span>
          <span>2P</span>
        </div>
        {KEY_ROWS.map(([name, actions]) => (
          <div key={name} className="tr">
            <span>{name}</span>
            {[0, 1].map((seat) => (
              <span key={seat}>{actions.map((a) => keyName(options.keys[seat][a])).join(' ')}</span>
            ))}
          </div>
        ))}
      </div>
      {onBack && (
        <button ref={back} type="button" data-r={0} onClick={onBack}>
          back
        </button>
      )}
      <p className="blurb">super: kai punches, torv kicks</p>
    </div>
  )
}

/** "11-22", local time. */
function shortDate(iso: string): string {
  const d = new Date(iso)
  return `${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

function outcome(m: PlayedMatch): string {
  if (m.verified === 'mismatch') return 'void'
  if (m.winner === null) return 'wait'
  return m.winner === m.seat ? 'win' : 'lose'
}

interface HistoryProps {
  roster: {index: number; name: string}[]
  onBack(): void
  onWatch(log: ArrayBuffer): void
}

/** The signed-in player's online matches; Enter plays one back from the stored log. */
function History({roster, onBack, onWatch}: HistoryProps) {
  const [rows, setRows] = useState<PlayedMatch[] | null>(null)
  const [status, setStatus] = useState('')
  const root = useRef<HTMLDivElement>(null)
  const signedIn = account() !== null

  useEffect(() => {
    if (!signedIn) return
    matchHistory()
      .then(setRows)
      .catch((e: Error) => setStatus(e.message))
  }, [signedIn])

  // The first match once the list arrives, back before then.
  useEffect(() => {
    root.current?.querySelector('button')?.focus()
  }, [rows])

  const name = (c: number) => roster[c]?.name ?? '?'
  const watch = (id: number) => {
    play('confirm')
    setStatus('loading the replay')
    replayLog(id)
      .then(onWatch)
      .catch((e: Error) => setStatus(e.message))
  }

  let note = status
  if (!note && !signedIn) note = 'sign in under online first'
  else if (!note && rows === null) note = 'loading'
  else if (!note && rows?.length === 0) note = 'no online matches yet'
  else if (!note) note = 'enter watches the replay'

  return (
    <div className="pane" ref={root} onKeyDown={(e) => gridNav(e, onBack)}>
      <h1 className="heading">history</h1>
      <div className="history">
        {rows?.map((m, i) => (
          <button key={m.id} type="button" data-r={i} onClick={() => watch(m.id)}>
            <span className={outcome(m)}>{outcome(m)}</span>
            <span>
              {name(m.chars[m.seat - 1])} v {name(m.chars[2 - m.seat])}
            </span>
            <span>{m.opponent}</span>
            <span>{shortDate(m.startedAt)}</span>
            <span>
              {m.lpChange === null ? (m.mode === 'ranked' ? '' : 'cas') : `${m.lpChange >= 0 ? '+' : ''}${m.lpChange}`}
            </span>
          </button>
        ))}
      </div>
      <button type="button" data-r={rows?.length ?? 0} onClick={onBack}>
        back
      </button>
      <p className="blurb">{note}</p>
    </div>
  )
}

export interface MenuProps {
  roster: {index: number; name: string}[]
  onStart(setup: RunSetup): void
  /** Open on this mode's character select, for "character select" after a match. */
  initial?: Mode
}

/** Title, then a character select. */
export default function Menu({roster, onStart, initial}: MenuProps) {
  const [mode, setMode] = useState<Mode | null>(initial ?? null)
  const [page, setPage] = useState<'controls' | 'options' | 'history' | null>(null)
  const [error, setError] = useState('')
  const file = useRef<HTMLInputElement>(null)
  const [started, setStarted] = useState(initial !== undefined)
  const [flash, setFlash] = useState(false)
  const [cursor, setCursor] = useState(0)
  const list = useRef<HTMLDivElement>(null)
  const scale = useScreenScale()

  function start() {
    play('confirm')
    setStarted(true)
    setFlash(true)
  }

  // Keyup, not keydown: Space clicks on keyup, and the first item already has focus by then.
  useEffect(() => {
    if (started) return
    window.addEventListener('keyup', start)
    return () => window.removeEventListener('keyup', start)
  }, [started])

  // Back on the title, the cursor returns to the item that was left.
  useEffect(() => {
    if (started && mode === null && page === null) list.current?.querySelectorAll('button')[cursor]?.focus()
  }, [started, mode, page, cursor])

  /** Up and down walk the list and wrap, like a cabinet's stick. */
  function moveCursor(e: React.KeyboardEvent<HTMLDivElement>) {
    const d = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0
    if (!d) return
    e.preventDefault()
    const buttons = [...e.currentTarget.querySelectorAll('button')]
    buttons[(cursor + d + buttons.length) % buttons.length].focus()
    play('select')
  }

  /** An input log is a whole run: its header carries the mode and the fighters. */
  function playLog(log: ArrayBuffer) {
    const {setup, inputs} = decodeLog(log)
    const mode: Mode = setup.training ? 'training' : setup.ai ? 'ai' : 'local'
    onStart({mode, ai: setup.ai, chars: setup.chars, replay: inputs})
  }

  async function watch(f: File | undefined) {
    if (!f) return
    try {
      playLog(await f.arrayBuffer())
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const toTitle = () => {
    play('back')
    setMode(null)
    setPage(null)
  }

  let screen
  if (mode !== null) {
    screen = <Select mode={mode} roster={roster} scale={scale} onStart={onStart} onBack={() => setMode(null)} />
  } else if (page !== null) {
    screen = (
      <div className="arcade page" key={page} style={{zoom: scale}}>
        {page === 'controls' && <Controls onBack={toTitle} />}
        {page === 'options' && <Options onBack={toTitle} />}
        {page === 'history' && <History roster={roster} onBack={toTitle} onWatch={playLog} />}
      </div>
    )
  } else {
    const open = (go: () => void) => () => {
      play('select')
      go()
    }
    const items: {label: string; hint: string; go(): void}[] = [
      ...MODES.map((m) => ({label: MODE_LABELS[m], hint: MODE_HINTS[m], go: open(() => setMode(m))})),
      {label: 'replay', hint: error || 'play back a saved input log', go: () => file.current?.click()},
      {label: 'history', hint: 'your online matches, replayable', go: open(() => setPage('history'))},
      {label: 'controls', hint: 'the move list and the keys', go: open(() => setPage('controls'))},
      {label: 'options', hint: 'volume and key bindings', go: open(() => setPage('options'))},
    ]
    screen = (
      <div className="arcade" key="title" style={{zoom: scale}} onClick={started ? undefined : start}>
        <h1 className="logo" aria-label={TITLE}>
          {[...TITLE].map((c, i) => (
            <span key={i} style={{'--i': i} as React.CSSProperties}>
              {c}
            </span>
          ))}
        </h1>
        <p className="tagline">a fighting game that rolls back</p>

        {started ? (
          <div className="modes" ref={list} onKeyDown={moveCursor}>
            {items.map((item, i) => (
              <button
                key={item.label}
                type="button"
                style={{'--i': i} as React.CSSProperties}
                onFocus={() => setCursor(i)}
                onMouseEnter={(e) => e.currentTarget.focus()}
                onClick={item.go}
              >
                {item.label}
              </button>
            ))}
            <input ref={file} type="file" hidden onChange={(e) => void watch(e.target.files?.[0])} />
          </div>
        ) : (
          <p className="start">press start</p>
        )}

        <p className="blurb">{started && items[cursor].hint}</p>
        <p className="credit">free play</p>
        {flash && <i className="flash" onAnimationEnd={() => setFlash(false)} />}
      </div>
    )
  }

  return <div className="cabinet">{screen}</div>
}
