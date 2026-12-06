import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { labelTables } from './useStackedTables'

function table(html: string): HTMLElement {
  const { container } = render(<div dangerouslySetInnerHTML={{ __html: html }} />)
  return container
}

describe('labelTables (the phone layout of wide tables)', () => {
  it('copies each column name onto its cells and marks the table for cards', () => {
    const root = table(`<table>
      <thead><tr><th>Pair</th><th>Result</th><th>Amount</th><th></th></tr></thead>
      <tbody><tr><td>EURUSD</td><td>win</td><td>10</td><td><button>Open</button></td></tr></tbody>
    </table>`)
    labelTables(root)
    expect(root.querySelector('table')).toHaveAttribute('data-cards')
    const cells = root.querySelectorAll('td')
    expect(cells[0]).toHaveAttribute('data-label', 'Pair')
    expect(cells[1]).toHaveAttribute('data-label', 'Result')
    expect(cells[2]).toHaveAttribute('data-label', 'Amount')
    expect(cells[3]).not.toHaveAttribute('data-label') // a column with no name (buttons) gets none
  })

  it('leaves narrow tables as tables', () => {
    const root = table(`<table>
      <thead><tr><th>Day</th><th>Profit</th><th>Trades</th></tr></thead>
      <tbody><tr><td>Mon</td><td>5</td><td>3</td></tr></tbody>
    </table>`)
    labelTables(root)
    expect(root.querySelector('table')).not.toHaveAttribute('data-cards')
    expect(root.querySelector('td')).not.toHaveAttribute('data-label')
  })

  it('leaves a merged row (the "nothing here" row) without labels', () => {
    const root = table(`<table>
      <thead><tr><th>A</th><th>B</th><th>C</th><th>D</th></tr></thead>
      <tbody><tr><td colspan="4">Nothing yet</td></tr></tbody>
    </table>`)
    labelTables(root)
    expect(root.querySelector('td')).not.toHaveAttribute('data-label')
  })

  it('does not label a row whose cells do not match the header', () => {
    const root = table(`<table>
      <thead><tr><th>A</th><th>B</th><th>C</th><th>D</th></tr></thead>
      <tbody><tr><td>1</td><td>2</td></tr></tbody>
    </table>`)
    labelTables(root)
    expect(root.querySelector('td')).not.toHaveAttribute('data-label')
  })
})
