// The cached server state. `status` is special: it is kept current by the live feed (a snapshot
// replaces it, events patch it), so it never refetches by itself. Everything else is a normal query
// that the live feed marks stale when something relevant happens.
import { useQuery, type QueryClient } from '@tanstack/react-query'
import { api, type BacktestChainFilters, type ReportFilters } from './client'
import type {
  AccountType,
  BreakdownKind,
  Broker,
  ChainStatus,
  SignalStatus,
  Snapshot,
  TradeStatus,
  HistoryOutcome,
} from './types'

export interface Paging {
  limit: number
  offset: number
}

export const keys = {
  status: ['status'] as const,
  risk: ['risk'] as const,
  groups: ['groups'] as const,
  sessions: ['sessions'] as const,
  session: (id: number) => ['sessions', id] as const,
  sessionRuns: ['session-runs'] as const,
  patterns: ['patterns'] as const,
  group: (id: number) => ['groups', id] as const,
  chains: ['chains'] as const,
  trades: ['trades'] as const,
  history: ['history'] as const,
  signals: ['signals'] as const,
  riskEvents: ['risk-events'] as const,
  reports: ['reports'] as const,
  health: ['health'] as const,
  auth: ['auth'] as const,
  people: ['people'] as const,
  links: ['people', 'links'] as const,
  bot: ['bot'] as const,
  telegramConnection: ['account', 'telegram'] as const,
  settings: ['settings'] as const,
  engine: ['engine'] as const,
  telegramLogin: ['telegram', 'login'] as const,
  quotexLogin: ['quotex', 'login'] as const,
  envLogins: ['settings', 'env-logins'] as const,
  secrets: ['secrets'] as const,
  derivAssets: ['deriv', 'assets'] as const,
  brokers: ['brokers'] as const,
  prices: ['prices'] as const,
  backtests: ['backtests'] as const,
  market: ['market'] as const,
}

export function useStatus() {
  return useQuery<Snapshot>({
    queryKey: keys.status,
    queryFn: ({ signal }) => api.status(signal),
    staleTime: Infinity, // the live feed keeps it current
  })
}

export function useEngine() {
  return useQuery({ queryKey: keys.engine, queryFn: ({ signal }) => api.engine.get(signal) })
}

export function useTelegramLogin() {
  return useQuery({
    queryKey: keys.telegramLogin,
    queryFn: ({ signal }) => api.telegram.login.status(signal),
    staleTime: 0, // a login in progress may have been changed from another window
  })
}

export function useQuotexLogin() {
  return useQuery({
    queryKey: keys.quotexLogin,
    queryFn: ({ signal }) => api.quotex.login.status(signal),
    staleTime: 0,
    // while the application is talking to Quotex there is nothing to type: look again soon
    refetchInterval: (query) => (query.state.data?.state === 'working' ? 2000 : false),
  })
}

/** The old logins in `.env` are the admin's: the query is for the admin only. */
export function useEnvLogins(enabled = true) {
  return useQuery({
    queryKey: keys.envLogins,
    queryFn: ({ signal }) => api.envLogins.get(signal),
    enabled,
  })
}

/** The installation's settings (log level, hosts...) are the admin's too. */
export function useSettings(enabled = true) {
  return useQuery({
    queryKey: keys.settings,
    queryFn: ({ signal }) => api.settings.get(signal),
    enabled,
  })
}

/** Everybody's status and the "Forgot password?" requests: the admin's page. */
export function usePeople(enabled = true) {
  return useQuery({
    queryKey: keys.people,
    queryFn: ({ signal }) => api.people.list(signal),
    enabled,
    refetchInterval: 30_000, // status changes without anybody clicking: engines start, people log in
  })
}

/** The Telegram bot's state (the admin's Settings page). */
export function useBot(enabled = true) {
  return useQuery({
    queryKey: keys.bot,
    queryFn: ({ signal }) => api.bot.get(signal),
    enabled,
    refetchInterval: 15_000, // it may come up or fail on its own
  })
}

/** Whether the bot is on and whether this person is connected to it (the Account page). */
export function useTelegramConnection(poll = false) {
  return useQuery({
    queryKey: keys.telegramConnection,
    queryFn: ({ signal }) => api.botConnection.get(signal),
    // while the person is pressing Start in Telegram, until they are connected
    refetchInterval: poll ? (query) => (query.state.data?.connected ? false : 3_000) : false,
  })
}

export function useInvitations(enabled = true) {
  return useQuery({
    queryKey: [...keys.links, 'invite'],
    queryFn: ({ signal }) => api.people.links('invite', signal),
    enabled,
  })
}

