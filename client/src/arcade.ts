import {useEffect, useState} from 'react'
import {play} from './audio'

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

/** Hides the mouse pointer while it is idle, and gives the menu back its focus at the first key. */
export function watchPointer() {
  const root = document.documentElement
  const hide = () => root.classList.add('idle')
  let timer = setTimeout(hide, 2000)
  addEventListener('mousemove', () => {
    root.classList.remove('idle')
    clearTimeout(timer)
    timer = setTimeout(hide, 2000)
  })

  // The cursor stays drawn on the last focused cell when the window or a backdrop click takes focus away.
  addEventListener('focusin', (e) => {
    if (!(e.target instanceof HTMLElement)) return
    document.querySelector<HTMLElement>('[data-sel]')?.removeAttribute('data-sel')
    e.target.dataset.sel = ''
  })
  addEventListener('keydown', (e) => {
    hide()
    // Focus falls to <body> when the window loses it or the backdrop is clicked, and gridNav sits on the menu.
    if (document.activeElement !== document.body || !(e.key in DIRS || e.key === 'Enter')) return
    const last = document.querySelector<HTMLElement>('[data-sel]')
    const cell = last?.checkVisibility()
      ? last
      : [...document.querySelectorAll<HTMLElement>('[data-r]')].find((x) => x.checkVisibility())
    if (!cell) return
    e.preventDefault()
    cell.focus()
  })
}
