/**
 * The problem with a new password that can be seen without asking the server, or null. Any password
 * the person chooses is fine (decision D-89): only an empty one, and two that differ, are refused.
 */
export function passwordProblem(password: string, repeat: string): string | null {
  if (password.trim() === '') return 'Choose a password: it must not be empty or only spaces.'
  if (password !== repeat) return 'The two passwords are not the same.'
  return null
}
