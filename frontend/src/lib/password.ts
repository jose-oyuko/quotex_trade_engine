/**
 * The problem with a new password that can be seen without asking the server, or null. Any password
 * the person chooses is fine (decision D-89): only an empty one, and two that differ, are refused.
 */
export function passwordProblem(password: string, repeat: string): string | null {
  if (password.trim() === '') return 'Choose a password: it must not be empty or only spaces.'
  if (password !== repeat) return 'The two passwords are not the same.'
  return null
}

/** The same check, but says which of the two fields the problem belongs to. */
export function passwordErrors(
  password: string,
  repeat: string,
): { password?: string; repeat?: string } {
  if (password.trim() === '')
    return { password: 'Choose a password: it must not be empty or only spaces.' }
  if (password !== repeat) {
    return {
      repeat:
        repeat === ''
          ? 'Type the password again to be sure.'
          : 'The two passwords are not the same.',
    }
  }
  return {}
}
