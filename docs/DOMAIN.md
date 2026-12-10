# Domain Reference

Terms and exact rules. Tests must be named after the examples here.

## 1. Vocabulary

- **Group** — a Telegram group/channel the owner listens to, with its own settings.
- **Signal** — a parsed trade instruction: `asset`, `direction` (`call`/`put`), `duration_s`,
  optional `entry_time`.
- **Chain** — the original signal trade plus its automatic follow-ups after losses.
- **Step** — position in a chain. Step 0 = the original signal trade; step *k* = the *k*-th follow-up.
- **Base stake** — the amount of step 0. **Multiplier list** — `m1…mN`, one value per follow-up step.
- **Max steps (N)** — number of follow-ups allowed. A chain has at most `N + 1` trades.
- **Direction** — `call` (BUY/UP) or `put` (SELL/DOWN).
- **Trading session** — a schedule saved on the dashboard (D-71): one asset, a time window, a strategy and
  optional profit and loss targets. While its window is open it opens **pairs** by itself, with no Telegram
  signal. **Run** — one occurrence of a session (one window). **Pair** — a CALL and a PUT on the session's
  asset, opened together; each is an ordinary chain. **Round** — one attempt to open a pair (it can be skipped).

## 2. Strategies (per group)

Let `k` = consecutive losses in the chain so far (`k ≥ 1` when choosing a follow-up), `origin` = the
direction of the original signal, `stake(k) = base × m_k` (multiplier index `k` is 1-based;
if the list is shorter than `N`, the owner-facing validation must reject it — never silently reuse).

| Strategy | Direction of follow-up `k` | Stake of follow-up `k` | Chain ends |
|---|---|---|---|
| `no_martingale` | no follow-ups | `base` always | after every trade |
| `martingale` | same as `origin` | `base × m_k` | first win, or after the limit below |
| `flip_every_loss` | flip when `k` is odd: `origin` flipped, `origin`, flipped, … | `base × m_k` | first win, or after follow-up `N` loses |
| `two_step_flip` | flip when `(k // 2)` is odd: `origin, origin, flipped, flipped, origin, …` | `base × m_k` | first win, or after follow-up `N` loses |
| `growing_flip` (D-83) | blocks of 1, 1, 2, 2, 3 from step 0: `origin, flipped, origin, origin, flipped, flipped, origin, origin, origin` | `base × m_k` | first win, or after follow-up `N` loses; `N` ≤ 8 (9 trades) |
| `custom` (D-93) | the owner's own list, one entry per trade; `false` = same as `origin`, `true` = flipped; entry 0 must be `false` | `base × m_k` | first win, or after follow-up `N` loses; length = `N + 1` |

A win at any step ends the chain and resets everything to base. After the final follow-up loses, the
chain ends as `exhausted` and the system returns to base for the next signal.

> Legacy detail of the old bot (do not copy blindly): its plain `martingale` stopped after `max` losses,
> i.e. one trade fewer than the flip strategies, and could fire an extra base-stake trade at the end.
> In the new system **all martingale-family strategies use the same rule: original + N follow-ups**,
> and no trade is placed after the chain is exhausted.

### Worked examples (base 100, N = 3, multipliers [2.0, 2.5, 3.0], origin = CALL, every trade loses)

`flip_every_loss`
| Trade | Direction | Stake |
|---|---|---|
| step 0 | CALL | 100 |
| step 1 | PUT | 200 |
| step 2 | CALL | 250 |
| step 3 | PUT | 300 |
→ chain `exhausted`.

`two_step_flip`
| Trade | Direction | Stake |
|---|---|---|
| step 0 | CALL | 100 |
| step 1 | CALL | 200 |
| step 2 | PUT | 250 |
| step 3 | PUT | 300 |
→ with N = 4 the next would be CALL at `base × m4`. Chain `exhausted` after step N loses.

