import {fireEvent, render, screen} from '@testing-library/react'
import {expect, test} from 'vitest'
import {Controls} from './Menu'

test('one fighter: their moves by category, the first one explained, no picker', () => {
  const {container} = render(<Controls names={['Torv']} onBack={() => {}} />)

  expect(screen.getByRole('heading').textContent).toBe('torv')
  expect([...container.querySelectorAll('.group')].map((g) => g.textContent)).toEqual(['special', 'super', 'target combo', 'universal'])
  expect(screen.queryByRole('button', {name: 'activation'})).toBeNull()
  expect(document.activeElement?.textContent).toBe('grab')
  expect(container.querySelector('.about')?.textContent).toContain('Command throw')
  expect(container.textContent).not.toContain('2P')
})

test('two fighters: one at a time, picked by name; focus explains a move', () => {
  const {container} = render(<Controls names={['Relu', 'Torv']} onBack={() => {}} />)

  screen.getByRole('button', {name: 'activation'})
  fireEvent.focus(screen.getByRole('button', {name: 'epoch'}))
  expect(container.querySelector('.about')?.textContent).toContain('Three punches')
  fireEvent.focus(screen.getByRole('button', {name: 'torv'}))
  expect(screen.queryByRole('button', {name: 'activation'})).toBeNull()
  expect(container.querySelector('.about')?.textContent).toContain('Command throw')
})
