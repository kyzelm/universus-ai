import {useEffect, useRef, useState} from 'react'
import {music, play} from './audio'
import {createBot} from './game/bot'
import {DUMMY_MODES} from './game/dummy'
import {loadSim, roster as loadRoster} from './sim/wasm'
import {startGame, type Game, type MatchResult} from './game/game'
import {gridNav, saveFile, useScreenScale} from './arcade'
import Menu, {Controls, Portrait} from './Menu'
import Legend from './Legend'
import {flags} from './flags'
import {setupFromURL, type Mode, type RunSetup} from './setup'
import NetPanel from './net/NetPanel'
import Options from './Options'
import type {Standing} from './net/report'

declare global {
  interface Window {
    /** Installed while a game is running; see Game.measure. */
    universus?: () => Record<string, unknown>
  }
}

/** How long the opponent-found splash stays up; index.css animates inside it. */
const SPLASH_MS = 1800

function resultTitle(r: MatchResult): string {
  if (r.won === undefined) return `PLAYER ${r.winner + 1} WINS`
  return r.won ? 'YOU WIN' : 'YOU LOSE'
}

function standingText(s: Standing): string {
  if (s.status === 'settled') return `${s.lpChange! >= 0 ? '+' : ''}${s.lpChange} LP`
  if (s.status === 'mismatch') return 'the two reports disagreed: match voided'
  if (s.status === 'waiting') return 'waiting for the other player to report'
  return s.status
}

interface Item {
  label: string
  go(): void
  disabled?: boolean
}

/** A column of choices on an arcade screen: arrows walk it, Enter picks. */
function Choices({items, focus}: {items: Item[]; focus: boolean}) {
  const el = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (focus) el.current?.querySelector('button')?.focus()
  }, [focus])

  return (
    <div className="modes" ref={el} onKeyDown={(e) => gridNav(e)}>
      {items.map((it, i) => (
        <button
          key={it.label}
          type="button"
          data-r={i}
          disabled={it.disabled}
          onClick={() => {
            play('select')
            it.go()
          }}
        >
          {it.label}
        </button>
      ))}
    </div>
  )
}

interface PauseProps {
  open: boolean
  lobby: boolean
  scale: number
  info: string
  game: Game | null
  /** Who the people at this keyboard play, for the controls page. */
  names: string[]
  onResume(): void
  onQuit?: () => void
  /** NetPanel: mounted for the whole run whether this is open or not. */
  children?: React.ReactNode
}

/** The Esc menu, and the online lobby before a match. The match keeps running underneath. */
function Pause({open, lobby, scale, info, game, names, onResume, onQuit, children}: PauseProps) {
  const [page, setPage] = useState<'controls' | 'options' | null>(null)
  useEffect(() => {
    if (!open) setPage(null)
  }, [open])
  const back = () => {
    play('back')
    setPage(null)
  }

  const items: Item[] = [
    ...(lobby ? [] : [{label: 'resume', go: onResume}]),
    {label: 'controls', go: () => setPage('controls')},
    {label: 'options', go: () => setPage('options')},
    {label: 'save input log', go: () => game && saveFile(game.inputLog(), 'playtest.inputs'), disabled: !game},
    ...(onQuit ? [{label: 'quit to title', go: onQuit}] : []),
  ]

  return (
    <div className="overlay" hidden={!open}>
      <div className="arcade page modal" style={{zoom: scale}}>
        <div className="pane" hidden={page !== null}>
          <h1 className="heading">{lobby ? 'online' : 'menu'}</h1>
          {children}
          <Choices items={items} focus={open && page === null} />
          {info && <p className="blurb">{info}</p>}
          <Legend back={lobby ? undefined : 'close'} />
        </div>
        {page === 'controls' && <Controls names={names} onBack={back} />}
        {page === 'options' && <Options onBack={back} />}
      </div>
    </div>
  )
}

interface ResultProps {
  result: MatchResult
  chars: [number, number]
  roster: {index: number; name: string}[]
  scale: number
  items: Item[]
}

