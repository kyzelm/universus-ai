import {expect, test} from 'vitest'
import {watchPointer} from './arcade'

test('a key puts lost focus back on the menu and hides the pointer', () => {
  HTMLElement.prototype.checkVisibility ??= () => true // jsdom lacks it
  watchPointer()
  document.body.innerHTML = '<button data-r="0">a</button><button data-r="1">b</button>'
  const b = document.querySelectorAll('button')[1]
  b.focus()
  b.blur()
  expect(document.activeElement).toBe(document.body)
  expect(b.dataset.sel).toBe('') // still drawn as selected

  window.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowDown'}))
  expect(document.activeElement).toBe(b) // the last cell, not the first
  expect(document.querySelectorAll('[data-sel]').length).toBe(1)
  expect(document.documentElement.classList.contains('idle')).toBe(true)

  window.dispatchEvent(new MouseEvent('mousemove'))
  expect(document.documentElement.classList.contains('idle')).toBe(false)
})
