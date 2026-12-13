import {useEffect, useState} from 'react'
import {play} from './audio'
import {options} from './options'

/** The menu's resolution, the match canvas's too: 398x224, as near 16:9 as whole pixels get at the CPS3 board's height (D138, D142). */
const SCREEN_W = 398
const SCREEN_H = 224

/** As large as fits the window, aspect kept; the match renders at the next whole scale and is shrunk to this. */
export function fitScale(w = SCREEN_W, h = SCREEN_H) {
  return Math.min(innerWidth / w, innerHeight / h)
}

export function useScreenScale() {
  const [scale, setScale] = useState(() => fitScale())
  useEffect(() => {
    const onResize = () => setScale(fitScale())
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])
  return scale
}

/** Hands the viewer a file to save. */
export function saveFile(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  URL.revokeObjectURL(url)
}

const DIRS: Record<string, [number, number]> = {
  ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1],
}

/** Arrows walk a grid of [data-r][data-c] cells; Esc calls onBack. */
export function gridNav(e: React.KeyboardEvent<HTMLElement>, onBack?: () => void, nudge?: (el: HTMLElement, d: number) => void) {
  if (e.key === 'Escape' && onBack) {
    // Esc backs out of a page and stops here, so it does not also close the pause menu around it.
    e.preventDefault()
    e.stopPropagation()
    return onBack()
  }
  const dir = DIRS[e.key]
  const at = document.activeElement as HTMLElement | null
  if (!dir || !at?.dataset.r) return
  e.preventDefault()
  if (dir[1] && at.dataset.level) return nudge?.(at, dir[1])
  const cells = [...e.currentTarget.querySelectorAll<HTMLElement>('[data-r]')]
  const r = Number(at.dataset.r)
  const c = Number(at.dataset.c ?? 0)
  const rows = Math.max(...cells.map((x) => Number(x.dataset.r))) + 1
  let target: HTMLElement | undefined
  if (dir[0]) {
    const row = cells.filter((x) => Number(x.dataset.r) === (r + dir[0] + rows) % rows)
    target = row.find((x) => Number(x.dataset.c ?? 0) === c) ?? row[0]
  } else {
    target = cells.find((x) => Number(x.dataset.r) === r && Number(x.dataset.c ?? 0) === c + dir[1])
  }
  if (target) {
    target.focus()
    play('select')
  }
}

/** A key in a menu, from either seat's bindings (D127): its stick moves, a punch picks, a kick backs out. */
export function menuKey(code: string): string | null {
  for (const b of options.keys) {
    if (code === b.up) return 'ArrowUp'
    if (code === b.down) return 'ArrowDown'
    if (code === b.left) return 'ArrowLeft'
    if (code === b.right) return 'ArrowRight'
    if ([b.lp, b.mp, b.hp].includes(code)) return 'Enter'
    if ([b.lk, b.mk, b.hk].includes(code)) return 'Escape'
  }
  return null
}

/** Plays every menu from the seats' bindings alone, like a cabinet, and keeps a cell focused for them. */
export function arcadeKeys() {
  // The pointer hides after two still seconds, not the moment it enters, so it can still reach other tabs.
  let still = 0
  addEventListener('mousemove', () => {
    document.documentElement.classList.remove('idle')
    clearTimeout(still)
    still = window.setTimeout(() => document.documentElement.classList.add('idle'), 2000)
  })
  // The cursor stays drawn on the last focused cell when the window takes focus away.
  addEventListener('focusin', (e) => {
    if (!(e.target instanceof HTMLElement)) return
    document.querySelector<HTMLElement>('[data-sel]')?.removeAttribute('data-sel')
    e.target.dataset.sel = ''
  })
  // On the document, so a rebind in Options, listening on the window, takes its key first. Esc stays the
  // start button that opens the match's menu; character select reads the bindings itself; text fields type.
  document.addEventListener(
    'keydown',
    (e) => {
      // The keys this sends on carry no code but Esc's, which it never handles, so they pass through to the menu.
      if (!e.code || e.code === 'Escape' || e.target instanceof HTMLInputElement) return
      if (document.querySelector('.arcade.select')) return
      const cells = [...document.querySelectorAll<HTMLElement>('[data-r]')].filter((x) => x.checkVisibility())
      if (!cells.length) return // a match without its menu: the keys are the fighters'
      const key = menuKey(e.code)
      if (!key && !(e.key in DIRS || e.key === 'Enter' || e.key === ' ')) return
      e.preventDefault()
      e.stopPropagation()
      if (!key) return
      const at = document.activeElement as HTMLElement
      if (!cells.includes(at)) {
        const last = document.querySelector<HTMLElement>('[data-sel]')
        return (last && cells.includes(last) ? last : cells[0]).focus()
      }
      if (key === 'Enter') {
        if (!e.repeat) at.click()
      } else if (key !== 'Escape' || !e.repeat) {
        at.dispatchEvent(new KeyboardEvent('keydown', {key, code: key === 'Escape' ? key : '', bubbles: true}))
      }
    },
    {capture: true},
  )
}
