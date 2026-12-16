import {expect, test, vi} from 'vitest'
import {arcadeKeys} from './arcade'
import {DEFAULTS, options, rebind, setOptions} from './options'

HTMLElement.prototype.checkVisibility ??= () => true // jsdom lacks it
arcadeKeys()

const press = (code: string, key = code) =>
  document.activeElement!.dispatchEvent(new KeyboardEvent('keydown', {code, key, bubbles: true, cancelable: true}))

/** Two cells; what each one hears: the keys that reach it and its clicks. */
function menu() {
  document.body.innerHTML = '<button data-r="0">a</button><button data-r="1">b</button>'
  const heard: string[] = []
  for (const b of document.querySelectorAll('button')) {
    b.addEventListener('keydown', (e) => heard.push(`${b.textContent} ${e.key}`))
    b.addEventListener('click', () => heard.push(`${b.textContent} click`))
  }
  return heard
}

test("a seat's stick moves, a punch picks and a kick backs out; Enter picks, unbound keys do nothing", () => {
  setOptions(DEFAULTS)
  const heard = menu()
  document.querySelector('button')!.focus()
  press('KeyS', 's')
  press('Numpad7', '7')
  press('KeyJ', 'j')
  press('Enter')
  press('Space', ' ')
  expect(heard).toEqual(['a ArrowDown', 'a click', 'a Escape', 'a click'])
})

test('Enter bound to a kick backs out instead of picking', () => {
  setOptions(rebind(DEFAULTS, 1, 'lk', 'Enter'))
  const heard = menu()
  document.querySelector('button')!.focus()
  press('Enter')
  expect(heard).toEqual(['a Escape'])
  setOptions(DEFAULTS)
})

test('a rebound key works and the old one stops', () => {
  setOptions(rebind(DEFAULTS, 0, 'lp', 'KeyZ'))
  const heard = menu()
  document.querySelector('button')!.focus()
  press('KeyU', 'u')
  expect(heard).toEqual(['a u']) // passed by, unread: no menu action
  press('KeyZ', 'z')
  expect(heard).toEqual(['a u', 'a click'])
  expect(options.keys[0].lp).toBe('KeyZ')
  setOptions(DEFAULTS)
})

test('a key puts lost focus back on the last cell', () => {
  menu()
  const b = document.querySelectorAll('button')[1]
  b.focus()
  b.blur()
  expect(b.dataset.sel).toBe('')
  press('KeyW', 'w')
  expect(document.activeElement).toBe(b)
})

test('the pointer shows while it moves and hides after two still seconds', () => {
  vi.useFakeTimers()
  const idle = () => document.documentElement.classList.contains('idle')
  dispatchEvent(new MouseEvent('mousemove'))
  expect(idle()).toBe(false)
  vi.advanceTimersByTime(1999)
  expect(idle()).toBe(false)
  vi.advanceTimersByTime(1)
  expect(idle()).toBe(true)
  dispatchEvent(new MouseEvent('mousemove'))
  expect(idle()).toBe(false)
  vi.useRealTimers()
})