/** After the fight: the winner standing, the loser greyed out, and where to go next. */
function Result({result, chars, roster, scale, items}: ResultProps) {
  const lost = result.won === false
  return (
    <div className="overlay">
      <div className={`arcade page modal result ${lost ? 'lost' : ''}`} style={{zoom: scale}}>
        <h1 className="banner">{resultTitle(result)}</h1>
        {[0, 1].map((seat) => {
          const name = roster[chars[seat]]?.name ?? '?'
          const won = seat === result.winner
          return (
            <div key={seat} className={`seat seat${seat} ${won ? 'winner' : 'loser'}`}>
              <Portrait name={name.toLowerCase()} flip={seat === 1} />
              <b>{name}</b>
              <span>{won ? 'winner' : `${seat + 1}P`}</span>
            </div>
          )
        })}
        {result.standing && <p className="lp">{standingText(result.standing)}</p>}
        <Choices items={items} focus />
        <Legend />
      </div>
    </div>
  )
}

export default function App() {
  const host = useRef<HTMLDivElement>(null)
  const [game, setGame] = useState<Game | null>(null)

  // The run being played, or null for the menu.
  const [setup, setSetup] = useState<RunSetup | null>(setupFromURL)

  // The roster for the character select, loaded once.
  const [roster, setRoster] = useState<{index: number; name: string}[]>([])
  useEffect(() => {
    let cancelled = false
    void loadSim().then(() => {
      if (!cancelled) setRoster(loadRoster())
    })
    return () => {
      cancelled = true
    }
  }, [])

  const ai = setup?.mode === 'ai'

  // How the match ended, or null while it is being played.
  const [result, setResult] = useState<MatchResult | null>(null)

  // The pair an online match was made with, while its splash is on screen.
  const [found, setFound] = useState<[number, number] | null>(null)
  // The pair the room decided, which is who fought online; offline it is the setup's.
  const [pair, setPair] = useState<[number, number] | null>(null)
  // The mode whose character select the menu reopens on, after "character select" on the result screen.
  const [reselect, setReselect] = useState<Mode | null>(null)
  const scale = useScreenScale()
  // An online run shows the lobby until it has an opponent.
  const [connected, setConnected] = useState(false)
  const lobby = setup?.mode === 'online' && !connected
  const onFound = (chars: [number, number]) => {
    // The lobby closes for everyone; a measured run skips the animation it is not measuring.
    setConnected(true)
    setPanel(false)
    setPair(chars)
    if (flags.bot) return
    play('found')
    setFound(chars)
    setTimeout(() => setFound(null), SPLASH_MS)
  }

  // One track for the menu and one for a match.
  useEffect(() => music(setup === null ? 'menu' : 'match'), [setup])

  // The jingle belongs to the moment the match ends, not to the LP arriving after it.
  const winner = result?.winner
  const won = result?.won
  useEffect(() => {
    if (winner !== undefined) play(won === false ? 'lose' : 'win')
  }, [winner, won])

  // The panel under the game: Esc shows and hides it over the canvas.
  const [panel, setPanel] = useState(false)
  // An offline match stands still under the panel; the game ignores this once netplay is connected.
  useEffect(() => game?.pause(panel), [game, panel])
  // Only in a run: in the menu Esc means back, and a toggle there would open the panel at the next match.
  // Not over the result screen either, whose menu has the focus.
  useEffect(() => {
    if (setup === null || result) return
    const onKey = (e: KeyboardEvent) => {
      if (e.code === 'Escape') setPanel((p) => !p)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [setup, result])

  useEffect(() => {
    if (setup === null) return

    // ?bench leaves the sim untouched so a measurement harness can drive it without the render loop
    // advancing frames underneath it.
    if (flags.bench) return

    // ?bot hands the local player to a seeded input device, which is what a measurement run needs.
    const bot = flags.bot ? createBot() : undefined
    // Training is the lab (03 Game Design/Game Modes.md).
    const training = setup.mode === 'training'
    // The box overlay is the lab's whole job (03 Game Design/Game Modes.md), so training gets it
    // without asking.
    const showBoxes = training || flags.boxes
    const {chars} = setup
    const ai = setup.mode === 'ai'

    // StrictMode mounts twice in dev, and startGame is async.
    let started: Game | undefined
    let cancelled = false

    const onKey = (e: KeyboardEvent) => {
      if (!training) return
      if (e.code === 'KeyR') started?.restart()
      // Number row picks what the dummy does; 0 hands seat 2 back to its keyboard.
      const n = /^Digit([0-5])$/.exec(e.code)
      if (n) started?.setDummy(DUMMY_MODES[Number(n[1])])
    }
    window.addEventListener('keydown', onKey)

    void startGame(host.current!, {
      bot, training, ai, chars, showBoxes, stage: setup.stage,
      // The lab reads its numbers off the HUD; a match shows it only when asked.
      debug: training || flags.debug,
      hold: setup.mode === 'online',
      replay: setup.replay,
      onResult: setResult,
    }).then((g) => {
      if (cancelled) return g.dispose()
      started = g
      // The measurement harness reads this.
      window.universus = g.measure
      setGame(g)
    })

    return () => {
      cancelled = true
      window.removeEventListener('keydown', onKey)
      started?.dispose()
      delete window.universus
      setGame(null)
      setResult(null)
      setConnected(false)
      setPair(null)
    }
  }, [setup])

  if (setup === null) {
    return roster.length > 0 ? (
      <Menu roster={roster} onStart={setSetup} initial={reselect ?? undefined} />
    ) : (
      <main>
        <p className="keys">loading the sim…</p>
      </main>
    )
  }

  return (
    <>
      {/* The game owns the window; everything else is one key away. */}
      <div className="stage" ref={host} />

      {/* Hidden, not unmounted: NetPanel holds the live connection, and unmounting it would drop the match. */}
      <Pause
        open={panel || lobby}
        lobby={lobby}
        scale={scale}
        game={game}
        names={[...new Set(setup.chars.slice(0, setup.mode === 'local' ? 2 : 1).map((c) => roster[c]?.name ?? '?'))]}
        info={[
          ai && 'P2 is the AI',
          setup.replay && 'replay of a saved input log',
          game?.training && 'R resets · 0-5 dummy',
        ]
          .filter(Boolean)
          .join(' · ')}
        onResume={() => setPanel(false)}
        // A run named by the URL has no menu behind it.
        onQuit={
          flags.run
            ? undefined
            : () => {
                setPanel(false)
                setReselect(null)
                setSetup(null)
              }
        }
      >
        {setup.mode === 'online' && <NetPanel game={game} onFound={onFound} />}
      </Pause>
      {found && (
        <div className="splash">
          <div className="arcade bare" style={{zoom: scale}}>
            <i className="band" />
            <b>opponent found</b>
            <span>
              {roster[found[0]]?.name} <i>vs</i> {roster[found[1]]?.name}
            </span>
          </div>
        </div>
      )}
      {result && (
        <Result
          result={result}
          chars={pair ?? setup.chars}
          roster={roster}
          scale={scale}
          items={[
            // ponytail: no online rematch, both ends requeue from the menu.
            ...(result.won === undefined
              ? [
                  {
                    label: 'rematch',
                    go: () => {
                      game?.restart()
                      setResult(null)
                    },
                  },
                ]
              : []),
            ...(flags.run
              ? []
              : [
                  {
                    label: 'character select',
                    go: () => {
                      setReselect(setup.mode)
                      setSetup(null)
                    },
                  },
                ]),
            {
              label: 'title',
              // A run named by the URL has no menu behind it, so it goes to the title page.
              go: () => {
                if (flags.run) return location.assign(location.pathname)
                setReselect(null)
                setSetup(null)
              },
            },
          ]}
        />
      )}
      {!(panel || lobby) && (
        <span className="hint">
          <b>Esc</b> menu
        </span>
      )}
    </>
  )
}