`growing_flip` (N = 8; from CALL; a PUT start is the mirror, which is what a session pair's second leg does)
| Step | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| Direction | CALL | PUT | CALL | CALL | PUT | PUT | CALL | CALL | CALL |
→ chain `exhausted` if step 8 loses too. It is a flip strategy for D-9 and D-70.

`custom` (D-93; N = 3; pattern `buy, sell, buy, buy` from CALL; a PUT start is the mirror)
| Step | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Direction | CALL | PUT | CALL | CALL |
→ chain `exhausted` if step 3 loses too. It is a flip strategy for D-9 and D-70.

**The custom strategy is for sessions and their simulations only** (decision D-93). A Telegram group may not choose it; if a group created through the API somehow has it, the group form shows it as `flip_every_loss` (the closest flip strategy it can display).

`martingale`: CALL 100 → CALL 200 → CALL 250 → CALL 300.

Win at step 2 of `flip_every_loss`: CALL 100 (L) → PUT 200 (L) → CALL 250 (W) → chain `completed`, next signal starts at base.

An 8-step chain (N = 8) simply needs eight multipliers; the setup UI collects one per step.

## 3. Chain rules

- The follow-up uses the **same asset and the same expiry** as the original signal.
- A follow-up is placed **immediately** when the loss is known.
- Chains are keyed by `(group_id, asset)`; unrelated chains never share counters.
- While a `flip_*` chain is active for a group, **new signals from that group are ignored** and recorded
  as `ignored: chain active` (D-9). `martingale` and `no_martingale` open independent chains. (The check
  is per group, not per `(group, asset)`.)
- **Opposite pair (D-70).** A flip group with `allow_opposite_pair` on also accepts a second signal while one
  chain runs, if it is the **opposite direction on the same asset**: it becomes its own chain, so the two never
  share a step or a counter. At most two chains run together; any other signal is ignored as above.
- Chain statuses: `pending`, `open`, `completed` (won), `exhausted` (all steps lost), `stopped`
  (owner action), `failed` (could not place an order), `unknown` (could not determine the result).
- Owner controls: **stop after current trade** (no further steps), **skip to base / end chain**,
  **pause group** (new signals ignored), **kill switch** (no new orders at all).
- If a follow-up order cannot be placed, the chain becomes `failed`, the group is released, and the
  event is surfaced — signals are never ignored forever because of a broken chain.

### Trading sessions (D-71 to D-73)

A session is saved with a hidden group of its own (`groups.source = 'session'`, no Telegram chat) that carries
the strategy settings, so chains, trades, reports and limits work as for any group. Its chains come from the
**session scheduler**, not from the signal pipeline, and decision D-9 does not apply to them (the scheduler
decides how many pairs run). Telegram signals and groups are not affected.

- **Window:** `[start, end)` in the session's own time zone, on the days chosen (`once`: the next window only;
  `weekdays`: any selection). It may cross midnight and belongs to the day it starts. A start time that does not
  exist that day (clocks going forward) means no window that day.
- **Several sessions may run at once** (decision D-91): windows may overlap, and each session has its own
  run, targets, counters and result. One session has at most one run: *Start now* is refused while it is
  running. The account is shared, so the kill switch and the account's risk limits (max stake, exposure,
  concurrent trades, daily limits) are over all sessions together; a limit one session's trades fill can
  block another's order. Quotex takes orders one at a time (D-27), so Quotex pairs of the same candle go out
  one after another. A window open when the engine starts is **not** started by itself, and a window missed
  while the engine was off is skipped.
- **First pair** at the start time (a *Start now* run: at once). **Sequential mode:** one pair at a time. When
  both chains have ended, wait `pause_s`, then open the next pair on the first candle boundary at or after that
  (candles are multiples of the trade length from 00:00 UTC; within 5 s after a boundary counts as on it). No pair
  opens at or after the window end.
- **Every-candle mode** (`mode: every_candle`): a pair at **every** candle boundary after the first, whatever is
  still running, up to `max_open_pairs` open at once (a pair is open while at least one of its chains runs). A
  candle that finds the limit reached gets no pair: the round is skipped and the run records it. `pause_s` is not
  used. The chains of different pairs share nothing (step, stakes, counters, owner controls), and every stop rule
  below applies to all of them: no new pair, and every running chain of every pair finishes. Once no later candle
  fits in the window, the run stops (`window_ended`) while the last pairs finish.
