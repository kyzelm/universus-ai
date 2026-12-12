import {Fragment, useEffect, useRef, useState} from 'react'
import {play} from './audio'
import {decodeLog} from './game/log'
import {sheetMeta, type SheetMeta} from './game/sprites'
import {gridNav, useScreenScale} from './arcade'
import {account, matchHistory, replayLog, type PlayedMatch} from './net/account'
import {options} from './options'
import Options from './Options'
import {MODES, type Mode, type RunSetup} from './setup'
import {STAGES} from './stages'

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

function idleTag(s: SheetMeta) {
  return s.meta.frameTags.find((t) => t.name === 'idle')
}

/** Frame `i` of a trimmed sheet on `div` at `scale`: its pixels, its size, and its offset from the feet. */
function placeFrame(div: HTMLDivElement, s: SheetMeta, i: number, scale: number, flip = false) {
  const {frame: f, spriteSourceSize: t} = s.frames[i]
  const {origin, size} = s.meta
  div.style.width = `${f.w * scale}px`
  div.style.height = `${f.h * scale}px`
  div.style.marginLeft = `${(flip ? origin.x - t.x - t.w : t.x - origin.x) * scale}px`
  div.style.marginTop = `${(t.y - origin.y) * scale}px`
  div.style.backgroundSize = `${size.w * scale}px ${size.h * scale}px`
  div.style.backgroundPosition = `${-f.x * scale}px ${-f.y * scale}px`
}

