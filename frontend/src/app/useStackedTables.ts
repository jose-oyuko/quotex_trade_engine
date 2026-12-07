import { useEffect, type RefObject } from 'react'

/** A table with at least this many columns is shown as one card per row on a phone. */
export const CARD_MIN_COLUMNS = 4

/**
 * Prepares the tables under `root` for the phone layout (Phase 38).
 *
 * On a narrow screen the stylesheet shows a wide table as a stack of cards, one per row, each cell
 * with its column's name in front of it. The name comes from the table's own header; this copies it
 * onto every cell as `data-label`, so no table has to be changed one by one and a new table gets the
 * same treatment. Tables with a merged cell (an "empty" or "loading" row) are left as they are.
 */
export function labelTables(root: ParentNode): void {
  for (const table of root.querySelectorAll('table')) {
    // only the table's own header and rows: a table may sit inside a row of another one
    const labels = Array.from(table.querySelectorAll(':scope > thead th'), (th) =>
      th.textContent.trim(),
    )
    if (labels.length < CARD_MIN_COLUMNS) continue
    table.setAttribute('data-cards', '')
    for (const row of table.querySelectorAll(':scope > tbody > tr')) {
      const cells = Array.from(row.children).filter(
        (cell): cell is HTMLTableCellElement => cell instanceof HTMLTableCellElement,
      )
      if (cells.length !== labels.length || cells.some((cell) => cell.colSpan > 1)) continue
      cells.forEach((cell, index) => {
        const label = labels[index]
        if (label && cell.getAttribute('data-label') !== label)
          cell.setAttribute('data-label', label)
      })
    }
  }
}

/** Keeps `labelTables` up to date as pages load and tables change. */
export function useStackedTables(root: RefObject<HTMLElement | null>): void {
  useEffect(() => {
    const element = root.current
    if (!element) return
    let frame = 0
    const schedule = () => {
      if (frame !== 0) return
      frame = requestAnimationFrame(() => {
        frame = 0
        labelTables(element)
      })
    }
    labelTables(element)
    const observer = new MutationObserver(schedule)
    observer.observe(element, { childList: true, subtree: true })
    return () => {
      observer.disconnect()
      if (frame !== 0) cancelAnimationFrame(frame)
    }
  }, [root])
}