- **When pairs open (D-90):** `opens: window` (default): by the clock, as above. `opens: breakout` (Deriv,
  trades up to 15 minutes): the same rounds, but a pair opens only while a trend is on (section 9). Without a
  trend the run waits for the next candle; that is not a skipped round, and the run's note says what the
  market is doing.
- **Before a pair** (both legs are checked before either is sent): the kill switch is off, Quotex is connected,
  the asset is open and pays at least the minimum. Otherwise the round is **skipped**, the reason is recorded
  on the run, nothing is sent, and the next candle tries again.
- **Stopping is soft (D-72):** the window ends, the profit target or loss limit is reached, the maximum number of
  pairs is out, the owner presses *Stop*, or the kill switch is engaged: no new pair opens and **the chains
  already running finish**. A run's profit is the sum of the profits of its settled trades; a target is checked
  when a trade settles. The loss limit therefore stops new pairs but **does not cap the loss**.
- **Run states:** `running`, `stopping`, `ended`; end reasons `window_ended`, `profit_target`, `loss_limit`,
  `max_pairs`, `stopped`, `kill_switch`, `engine_stopped` (the engine was stopped normally),
  `interrupted` (the run was still going when the application stopped and could not carry on: its window
  ended meanwhile, the kill switch is on, its session was switched off), `error`. A run whose window is still
  open carries on at the next start (decision D-79, amending D-73); the rounds missed meanwhile count as
  skipped.
- **A step is never sent late (D-79):** a chain's next step is due when its open trade expires. A connection
  (or, on Deriv, the program) back before that: the chain continues. Back after it: the step was missed and
  the chain ends (`failed`, "missed: ..."), with the trade's real result.
- **A lopsided pair:** the second order of a pair refused after the first went out (for example by a limit):
  the run counts it, because only one leg is then exposed.
- The account cannot be switched while a run is going, and a session cannot be edited or deleted while it runs.

#### Simulations beside a session (D-92 Deriv, D-93 Quotex)

A session may carry up to five **simulations**: strategy, base stake, multipliers and `opens` of their own;
asset, trade length, window, mode, pair limit, targets and minimum payout are the session's. They start with
each run and **send no order**.

- A simulated trade is decided from the prices (D-82 on Deriv). On **Quotex** (D-93) the trade starts when the
  real one was acknowledged (else 1.8 s after the decision), takes the latest price known then as its entry,
  and ends on the next whole candle of Quotex's clock, with the latest price at or before it as its exit. This
  is an estimate; the agreement figure shows how well it fits the run's real trades. Quotex gives no price
  history, so a gap in the stream ends the chain *without a price*, and a breakout simulation learns the
  market from the run's start. A win pays what the run's last real win paid per unit
  staked, else the asset's payout percent. A tie loses.
- A real run that ends by itself (target, pair limit) leaves its simulations running to their own stops or
  the window's end. *Stop* and the kill switch stop them (open simulated chains finish). A new run of the
  session stops the older ones. An engine stop or a restart ends them (`engine_stopped`, `interrupted`).
- A trade whose prices cannot be had ends its chain, counted as *without a price*.
- Risk limits are not applied. Simulations do not block editing the session once the real run has ended,
  nor switching the account or a broker.

## 4. Signal formats and parser notes

Formats handled by the old parser (to be ported, then tested on real messages):

1. `ASSET: USD/JPY (OTC) | EXPIRATION: M1 | DIRECTION: BUY | ENTRY: 07:29` (with/without emojis, "ENTRY CONFIRMED" header)
2. `💰5 minutes expiry USD/BDT;15:00;PUT 🟥 …` (duration, pair, entry time, direction)
3. `USD/INR;03:30;PUT 🟥` (pair; time; direction, expiry may appear elsewhere in the message)
4. `GBP/CHF; 18:16; CALL🟩`
5. `EUR/USD CALL 60s` / `EURUSD PUT 1m`

Mapping: `BUY`/`UP`/`CALL` → `call`; `SELL`/`DOWN`/`PUT` → `put`. Duration in seconds
(`M5` / `5 minutes` → 300).

Known weaknesses to fix while porting:
- A word of 6+ letters after "expiry" (e.g. "Signal") was accepted as a pair → validate against known
  asset codes / the instrument list.
