import { useQuery } from '@tanstack/react-query'
import { api } from '../../api/client'
import { keys } from '../../api/queries'
import type { AuthUser } from '../../api/types'

/**
 * Who is logged in, from the login state the gate already keeps current: it is loaded before any
 * page shows, so this only reads it (it never asks the server itself).
 */
export function useAuthUser(): AuthUser | null {
  const state = useQuery({
    queryKey: keys.auth,
    queryFn: ({ signal }) => api.auth.state(signal),
    staleTime: Infinity,
    enabled: false,
  })
  return state.data?.user ?? null
}

/** What belongs to the whole installation (its settings, the people) is the admin's. */
export function useIsAdmin(): boolean {
  return useAuthUser()?.role === 'admin'
}