export function useSecrets() {
  return useQuery({ queryKey: keys.secrets, queryFn: ({ signal }) => api.secrets.list(signal) })
}

/** Deriv's assets for the session form, as the running engine knows them. */
export function useDerivAssets(enabled = true) {
  return useQuery({
    queryKey: keys.derivAssets,
    queryFn: ({ signal }) => api.deriv.assets(signal),
    enabled,
    staleTime: 60_000,
  })
}

export function useBrokers() {
  return useQuery({ queryKey: keys.brokers, queryFn: ({ signal }) => api.brokers.list(signal) })
}

export function useRisk() {
  return useQuery({ queryKey: keys.risk, queryFn: ({ signal }) => api.risk.get(signal) })
}

export function useGroups() {
  return useQuery({
    queryKey: keys.groups,
    queryFn: ({ signal }) => api.groups.list({ limit: 200 }, signal),
  })
}

export function useGroup(id: number) {
  return useQuery({
    queryKey: keys.group(id),
    queryFn: ({ signal }) => api.groups.get(id, signal),
  })
}

/** While a trend session runs, what it sees in the market is asked for again this often; so
 * are the results of simulations, which send no live message. */
export const TREND_POLL_MS = 5_000

export function useSessions() {
  return useQuery({
    queryKey: keys.sessions,
    queryFn: ({ signal }) => api.sessions.list({ limit: 200 }, signal),
    refetchInterval: (query) =>
      query.state.data?.items.some(
        (s) => (s.opens === 'breakout' && s.active_run !== null) || s.simulating !== null,
      )
        ? TREND_POLL_MS
        : false,
  })
}

export function useSession(id: number) {
  return useQuery({
    queryKey: keys.session(id),
    queryFn: ({ signal }) => api.sessions.get(id, signal),
  })
}

export interface SessionRunFilters extends Paging {
  session_id?: number
}

export function useSessionRuns(filters: SessionRunFilters) {
  return useQuery({
    queryKey: [...keys.sessionRuns, filters],
    queryFn: ({ signal }) => api.sessions.runs(filters, signal),
    placeholderData: (previous) => previous,
    refetchInterval: (query) =>
      query.state.data?.items.some((r) => r.simulations.some((s) => s.state !== 'ended'))
        ? TREND_POLL_MS
        : false,
  })
}

export function useSimulationHistory(id: string, paging: Paging, live: boolean) {
  return useQuery({
    queryKey: ['simulation-history', id, paging],
    queryFn: ({ signal }) => api.sessions.simulationHistory(id, paging, signal),
    placeholderData: (previous) => previous,
    refetchInterval: live ? TREND_POLL_MS : false,
  })
}

/** After a session or a run changed: the lists that show them fetch again. */
export async function invalidateSessions(client: QueryClient): Promise<void> {
  await Promise.all([
    client.invalidateQueries({ queryKey: keys.sessions }),
    client.invalidateQueries({ queryKey: keys.sessionRuns }),
  ])
}

/** The owner's saved custom patterns (decision D-93), for the strategy forms. */
export function usePatterns(enabled = true) {
  return useQuery({
    queryKey: keys.patterns,
    queryFn: ({ signal }) => api.patterns.list(signal),
    enabled,
    staleTime: 30_000,
  })
}

export interface TradeFilters extends Paging {
  group_id?: number
  status?: TradeStatus
  account_type?: AccountType
  broker?: Broker
}

export function useTrades(filters: TradeFilters) {
  return useQuery({
    queryKey: [...keys.trades, filters],
    queryFn: ({ signal }) => api.trades.list(filters, signal),
    placeholderData: (previous) => previous, // keep the old page on screen while the next loads
  })
}

export interface HistoryFilters extends Paging {
  group_id?: number
  outcome?: HistoryOutcome
  account_type?: AccountType
  broker?: Broker
}

/** The trade history, one row per chain (a pair and its recoveries together). */
export function useHistory(filters: HistoryFilters) {
  return useQuery({
    queryKey: [...keys.history, filters],
    queryFn: ({ signal }) => api.history.list(filters, signal),
    placeholderData: (previous) => previous,
  })
}

export interface SignalFilters extends Paging {
  group_id?: number
  status?: SignalStatus
}

export function useSignals(filters: SignalFilters) {
  return useQuery({
    queryKey: [...keys.signals, filters],
    queryFn: ({ signal }) => api.signals.list(filters, signal),
    placeholderData: (previous) => previous,
  })
}

export interface ChainFilters extends Paging {
  group_id?: number
  status?: ChainStatus
}