- Plural units ("5 minutes", "5-minute") and word boundaries around `PUT`/`BUY` (matched inside "input").
- Always appending `.OTC` / `_otc` → make it a per-group option (weekend/OTC vs real market).
- Naive local time and `day + 1` rollover for entry times → timezone-aware, month-safe.
- The message may state a time zone ("Time Zone: UTC -3"); treat the signal's entry time as that zone
  when present, otherwise use the group's configured zone.
- Gale lines ("1ST GALE — TIME TO 19:00") are channel-side martingale hints: **ignore them**; our own
  strategy decides follow-ups. Record them in the inbox only.
- Duplicate/edited messages must not create duplicate trades.

Quotex asset naming used by the library: `EURUSD` for real, `EURUSD_otc` for OTC; the library can try
the alternate name (`force_open`) when one is closed.

## 5. Configuration shape (per group; stored in the database)

```
group_id, telegram_chat_id, title, enabled,
parser: "legacy_v1" (more later),
asset_suffix_mode: "otc" | "none" | "auto",
timezone: "UTC-3" | IANA name,
strategy: "no_martingale" | "martingale" | "flip_every_loss" | "two_step_flip",
base_stake: decimal > 0,
max_steps: int >= 0,
multipliers: [decimal > 0] with len == max_steps,
min_payout_pct: 0–100,
allow_opposite_pair: bool (flip strategies only; default false),
```
Trading session (stored in `trading_sessions`; its strategy fields are the group settings of its hidden group):

```
name, enabled, asset: "EURUSD" | "EURUSD_otc", duration_s: 60|120|180|300|600|900|1800|3600|14400,
start_time, end_time: wall-clock "HH:MM" in `timezone` (end before start = crosses midnight),
timezone: "UTC-3" | IANA name,
repeat: "once" | "weekdays", weekdays: [0..6] (0 = Monday),
mode: "sequential" | "every_candle", max_open_pairs: int >= 1 (every_candle: pairs open at once),
pause_s: seconds to wait after a pair is over (sequential mode),
profit_target, loss_limit: decimal > 0 or none, max_pairs: int >= 1 or none,
strategy: { strategy, base_stake, max_steps, multipliers, min_payout_pct }
```

Global: `account_type` (demo/real), max stake, max concurrent trades, exposure cap, daily stop-loss,
daily profit target, kill-switch state.

## 6. Facts learned about Quotex / pyquotex (from the old bot and research)

- **Unofficial.** No public developer API was found. The library reverse-engineers the web client; it
  breaks when Quotex changes, and Cloudflare may block automated access. Automation may breach
  Quotex's rules and can get accounts restricted → keep real balances small, default to demo.
- **Domain.** The old hard-coded `qxbroker.com` stopped resolving (`getaddrinfo failed` = DNS failure).
  `quotex.com` worked. The library (1.1.0) takes `host`; alternatives mentioned upstream: `qxbroker.io`,
  `quotex.io`. Make the host a setting; document the change procedure.
- **Python ≥ 3.12 required** by pyquotex (it uses `str | Path` and newer syntax).
- **Latency pitfalls in 1.0.3:** `buy()` called a blocking HTTP profile request each time; the bot waited
  `duration + 5` s before reading results; polling used 0.2 s steps. Do not repeat these (D-13, D-14).
- **Payout data:** `get_payout_by_asset(asset, "1"|"5"|"24H")` and `get_payment()` read fixed positions of
  the pushed instrument list → sanity-check the values.
- **Results:** a trade's outcome arrives via websocket data (`listinfodata`, `game_state == 1`); `check_win(id)`
  polls it. Prefer an awaitable with timeout `duration + 60 s`.
- **Login:** may need an email PIN; session data is stored in `session.json` — keep it in `data/`, git-ignored,
  and (when frozen into an exe) next to the executable, not the temp dir.
- **Telegram login:** phone number must be international (`+<country code><number>`, no leading 0).
  Telethon `get_dialogs()` lists groups/channels; messages arrive through `events.NewMessage(chats=…)`.
  A blocking `input()` inside the event loop freezes Telethon — never do console input on the loop.

