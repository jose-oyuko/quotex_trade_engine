import { formatDateTime } from '../../lib/format'

/** The words to paste next to an invitation link (there is no e-mail: the admin sends it by hand). */
export function invitationMessage(
  url: string,
  expiresAt: string,
  telegramUrl: string | null = null,
): string {
  return [
    'You are invited to Quotex Trade Engine.',
    'Open this link to choose your username and password:',
    url,
    ...(telegramUrl === null
      ? []
      : [
          'On Telegram? Open the bot instead and press Start: it sends you the same link, and can',
          `send you a new password link later if you forget yours: ${telegramUrl}`,
        ]),
    `The link works once and expires on ${formatDateTime(expiresAt)}.`,
  ].join('\n')
}

export function resetMessage(url: string, expiresAt: string): string {
  return [
    'Here is your link to choose a new password for Quotex Trade Engine:',
    url,
    `The link works once and expires on ${formatDateTime(expiresAt)}.`,
  ].join('\n')
}