/** After a change the server confirmed, make the lists that show it fetch again. */
export function invalidateGroups(client: QueryClient): Promise<void> {
  return client.invalidateQueries({ queryKey: keys.groups })
}

// --- reports: nothing refreshes them by itself, the owner asks ("Refresh") or changes a filter ---

export function useReportSummary(filters: ReportFilters) {
  return useQuery({
    queryKey: [...keys.reports, 'summary', filters],
    queryFn: ({ signal }) => api.reports.summary(filters, signal),
    placeholderData: (previous) => previous,
  })
}

export function useReportBreakdown(by: BreakdownKind, filters: ReportFilters) {
  return useQuery({
    queryKey: [...keys.reports, 'breakdown', by, filters],
    queryFn: ({ signal }) => api.reports.breakdown(by, filters, signal),
    placeholderData: (previous) => previous,
  })
}

export function useReportEquity(filters: ReportFilters) {
  return useQuery({
    queryKey: [...keys.reports, 'equity', filters],
    queryFn: ({ signal }) => api.reports.equity(filters, signal),
    placeholderData: (previous) => previous,
  })
}

export function useReportDepth(filters: ReportFilters) {
  return useQuery({
    queryKey: [...keys.reports, 'depth', filters],
    queryFn: ({ signal }) => api.reports.depth(filters, signal),
    placeholderData: (previous) => previous,
  })
}

/** How often the page asks "is anything wrong?". Short enough to notice a drop within moments. */
export const HEALTH_POLL_MS = 15_000

export function usePrices() {
  return useQuery({
    queryKey: keys.prices,
    queryFn: ({ signal }) => api.prices.list(signal),
    // `job.changed` events refresh it; while a download runs, poll too, in case one is missed
    refetchInterval: (query) => (query.state.data?.running ? 3000 : false),
  })
}

export function useAssetNames() {
  return useQuery({
    queryKey: [...keys.prices, 'assets'],
    queryFn: ({ signal }) => api.prices.assets(signal),
    staleTime: 3_600_000, // Deriv's list hardly changes
  })
}

export function usePriceDownloads() {
  return useQuery({
    queryKey: [...keys.prices, 'downloads'],
    queryFn: ({ signal }) => api.prices.downloads(signal),
  })
}

export function useBacktests() {
  return useQuery({
    queryKey: keys.backtests,
    queryFn: ({ signal }) => api.backtests.list(signal),
    refetchInterval: (query) =>
      query.state.data?.items.some((b) => b.state === 'running') ? 3000 : false,
  })
}

export function useBacktest(id: number) {
  return useQuery({
    queryKey: [...keys.backtests, id],
    queryFn: ({ signal }) => api.backtests.get(id, signal),
    refetchInterval: (query) => (query.state.data?.state === 'running' ? 2000 : false),
  })
}

export function useBacktestChains(id: number, filters: BacktestChainFilters) {
  return useQuery({
    queryKey: [...keys.backtests, id, 'chains', filters],
    queryFn: ({ signal }) => api.backtests.chains(id, filters, signal),
  })
}

export function useBacktestPairs(id: number | null, run: number) {
  return useQuery({
    queryKey: [...keys.backtests, id, 'pairs', run],
    queryFn: ({ signal }) => api.backtests.pairs(id ?? 0, run, signal),
    enabled: id !== null,
    staleTime: Infinity, // a finished backtest never changes
  })
}

/** A stretch of a finished backtest's run, for the Replay page; it never changes. */
export function useBacktestReplay(
  request: { id: number; run: number; start: string; end: string } | null,
) {
  return useQuery({
    queryKey: [
      ...keys.backtests,
      request?.id,
      'replay',
      request?.run,
      request?.start,
      request?.end,
    ],
    queryFn: ({ signal }) =>
      api.backtests.replay(
        request?.id ?? 0,
        { run: request?.run ?? 0, start: request?.start ?? '', end: request?.end ?? '' },
        signal,
      ),
    enabled: request !== null,
    staleTime: Infinity,
  })
}

export function useHealth() {
  return useQuery({
    queryKey: keys.health,
    queryFn: ({ signal }) => api.health(signal),
    refetchInterval: HEALTH_POLL_MS,
    retry: false, // a failed check is itself the answer: "cannot reach the backend"
    staleTime: 0,
  })
}

export function useMarketPatterns(enabled = true) {
  return useQuery({
    enabled,
    queryKey: [...keys.market, 'patterns'],
    queryFn: ({ signal }) => api.market.patterns(signal),
    staleTime: Infinity, // fixed by the server's code
  })
}