## 7. Facts about Deriv (decisions D-74 to D-77; checked live on the demo on 2026-11-17)

- **Official API.** A Personal Access Token and an app id (registered on https://developers.deriv.com)
  go in the headers of two REST calls: the account list (`GET options/accounts`), then a one-time link
  for the chosen account (`POST options/accounts/{id}/otp`). The link works once and expires within
  120 s, so every (re)connect asks for a new one. One token can list both demo and real accounts; the
  engine uses the demo token for demo and the real token for real, and refuses a link of the wrong kind.
- **Account numbers.** Demo accounts start `VR` or `DOT`, real ones `CR`, `MF`, `MLT` or `MX`. Deriv's
  own `account_type` field wins when it is there.
- **Rise/Fall** is `contract_category = "callput"` with `contract_type` `CALL` or `PUT` (it lists
  `barriers: 1`, the entry price). Higher/Lower has its own `higherlower` category, and `callputequal`
  (equal exit wins) is a different contract: both are left out. An equal exit on Rise/Fall is a loss;
  there is no draw.
- **Trade lengths are per asset.** Forex pairs offer Rise/Fall from **15 minutes** to 365 days; the
  synthetic indices (R_75 = Volatility 75 Index, and the like) from **15 seconds**. A signal or a
  session round with a length the asset does not offer is skipped with the reason ("Deriv does not
  offer 1 min Rise/Fall on EURUSD: it offers 15 min to 365 days"). The engine learns every open
  asset's lengths in the background after connecting (five assets per check).
- **No OTC pairs.** `EURUSD_otc` does not exist on Deriv. A Deriv group should use "Never OTC".
- **Names.** A forex pair keeps its Quotex name (`EURUSD` ↔ Deriv's `frxEURUSD`); a synthetic index is
  written with Deriv's own symbol (`R_75`, `1HZ100V`).
- **Payouts** seen on the demo: EURUSD 15 min 81%; R_75 1 and 5 min 88%. A 1.00 demo trade on R_75 for
  60 s was confirmed in 510 ms.
- **Orders are not serialised** (unlike Quotex, D-27): each `buy` waits for its own reply, so both legs
  of a session pair go out together.
- **When a result is known (D-82).** Deriv's schema: the entry tick is "the next tick after the start
  time"; the exit tick is "the latest tick at the end time", possibly a few seconds before it on an asset
  that does not tick every second. Deriv marks the contract sold later: on 2026-11-17/18 a median 3.6 s
  after the end on R_75 (it ticks every 2 s; `1HZ75V` ticks every second). With **Deriv early result** ON
  (Settings), the engine follows the asset's ticks and uses the result as soon as a tick at or after the
  end time has come: Rise wins when the exit is strictly above the entry, Fall when strictly below, equal
  loses; a win pays the contract's payout minus the stake. Deriv's own result is still awaited; if it
  differs, the trade is corrected, the day's figures with it, and the risk log says so
  (`early_result_corrected`). What the chain did on the early result cannot be undone. OFF by default,
  until the owner's `deriv:check --order --timeline` shows the two agree.
- **Past prices (D-84).** Deriv's public socket (`.../options/ws/public`) answers `ticks_history` with
  no token. It sends at most 1,000 prices per request, whatever `count` asks, and keeps about 364 days
  (checked 2026-11-19 on `1HZ75V` and `R_75`). For a period older than that it does not refuse: it sends
  *today's* prices, which the downloader drops because they are outside the period asked for.

## 8. Backtests (D-84)

A backtest replays a session-shaped setup on stored prices (`app/backtest/replay.py`):
- **Chains:** each leg of a pair is a chain run by the engine's own `Chain` and strategy code, so the step
  directions, stakes and the end of a chain are the live ones.
- **Pairs:** the session rules of section 3. A pair at the window's start, then one at a time (the next
  as soon as the last result is known, on the candle, after the pause) or one at every candle up to the
  open-pair limit. A profit target, loss limit or maximum of pairs (per window) stops new pairs; running
  chains finish.
- **A trade:** Deriv's rule. The contract starts at the purchase second, which is `order_delay_s` after
  the decision. The entry is the first price after the start; the exit is the latest price at or before
  start + length. Rise wins strictly above the entry, Fall strictly below; equal loses. A win pays
  `stake x payout %`.
- **Timing:** a follow-up is decided `step_delay_s` after the previous trade ended. A result counts as
  known 0.5 s after the end, which is when the next candle still sees the pair as open.
- **Nothing is guessed:** a trade whose seconds were not downloaded, or that has no price, is not
  decided. The pair is not opened (counted as "no price data"), or the chain ends there (`failed`).

## 9. Consolidations, breakouts and trends (D-85)

Candles of any length are made from stored prices (`app/market/candles.py`): aligned on the epoch, the
open is the first price inside, the close the last; a period without prices has no candle (a gap).

The detector (`app/market/detector.py`) reads candles one at a time and never looks ahead:
- **Consolidation:** the last `candles` candles match a pattern:
  - `alternating` (the owner's, default 5): every candle the opposite colour of the one before; an
    equal candle ends the run;
  - `mixed` (6, 1 miss): the same, but `misses` candles may fail to alternate;
  - `tight` (8, width 2): the window's high to low is at most `width` average candles (of the 50
    before it);
  - `overlap` (4): every candle opens and closes inside the high and low of the one before;
  - `choppy` (10, net 0.2): the net move is at most `net_share` of all the candles' moves.

  Its range is the window's lowest low to highest high. Every candle after it belongs to the
  consolidation until the breakout; one that stays inside while the pattern goes on matching widens
  the range with its wicks.
- **Breakout:** `breakout_candles` (default 2) candles in a row beyond the range on the same side, by
  `close` (default) or `touch` (any part beyond, and not the other side). A candle beyond the range counts
  even when it still matches the pattern. The consolidation ends where the breakout begins.
- **Trend:** from the breakout until the next consolidation. It ends where that consolidation's first
  candle starts, which is known only when the pattern completes (`stopped`). After a breakout the
  detector starts afresh, so the next consolidation is made of candles after it.
- **A gap** ends whatever was going on.

**The statistics** (`app/market/stats.py`):
- A flip pair opened on a candle goes as deep as the candles alternate after it (one leg loses the
  first trade, flips to the candle's colour, and loses while the colours alternate; an equal candle
  loses). *Deep* = 6 trades lost in a row by default. This is counted from candle colours; the
  backtests replay the real trades.
- **Describes:** the share of the candles of deep stretches that lie inside a consolidation.
- **Deep pairs** started at any candle, while trending (from the breakout until the next consolidation
  is found: what a trend session would trade), and in a known consolidation.
- **Waiting:** candles from a breakout until the next consolidation is found, against the same count
  from any candle, also started afresh.
- **The breakout's way:** the next candle, and all the trend's candles, against 53.2% (break-even at
  88%).
- Every share has its 95% range (Wilson): a difference inside it is noise.

**Trend sessions in a backtest** (Phase 31, `app/backtest/replay.py`): the same detector reads candles
of the trade length made from the backtest's prices, from 100 candles before a period's first window.
Pairs may open from the moment a breakout is known (`Trend.start`) until the next consolidation is
known (`Trend.stopped`) or `trend_max_candles` have passed, whichever is first; inside a session window
they open as the session's mode says. Running chains finish; a stretch going on when a window opens is
traded from the window's start. Phase 31's run on two weeks of `1HZ75V` found no advantage
(docs/reports/phase-31.md).

**Trend sessions live** (Phase 32, `app/sessions/trend.py` and `app/market/watch.py`): when a run starts,
the last 100 candles' prices are read from Deriv's price service, then Deriv's price stream is followed.
The same detector reads them, so pairs may open at the moments a backtest would open them. In addition:
- a candle counts only once a later price shows it is over (waited up to 5 s after a boundary);
- if the last candle read is not the one that just ended (no price in it, a silent stream), nothing opens;
- after 30 s without a price, or after a reconnect, the recent prices are read again;
- the phases shown are `loading`, `waiting` (for prices), `searching` (no consolidation yet),
  `consolidating` and `trending`; pairs open only in `trending`, and not once it is older than
  `trend_max_candles`.