/** A fighter's idle loop, one cell per sim frame, its feet on the parent's position. */
export function Portrait({name, flip = false}: {name: string; flip?: boolean}) {
  const el = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let raf = 0
    let cancelled = false
    void sheetMeta(name)
      .then((s) => {
        const idle = idleTag(s)
        if (cancelled || !idle || !el.current) return
        const div = el.current
        div.style.backgroundImage = `url(/sprites/${name}.png)`
        const start = performance.now()
        const tick = (now: number) => {
          const n = idle.to - idle.from + 1
          placeFrame(div, s, idle.from + (Math.floor(((now - start) * 60) / 1000) % n), 1, flip)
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

/** A grid cell's face: the drawn portrait, or the head of the first idle frame for a fighter without one. */
function Icon({name}: {name: string}) {
  const el = useRef<HTMLDivElement>(null)
  const [drawn, setDrawn] = useState(true)

  useEffect(() => {
    void sheetMeta(name)
      .then((s) => {
        const idle = idleTag(s)
        const div = el.current
        if (!idle || !div) return
        div.style.backgroundImage = `url(/sprites/${name}.png)`
        placeFrame(div, s, idle.from, 1)
      })
      .catch(() => {})
  }, [name, drawn])

  return (
    <div className="icon">
      {drawn ? <img src={`/portraits/${name}.png`} alt="" onError={() => setDrawn(false)} /> : <div ref={el} />}
    </div>
  )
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
 * picks only this player's fighter, and the opponent's is shown once a match is found. Offline a stage
 * is picked once both seats lock; online the game draws one at random (D136).
 */
function Select({mode, roster, scale, onStart, onBack}: SelectProps) {
  const [cursors, setCursors] = useState<[number, number]>([0, Math.min(1, roster.length - 1)])
  const [locked, setLocked] = useState<[boolean, boolean]>([false, false])
  const solo = mode !== 'local'
  const online = mode === 'online'
  const [stageAt, setStageAt] = useState(0)
  const [stageLocked, setStageLocked] = useState(false)
  const seated = locked[0] && (online || locked[1])
  const picking = seated && !online && !stageLocked
  const done = seated && (online || stageLocked)
  const seat2 = mode === 'training' ? 'dummy' : mode === 'ai' ? 'cpu' : online ? 'opponent' : '2P'

  useEffect(() => {
    if (!done) return
    const mine = roster[cursors[0]].index
    // Online the second seat is a placeholder until the room seats the opponent's own pick.
    const chars: [number, number] = [mine, online ? mine : roster[cursors[1]].index]
    const stage = online ? undefined : STAGES[stageAt]
    const t = setTimeout(() => onStart({mode, chars, stage}), VS_MS)
    return () => clearTimeout(t)
    // Nothing else changes once both seats lock, so these never restart the timer.
  }, [done, mode, online, roster, cursors, stageAt, onStart])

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
    if (picking) {
      if (a === 'ok') {
        play('confirm')
        return setStageLocked(true)
      }
      play('select')
      return setStageAt((i) => (i + (a === 'right' ? 1 : -1) + STAGES.length) % STAGES.length)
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

      {seated && !online ? (
        <button type="button" className={`stagepick ${stageLocked ? 'locked' : ''}`} onClick={() => act(0, 'ok')}>
          <img src={`/stages/${STAGES[stageAt]}.png`} alt="" />
          <b>‹ {STAGES[stageAt]} ›</b>
        </button>
      ) : (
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
      )}

      {done && <p className="vs">VS</p>}

      <button type="button" className="back" onClick={() => act(locked[1] ? 1 : 0, 'back')}>
        back
      </button>
      <p className="blurb">{picking ? '←→ stage · punch select · kick back' : 'punch select · kick back'}</p>
    </div>
  )
}

/** A move on the controls page: name, input, what it does, and how deep it sits under the move it follows. */
type Move = [name: string, input: string, text: string, depth?: number]

/** Each fighter's moves by category and roster name: display text, kept out of the hashed data (D113). */
const MOVES: Record<string, Record<string, Move[]>> = {
  Kai: {
    special: [
      ['activation', '↓↘→ + K', 'A web of neurons thrown from his fist. The kick sets its reach.'],
      ['backprop', 'hold K', 'Keep the kick down: the web pulls them in.', 1],
      ['gradient step', 'K K, or ← K K', 'Out of backprop: a step in, or back out of reach.', 2],
      ['boost', 'P', 'After the step in: a punch that launches them.', 3],
      ['dropout', '↓↘→ + P', 'A burst at his fist that cancels fireballs. Short reach.'],
      ['forward pass', '→ + P', 'Out of dropout: the network sent across the screen.', 1],
      ['epoch', '↓↙← + P', 'Three punches on the move. EX is invincible until the first punch.'],
    ],
    super: [
      ['attention is all you need', '↓↘→↓↘→ + P', 'Three bars. A ball of neurons that bounces them while they touch it.'],
    ],
    'target combo': [
      ['input layer', 'LP, MP', 'Light punch into medium punch.'],
      ['output layer', 'MP, HP', 'Medium punch into a shove that puts them back at activation range.'],
    ],
  },
  Torv: {
    special: [
      ['grab', '→↘↓↙← + P', 'Command throw: it cannot be blocked.'],
      ['advance', '↓↙← + P', 'An armoured step forward that takes a hit and keeps going. HP hits twice.'],
    ],
    super: [['super', '↓↘→↓↘→ + K', 'Three bars. The armoured advance at full power.']],
    'target combo': [['double heavy', 'HP, HP', 'Heavy punch into a second heavy punch.']],
  },
}

/** What every fighter has. */
const UNIVERSAL: Move[] = [
  ['dash', '→ →, or ← ←', 'Two quick taps: a dash in, or a backdash out.'],
  ['throw', 'LP + LK, or throw', 'Close up, beats block. Press it back in time to tech.'],
  ['ex', 'special + PP or KK', 'Any special with two punches or two kicks: one bar for a stronger version.'],
]

/** Diagonals drawn as turned arrows: the font has none. */
const DIAGONALS: Record<string, string> = {'↘': '→', '↙': '↓'}

function motion(m: string) {
  return [...m].map((c, i) => (DIAGONALS[c] ? <i key={i} className="diag">{DIAGONALS[c]}</i> : c))
}

/** One fighter's moves by category, the focused one explained beside them; with more than one name, left and right page through them. */
export function Controls({names, onBack}: {names: string[]; onBack(): void}) {
  const root = useRef<HTMLDivElement>(null)
  const [shown, setShown] = useState(0)
  const [picked, setPicked] = useState(0)
  useEffect(() => root.current?.querySelector('button')?.focus(), [])

  const groups = [...Object.entries(MOVES[names[shown]] ?? {}), ['universal', UNIVERSAL] as const]
  const moves = groups.flatMap(([, m]) => m)
  const [name, input, text] = moves[Math.min(picked, moves.length - 1)]
  let row = names.length > 1 ? 1 : 0
  return (
    <div className="pane" ref={root} onKeyDown={(e) => gridNav(e, onBack)}>
      <h1 className="heading">{names.length > 1 ? 'controls' : names[0].toLowerCase()}</h1>
      {names.length > 1 && (
        <div className="champs">
          {names.map((n, i) => (
            <button key={n} type="button" data-r={0} data-c={i} onFocus={() => (setShown(i), setPicked(0))}>
              {n.toLowerCase()}
            </button>
          ))}
        </div>
      )}
      <div className="movelist">
        <div className="moves">
          {groups.map(([group, list]) => (
            <Fragment key={group}>
              <p className="group">{group}</p>
              {list.map(([n, , , depth = 0]) => {
                const r = row++
                const i = r - (names.length > 1 ? 1 : 0)
                return (
                  <button
                    key={n}
                    type="button"
                    data-r={r}
                    className={depth ? 'sub' : undefined}
                    style={{marginLeft: depth * 8}}
                    onFocus={() => setPicked(i)}
                  >
                    {n}
                  </button>
                )
              })}
            </Fragment>
          ))}
        </div>
        <div className="about">
          <p className="name">{name}</p>
          <p className="input">{motion(input)}</p>
          <p>{text}</p>
        </div>
      </div>
      <button type="button" data-r={row} onClick={onBack}>
        back
      </button>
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

  /** An input log is a whole run: its header carries the mode and the fighters. */
  function playLog(log: ArrayBuffer) {
    const {setup, inputs} = decodeLog(log)
    const mode: Mode = setup.training ? 'training' : setup.ai ? 'ai' : 'local'
    onStart({mode, chars: setup.chars, replay: inputs})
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
        {page === 'controls' && <Controls names={roster.map((r) => r.name)} onBack={toTitle} />}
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
      {label: 'controls', hint: 'the move list', go: open(() => setPage('controls'))},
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
          // Up and down walk the list and wrap, like a cabinet's stick.
          <div className="modes" ref={list} onKeyDown={(e) => gridNav(e)}>
            {items.map((item, i) => (
              <button
                key={item.label}
                type="button"
                data-r={i}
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
