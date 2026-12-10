// The typed client for the REST API. One small `request` function does the HTTP, JSON and error
// handling; the `api` object below names every endpoint with its input and output types.
import type {
  AccountLink,
  AccountLinks,
  ForgotAnswer,
  LinkCreated,
  LinkKind,
  LinkPreview,
  People,
  Person,
  Bot,
  SendResetAnswer,
  TelegramConnect,
  TelegramConnection,
  Account,
  AssetNames,
  Backtest,
  BacktestChains,
  BacktestInput,
  BacktestPairs,
  BacktestReplay,
  BacktestsOut,
  Candles,
  Download,
  DownloadInput,
  DownloadsOut,
  Patterns,
  PricesOut,
  Scan,
  ScanInput,
  AuthState,
  AuthUser,
  AccountType,
  Broker,
  Chain,
  ChainControl,
  ChainDetail,
  ChainStatus,
  Controls,
  BrokersOut,
  DerivAccount,
  DerivAssets,
  EngineInfo,
  EnvImport,
  EnvLogins,
  Group,
  HistoryEntry,
  HistoryOutcome,
  GroupCreate,
  GroupRiskLimits,
  GroupRiskLimitsInput,
  GroupUpdate,
  Health,
  Page,
  Session,
  SessionInput,
  SessionRun,
  SimulationEntry,
  ReportBreakdown,
  ReportDepth,
  ReportEquity,
  ReportSummary,
  BreakdownKind,
  Risk,
  RiskEvent,
  SecretItem,
  QuotexLoginStatus,
  SecretsOut,
  TelegramLoginStatus,
  SettingsOut,
  RiskLimits,
  RiskLimitsInput,
  Signal,
  SignalStatus,
  TelegramChat,
  Strategy,
  SavedPattern,
  SavedPatternInput,
  Snapshot,
  Trade,
  TradeStatus,
} from './types'

const BASE = '/api/v1'

/** The server answered with an error (`{"error": {"code", "message", "details"}}`). */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown

  constructor(status: number, code: string, message: string, details: unknown = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

let unauthorizedHandler: (() => void) | null = null

/**
 * Called when the server says the session is gone (it expired, or the password was changed
 * elsewhere): the app then asks who is logged in and shows the login page. Returns a function that
 * removes the handler.
 */
export function onUnauthorized(handler: () => void): () => void {
  unauthorizedHandler = handler
  return () => {
    if (unauthorizedHandler === handler) unauthorizedHandler = null
  }
}

/** Query parameters: an object whose values are text, numbers or booleans (null/undefined: left out). */
type Query = object

interface Options {
  query?: Query
  body?: unknown
  signal?: AbortSignal
}

function url(path: string, query?: Query): string {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query ?? {}) as [string, unknown][]) {
    if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
      params.set(key, String(value))
    }
  }
  const text = params.toString()
  return `${BASE}${path}${text ? `?${text}` : ''}`
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

async function errorFrom(response: Response): Promise<ApiError> {
  let body: unknown = null
  try {
    body = await response.json()
  } catch {
    // not JSON (a proxy's error page, for instance): fall through to the generic message
  }
  const error = isRecord(body) ? body.error : undefined
  if (isRecord(error) && typeof error.code === 'string' && typeof error.message === 'string') {
    return new ApiError(response.status, error.code, error.message, error.details)
  }
  return new ApiError(
    response.status,
    'http_error',
    `The server answered HTTP ${String(response.status)}`,
  )
}

