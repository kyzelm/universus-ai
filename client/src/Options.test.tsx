import {fireEvent, render, screen} from '@testing-library/react'
import {beforeEach, expect, test} from 'vitest'
import Options from './Options'
import {DEFAULTS, options, setOptions} from './options'

beforeEach(() => setOptions(DEFAULTS))

// Seat 1's "up" is KeyW by default, drawn as "W".
const up = () => screen.getByRole('button', {name: 'W'})

test('a second click on a binding leaves no stale listener behind', () => {
  render(<Options />)
  const button = up()
  fireEvent.click(button)
  fireEvent.click(button)
  fireEvent.keyDown(window, {code: 'KeyQ'})
  // Before the fix the second listener survived and took the next key too.
  fireEvent.keyDown(window, {code: 'KeyZ'})

  expect(options.keys[0].up).toBe('KeyQ')
  expect(Object.values(options.keys[0])).not.toContain('KeyZ')
})

test('leaving the page mid-wait binds nothing', () => {
  const {unmount} = render(<Options />)
  fireEvent.click(up())
  unmount()
  fireEvent.keyDown(window, {code: 'KeyQ'})

  expect(options.keys[0].up).toBe('KeyW')
})
