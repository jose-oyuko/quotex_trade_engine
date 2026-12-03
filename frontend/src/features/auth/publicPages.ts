import { useEffect, useState } from 'react'

/** The two pages that open without a login: they are what an invitation or a reset link leads to. */
export type PublicPage = 'invite' | 'reset'

export function publicPageFor(pathname: string): PublicPage | null {
  const clean = pathname.replace(/\/+$/, '')
  if (clean === '/invite') return 'invite'
  if (clean === '/reset') return 'reset'
  return null
}

/**
 * The secret of a link: the part after `#` in its address. A browser never sends that part to the
 * server, so it is in no log and in no `Referer` header (decision D-88); the page reads it once and
 * then takes it out of the address bar, so it is not left in the history either.
 */
export function useLinkSecret(): string {
  const [secret] = useState(() => {
    try {
      return decodeURIComponent(window.location.hash.replace(/^#/, ''))
    } catch {
      return ''
    }
  })
  useEffect(() => {
    if (window.location.hash !== '') {
      window.history.replaceState(null, '', window.location.pathname + window.location.search)
    }
  }, [])
  return secret
}

/** After an invitation or a reset the person is logged in: start the dashboard from the top. */
export function goHome(): void {
  window.location.replace('/')
}
