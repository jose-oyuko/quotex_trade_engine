// Every form says what is missing and puts the cursor there (Phase 39): none of them just
// refuses to submit. The auth and settings forms have their own checks in their own test files.
import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { mockApi, testClient } from '../test/utils'
import { GroupForm } from './groups/GroupForm'
import { EMPTY_GROUP } from './groups/groupSchema'
import { ScanForm } from './market/ScanForm'
import { emptyScan } from './market/marketSchema'
import { SessionForm } from './sessions/SessionForm'
import { EMPTY_SESSION } from './sessions/sessionSchema'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('the group form', () => {
  it('says what is missing under each field and focuses the first one', async () => {
    const onSubmit = vi.fn()
    const user = userEvent.setup()
    render(<GroupForm initial={EMPTY_GROUP} mode="create" onSubmit={onSubmit} onCancel={vi.fn()} />)
    await user.click(screen.getByRole('button', { name: 'Create group' }))
    const name = screen.getByLabelText('Name')
    expect(name).toHaveAttribute('aria-invalid', 'true')
    expect(name).toHaveAccessibleDescription('Give the group a name')
    expect(name).toHaveFocus()
    expect(screen.getByLabelText('Telegram chat id')).toHaveAttribute('aria-invalid', 'true')
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('goes to the next problem when the first is fixed', async () => {
    const onSubmit = vi.fn()
    const user = userEvent.setup()
    render(
      <GroupForm
        initial={{ ...EMPTY_GROUP, title: 'Alpha' }}
        mode="create"
        onSubmit={onSubmit}
        onCancel={vi.fn()}
      />,
    )
    await user.click(screen.getByRole('button', { name: 'Create group' }))
    expect(screen.getByLabelText('Telegram chat id')).toHaveFocus() // the name was fine
    expect(onSubmit).not.toHaveBeenCalled()
  })
})

describe('the session form', () => {
  it('says what is missing and focuses it', async () => {
    mockApi([]) // the form asks for Deriv's asset list; nothing answers, which it copes with
    const onSubmit = vi.fn()
    const user = userEvent.setup()
    render(
      <QueryClientProvider client={testClient()}>
        <SessionForm initial={EMPTY_SESSION} mode="create" onSubmit={onSubmit} onCancel={vi.fn()} />
      </QueryClientProvider>,
    )
    await user.click(screen.getByRole('button', { name: 'Create session' }))
    const name = screen.getByLabelText('Name')
    expect(name).toHaveAccessibleDescription('Give the session a name')
    expect(name).toHaveFocus()
    expect(onSubmit).not.toHaveBeenCalled()
  })
})

describe('the market scan form', () => {
  it('names the problem, marks the field and focuses it', async () => {
    const onScan = vi.fn()
    const user = userEvent.setup()
    render(
      <ScanForm
        values={{ ...emptyScan(null), start: '', end: '' }}
        onChange={vi.fn()}
        defaults={[]}
        busy={false}
        onScan={onScan}
      />,
    )
    await user.click(screen.getByRole('button', { name: 'Scan' }))
    const start = screen.getByLabelText('From (UTC)')
    expect(start).toHaveAttribute('aria-invalid', 'true')
    expect(start).toHaveFocus()
    expect(within(start.closest('.field') as HTMLElement).getByRole('alert')).toHaveTextContent(
      'Choose when the period starts',
    )
    expect(screen.getByLabelText('To (UTC)')).toHaveAttribute('aria-invalid', 'true')
    expect(onScan).not.toHaveBeenCalled()
  })
})