/** Throws `ApiError` for an error answer, and a plain `Error` if the server cannot be reached. */
export async function request<T>(method: string, path: string, options: Options = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  let body: string | undefined
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }
  let response: Response
  try {
    response = await fetch(url(path, options.query), {
      method,
      headers,
      body,
      signal: options.signal,
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new Error('Cannot reach the backend. Is it running?', { cause: error })
  }
  if (!response.ok) {
    const error = await errorFrom(response)
    // A wrong password is also a 401, but with another code: only a lost session ends the visit.
    if (error.status === 401 && error.code === 'not_authenticated') unauthorizedHandler?.()
    throw error
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export interface BacktestChainFilters {
  strategy?: number
  status?: 'completed' | 'exhausted' | 'failed'
  limit?: number
  offset?: number
}

interface ListFilters {
  limit?: number
  offset?: number
}

export const api = {
  health: (signal?: AbortSignal) => request<Health>('GET', '/health', { signal }),
  status: (signal?: AbortSignal) => request<Snapshot>('GET', '/status', { signal }),

  groups: {
    list: (filters: ListFilters = {}, signal?: AbortSignal) =>
      request<Page<Group>>('GET', '/groups', { query: filters, signal }),
    get: (id: number, signal?: AbortSignal) =>
      request<Group>('GET', `/groups/${String(id)}`, { signal }),
    create: (body: GroupCreate) => request<Group>('POST', '/groups', { body }),
    update: (id: number, body: GroupUpdate) =>
      request<Group>('PUT', `/groups/${String(id)}`, { body }),
    remove: (id: number) => request<undefined>('DELETE', `/groups/${String(id)}`),
    pause: (id: number) => request<Group>('POST', `/groups/${String(id)}/pause`),
    resume: (id: number) => request<Group>('POST', `/groups/${String(id)}/resume`),
    risk: (id: number, signal?: AbortSignal) =>
      request<GroupRiskLimits>('GET', `/groups/${String(id)}/risk`, { signal }),
    setRisk: (id: number, body: GroupRiskLimitsInput) =>
      request<GroupRiskLimits>('PUT', `/groups/${String(id)}/risk`, { body }),
  },

  sessions: {
    list: (filters: ListFilters = {}, signal?: AbortSignal) =>
      request<Page<Session>>('GET', '/sessions', { query: filters, signal }),
    get: (id: number, signal?: AbortSignal) =>
      request<Session>('GET', `/sessions/${String(id)}`, { signal }),
    create: (body: SessionInput) => request<Session>('POST', '/sessions', { body }),
    update: (id: number, body: SessionInput) =>
      request<Session>('PUT', `/sessions/${String(id)}`, { body }),
    remove: (id: number) => request<undefined>('DELETE', `/sessions/${String(id)}`),
    start: (id: number) => request<SessionRun>('POST', `/sessions/${String(id)}/start`),
    stop: (id: number) => request<SessionRun>('POST', `/sessions/${String(id)}/stop`),
    runs: (filters: ListFilters & { session_id?: number } = {}, signal?: AbortSignal) =>
      request<Page<SessionRun>>('GET', '/sessions/runs', { query: filters, signal }),
    simulationHistory: (id: string, filters: ListFilters = {}, signal?: AbortSignal) =>
      request<Page<SimulationEntry>>('GET', `/sessions/simulations/${id}/history`, {
        query: filters,
        signal,
      }),
  },

  patterns: {
    list: (signal?: AbortSignal) => request<SavedPattern[]>('GET', '/patterns', { signal }),
    create: (body: SavedPatternInput) => request<SavedPattern>('POST', '/patterns', { body }),
    remove: (id: number) => request<undefined>('DELETE', `/patterns/${String(id)}`),
  },

  auth: {
    state: (signal?: AbortSignal) => request<AuthState>('GET', '/auth/state', { signal }),
    setup: (body: { setup_code: string; username: string; password: string }) =>
      request<AuthUser>('POST', '/auth/setup', { body }),
    login: (body: { username: string; password: string }) =>
      request<AuthUser>('POST', '/auth/login', { body }),
    logout: () => request<undefined>('POST', '/auth/logout'),
    changePassword: (body: { current_password: string; new_password: string }) =>
      request<undefined>('POST', '/auth/password', { body }),
    /** "Forgot password?": the admin is told. The answer is the same for every username. */
    forgot: (username: string) =>
      request<ForgotAnswer>('POST', '/auth/forgot', { body: { username } }),
    /** The person's own Telegram @name (empty clears it). */
    profile: (telegram_username: string | null) =>
      request<AuthUser>('PUT', '/auth/profile', { body: { telegram_username } }),
    /** The secret travels in the body, never in the address (decision D-88). */
    checkInvitation: (secret: string) =>
      request<LinkPreview>('POST', '/auth/invitation/check', { body: { secret } }),
    acceptInvitation: (body: { secret: string; username: string; password: string }) =>
      request<AuthUser>('POST', '/auth/invitation/accept', { body }),
    checkReset: (secret: string) =>
      request<LinkPreview>('POST', '/auth/reset/check', { body: { secret } }),
    useReset: (body: { secret: string; password: string }) =>
      request<AuthUser>('POST', '/auth/reset/use', { body }),
  },

  /** The admin's page: people, invitations and reset links (Phase 36). */
  people: {
    list: (signal?: AbortSignal) => request<People>('GET', '/users', { signal }),
    deactivate: (id: number) => request<Person>('POST', `/users/${String(id)}/deactivate`),
    reactivate: (id: number) => request<Person>('POST', `/users/${String(id)}/reactivate`),
    signOut: (id: number) => request<Person>('POST', `/users/${String(id)}/sign-out`),
    resetLink: (id: number, hours: number) =>
      request<LinkCreated>('POST', `/users/${String(id)}/reset-link`, { body: { hours } }),
    /** "Send by Telegram": the bot sends the reset link; the admin never sees it (Phase 37). */
    sendResetLink: (id: number, hours: number) =>
      request<SendResetAnswer>('POST', `/users/${String(id)}/reset-link/send`, {
        body: { hours },
      }),
    dismissRequest: (id: number) =>
      request<undefined>('POST', `/users/requests/${String(id)}/dismiss`),
    invite: (body: { note: string | null; hours: number }) =>
      request<LinkCreated>('POST', '/invitations', { body }),
    links: (kind: LinkKind, signal?: AbortSignal) =>
      request<AccountLinks>('GET', '/links', { query: { kind }, signal }),
    cancelLink: (id: number) => request<AccountLink>('POST', `/links/${String(id)}/cancel`),
  },

  /** The Telegram bot that sends the links: the installation's, so the admin's (Phase 37). */
  bot: {
    get: (signal?: AbortSignal) => request<Bot>('GET', '/bot', { signal }),
    setToken: (token: string) => request<Bot>('PUT', '/bot/token', { body: { token } }),
    removeToken: () => request<Bot>('DELETE', '/bot/token'),
  },

  /** A person's own connection to the Telegram bot (Phase 37). */
  botConnection: {
    get: (signal?: AbortSignal) =>
      request<TelegramConnection>('GET', '/account/telegram', { signal }),
    connect: () => request<TelegramConnect>('POST', '/account/telegram/connect'),
    disconnect: () => request<TelegramConnection>('DELETE', '/account/telegram'),
  },

  settings: {
    get: (signal?: AbortSignal) => request<SettingsOut>('GET', '/settings', { signal }),
    save: (values: Record<string, string | null>) =>
      request<SettingsOut>('PUT', '/settings', { body: { values } }),
  },

  envLogins: {
    get: (signal?: AbortSignal) => request<EnvLogins>('GET', '/settings/env-logins', { signal }),
    move: () => request<EnvImport>('POST', '/settings/env-logins/import'),
  },

  secrets: {
    list: (signal?: AbortSignal) => request<SecretsOut>('GET', '/secrets', { signal }),
    set: (name: string, value: string) =>
      request<SecretItem>('PUT', `/secrets/${encodeURIComponent(name)}`, { body: { value } }),
    remove: (name: string) => request<undefined>('DELETE', `/secrets/${encodeURIComponent(name)}`),
  },

  quotex: {
    login: {
      status: (signal?: AbortSignal) =>
        request<QuotexLoginStatus>('GET', '/quotex/login', { signal }),
      start: () => request<QuotexLoginStatus>('POST', '/quotex/login/start'),
      pin: (pin: string) =>
        request<QuotexLoginStatus>('POST', '/quotex/login/pin', { body: { pin } }),
      cancel: () => request<QuotexLoginStatus>('POST', '/quotex/login/cancel'),
    },
    logout: () => request<QuotexLoginStatus>('POST', '/quotex/logout'),
  },

  brokers: {
    list: (signal?: AbortSignal) => request<BrokersOut>('GET', '/brokers', { signal }),
    /** Switch a broker off or on while the engine runs (decision D-81); remembered. */
    set: (broker: Broker, enabled: boolean) =>
      request<BrokersOut>('PUT', `/brokers/${broker}`, { body: { enabled } }),
  },

  prices: {
    /** Past prices stored for backtests (decision D-84), and the download running now. */
    list: (signal?: AbortSignal) => request<PricesOut>('GET', '/prices', { signal }),
    downloads: (signal?: AbortSignal) =>
      request<DownloadsOut>('GET', '/prices/downloads', { signal }),
    /** Deriv's assets with the names people know ("Volatility 75 (1s) Index"). */
    assets: (signal?: AbortSignal) => request<AssetNames>('GET', '/prices/assets', { signal }),
    download: (body: DownloadInput) => request<Download>('POST', '/prices/downloads', { body }),
    cancel: (id: number) => request<Download>('POST', `/prices/downloads/${String(id)}/cancel`),
    forget: (asset: string) => request<undefined>('DELETE', `/prices/${encodeURIComponent(asset)}`),
  },

  backtests: {
    list: (signal?: AbortSignal) => request<BacktestsOut>('GET', '/backtests', { signal }),
    get: (id: number, signal?: AbortSignal) =>
      request<Backtest>('GET', `/backtests/${String(id)}`, { signal }),
    start: (body: BacktestInput) => request<Backtest>('POST', '/backtests', { body }),
    chains: (id: number, filters: BacktestChainFilters, signal?: AbortSignal) =>
      request<BacktestChains>('GET', `/backtests/${String(id)}/chains`, {
        query: filters,
        signal,
      }),
    /** Where a run (an index into `summary.strategies`) opened its pairs, for the chart. */
    pairs: (id: number, run: number, signal?: AbortSignal) =>
      request<BacktestPairs>('GET', `/backtests/${String(id)}/pairs`, {
        query: { run },
        signal,
      }),
    /** A stretch (at most 24 hours) of one run: candles, findings, when trading was on, chains. */
    replay: (
      id: number,
      query: { run: number; start: string; end: string },
      signal?: AbortSignal,
    ) => request<BacktestReplay>('GET', `/backtests/${String(id)}/replay`, { query, signal }),
    cancel: (id: number) => request<Backtest>('POST', `/backtests/${String(id)}/cancel`),
    remove: (id: number) => request<undefined>('DELETE', `/backtests/${String(id)}`),
  },

  market: {
    /** Candles of the stored prices (decision D-85), at most 5,000 per request. */
    candles: (
      query: { asset: string; start: string; end: string; length: number },
      signal?: AbortSignal,
    ) => request<Candles>('GET', '/market/candles', { query, signal }),
    /** The consolidation patterns with their default settings. */
    patterns: (signal?: AbortSignal) => request<Patterns>('GET', '/market/patterns', { signal }),
    /** Every consolidation, breakout and trend in a period, with the statistics. */
    scan: (body: ScanInput) => request<Scan>('POST', '/market/scan', { body }),
  },

  deriv: {
    /** Which account a stored token opens; reads Deriv's account list only, never trades. */
    check: (accountType: AccountType) =>
      request<DerivAccount>('POST', '/deriv/check', { body: { account_type: accountType } }),
    assets: (signal?: AbortSignal) => request<DerivAssets>('GET', '/deriv/assets', { signal }),
  },

  telegram: {
    chats: (signal?: AbortSignal) =>
      request<{ items: TelegramChat[] }>('GET', '/telegram/chats', { signal }),
    login: {
      status: (signal?: AbortSignal) =>
        request<TelegramLoginStatus>('GET', '/telegram/login', { signal }),
      start: (phone: string) =>
        request<TelegramLoginStatus>('POST', '/telegram/login/start', { body: { phone } }),
      resend: () => request<TelegramLoginStatus>('POST', '/telegram/login/resend'),
      code: (code: string) =>
        request<TelegramLoginStatus>('POST', '/telegram/login/code', { body: { code } }),
      password: (password: string) =>
        request<TelegramLoginStatus>('POST', '/telegram/login/password', { body: { password } }),
      cancel: () => request<TelegramLoginStatus>('POST', '/telegram/login/cancel'),
    },
    logout: () => request<TelegramLoginStatus>('POST', '/telegram/logout'),
  },

  chains: {
    list: (
      filters: ListFilters & {
        group_id?: number
        status?: ChainStatus
        account_type?: AccountType
        broker?: Broker
      } = {},
      signal?: AbortSignal,
    ) => request<Page<Chain>>('GET', '/chains', { query: filters, signal }),
    get: (id: string, signal?: AbortSignal) =>
      request<ChainDetail>('GET', `/chains/${id}`, { signal }),
    stopAfterCurrent: (id: string) =>
      request<ChainControl>('POST', `/chains/${id}/stop-after-current`),
    end: (id: string) => request<ChainControl>('POST', `/chains/${id}/end`),
  },

  trades: {
    list: (
      filters: ListFilters & {
        group_id?: number
        status?: TradeStatus
        account_type?: AccountType
        broker?: Broker
      } = {},
      signal?: AbortSignal,
    ) => request<Page<Trade>>('GET', '/trades', { query: filters, signal }),
    get: (id: string, signal?: AbortSignal) => request<Trade>('GET', `/trades/${id}`, { signal }),
  },

  history: {
    list: (
      filters: ListFilters & {
        group_id?: number
        outcome?: HistoryOutcome
        account_type?: AccountType
        broker?: Broker
      } = {},
      signal?: AbortSignal,
    ) => request<Page<HistoryEntry>>('GET', '/history', { query: filters, signal }),
  },

  signals: {
    list: (
      filters: ListFilters & { group_id?: number; status?: SignalStatus } = {},
      signal?: AbortSignal,
    ) => request<Page<Signal>>('GET', '/signals', { query: filters, signal }),
    get: (id: string, signal?: AbortSignal) => request<Signal>('GET', `/signals/${id}`, { signal }),
  },

  risk: {
    get: (signal?: AbortSignal) => request<Risk>('GET', '/risk', { signal }),
    setLimits: (body: RiskLimitsInput) => request<RiskLimits>('PUT', '/risk/limits', { body }),
    events: (filters: ListFilters = {}, signal?: AbortSignal) =>
      request<Page<RiskEvent>>('GET', '/risk/events', { query: filters, signal }),
  },

  killSwitch: {
    engage: (stopChains = false) =>
      request<Controls>('POST', '/kill-switch', { body: { stop_chains: stopChains } }),
    release: () => request<Controls>('DELETE', '/kill-switch'),
  },

  account: {
    get: (signal?: AbortSignal) => request<Account>('GET', '/account', { signal }),
    /** `password` is needed to switch to REAL, not to go back to demo. */
    set: (accountType: AccountType, password?: string) =>
      request<Account>('PUT', '/account', {
        body:
          password === undefined
            ? { account_type: accountType }
            : { account_type: accountType, password },
      }),
    setRealTrading: (allowed: boolean, password: string) =>
      request<Account>('PUT', '/account/real-trading', { body: { allowed, password } }),
  },

  engine: {
    get: (signal?: AbortSignal) => request<EngineInfo>('GET', '/engine', { signal }),
    start: () => request<EngineInfo>('POST', '/engine/start'),
    stop: () => request<EngineInfo>('POST', '/engine/stop'),
    restart: () => request<EngineInfo>('POST', '/engine/restart'),
  },

  reports: {
    summary: (filters: ReportFilters, signal?: AbortSignal) =>
      request<ReportSummary>('GET', '/reports/summary', { query: reportQuery(filters), signal }),
    breakdown: (by: BreakdownKind, filters: ReportFilters, signal?: AbortSignal) =>
      request<ReportBreakdown>('GET', '/reports/breakdown', {
        query: { ...reportQuery(filters), by },
        signal,
      }),
    equity: (filters: ReportFilters, signal?: AbortSignal) =>
      request<ReportEquity>('GET', '/reports/equity', { query: reportQuery(filters), signal }),
    depth: (filters: ReportFilters, signal?: AbortSignal) =>
      request<ReportDepth>('GET', '/reports/depth', { query: reportQuery(filters), signal }),
  },
}

/** What every report can be narrowed by. `from` is inclusive, `to` exclusive (ISO times). */
export interface ReportFilters {
  account_type: AccountType
  from?: string
  to?: string
  group_id?: number
  session_id?: number
  /** One broker's trades; `all` adds every broker's money together (the page says so). */
  broker?: Broker | 'all'
  strategy?: Strategy
  asset?: string
  utc_offset_minutes?: number
}

function reportQuery(filters: ReportFilters): Query {
  return { ...filters }
}

/** Address of a CSV download (a plain link: the browser saves the file). */
export function reportCsvUrl(
  kind: 'trades' | BreakdownKind,
  filters: ReportFilters,
  delimiter: 'comma' | 'semicolon' = 'comma',
): string {
  const query = kind === 'trades' ? reportQuery(filters) : { ...reportQuery(filters), by: kind }
  const path = kind === 'trades' ? '/reports/export/trades.csv' : '/reports/export/breakdown.csv'
  return url(path, { ...query, delimiter })
}
