import {fireEvent, render, screen} from '@testing-library/react'
import {expect, test} from 'vitest'
import {Controls} from './Menu'

test('one fighter: their moves, no picker and no key bindings', () => {
  const {container} = render(<Controls names={['Torv']} onBack={() => {}} />)

  expect(screen.getByRole('heading').textContent).toBe('torv')
  screen.getByText('grab')
  expect(screen.queryByText('flicker')).toBeNull()
  expect(screen.getAllByRole('button')).toHaveLength(1)
  expect(document.activeElement?.textContent).toBe('back')
  expect(container.textContent).not.toContain('2P')
})

test('two fighters: one at a time, picked by name', () => {
  render(<Controls names={['Kai', 'Torv']} onBack={() => {}} />)

  screen.getByText('flicker')
  fireEvent.focus(screen.getByRole('button', {name: 'torv'}))
  expect(screen.queryByText('flicker')).toBeNull()
  screen.getByText('grab')
})
