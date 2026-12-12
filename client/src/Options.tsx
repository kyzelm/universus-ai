import {useEffect, useRef, useState} from 'react'
import {play, refreshVolume} from './audio'
import {gridNav} from './arcade'
import Legend from './Legend'
import {ACTIONS, DEFAULTS, SCANLINES, keyName, options, rebind, setOptions, type Action} from './options'

const LABELS: Record<Action, string> = {
  up: 'up', down: 'down', left: 'left', right: 'right',
  lp: 'light punch', mp: 'medium punch', hp: 'heavy punch',
  lk: 'light kick', mk: 'medium kick', hk: 'heavy kick', throw: 'throw',
}

/** Volume and both seats' keys, as a page of the arcade screen. */
export default function Options({onBack}: {onBack?: () => void}) {
  const [o, setO] = useState(options)
  // The binding waiting for a key press.
  const [waiting, setWaiting] = useState<[number, Action] | null>(null)
  const root = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (onBack) root.current?.querySelector('button')?.focus()
  }, [onBack])

  const save = (next: typeof o) => {
    setOptions(next)
    refreshVolume()
    setO(next)
  }

  const listen = (seat: number, action: Action) => {
    play('confirm')
    setWaiting([seat, action])
  }

  // One listener per wait, gone with the page: a second click or leaving mid-wait binds nothing stale.
  useEffect(() => {
    if (!waiting) return
    const [seat, action] = waiting
    // Capture phase, so the key being bound does not also reach the game, the menu or the panel.
    const onKey = (e: KeyboardEvent) => {
      e.preventDefault()
      e.stopImmediatePropagation()
      if (e.code !== 'Escape') save(rebind(options, seat, action, e.code))
      setWaiting(null)
    }
    window.addEventListener('keydown', onKey, {capture: true})
    return () => window.removeEventListener('keydown', onKey, {capture: true})
  }, [waiting])

  const nudge = (el: HTMLElement, d: number) => {
    const k = el.dataset.level as 'volume' | 'music'
    save({...o, [k]: Math.min(1, Math.max(0, Math.round(o[k] * 10 + d) / 10))})
    play('select')
  }

  return (
    <div className="pane options" ref={root} onKeyDown={(e) => gridNav(e, onBack, nudge)}>
      <h1 className="heading">options</h1>

      <div className="table">
        {(['volume', 'music'] as const).map((k, r) => (
          <div key={k} className="tr">
            <span>{k === 'volume' ? 'effects' : 'music'}</span>
            <button
              type="button"
              className="level wide"
              role="slider"
              aria-valuenow={o[k]}
              data-r={r}
              data-level={k}
              onClick={(e) => nudge(e.currentTarget, o[k] >= 1 ? -10 : 1)}
            >
              {Array.from({length: 10}, (_, i) => (
                <i key={i} className={i < Math.round(o[k] * 10) ? 'on' : ''} />
              ))}
            </button>
          </div>
        ))}

        <div className="tr">
          <span>scanlines</span>
          <button
            type="button"
            className="wide"
            data-r={2}
            onClick={() => {
              save({...o, scanlines: SCANLINES[(SCANLINES.indexOf(o.scanlines) + 1) % SCANLINES.length]})
              play('select')
            }}
          >
            {o.scanlines}
          </button>
        </div>

        <div className="tr head">
          <span />
          <span>1P</span>
          <span>2P</span>
        </div>

        {ACTIONS.map((a, i) => (
          <div key={a} className="tr">
            <span>{LABELS[a]}</span>
            {[0, 1].map((seat) => (
              <button key={seat} type="button" data-r={i + 3} data-c={seat} onClick={() => listen(seat, a)}>
                {waiting?.[0] === seat && waiting[1] === a ? 'press' : keyName(o.keys[seat][a])}
              </button>
            ))}
          </div>
        ))}

        <div className="tr">
          <button type="button" className="wide" data-r={ACTIONS.length + 3} onClick={() => save(DEFAULTS)}>
            reset to defaults
          </button>
          {onBack && (
            <button type="button" data-r={ACTIONS.length + 3} data-c={1} onClick={onBack}>
              back
            </button>
          )}
        </div>
      </div>

      {waiting ? (
        <p className="blurb">press a key · esc cancels</p>
      ) : (
        <Legend select="rebind" back="back" />
      )}
    </div>
  )
}
