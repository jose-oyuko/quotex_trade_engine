"""When a Quotex trade ends (decision D-93).

In the default `TIME` mode the library asks Quotex to close a trade at a clock-aligned moment worked
out from this PC's clock when the order is built (`pyquotex.expiration.get_expiration_time_quotex`,
pyquotex 1.1.0): the next multiple of the trade length, or the one after it when more than half of
the length has already gone. A trade placed just after a candle starts therefore ends at the end of
that candle, a little less than the length chosen. On the owner's 298 one-minute Quotex trades the
result arrived a median of 0.04 s after that moment.

This is the same rule written out, so that nothing but `pyquotex_client.py` imports the library
(a test holds the two to the same answer). It is only used to *simulate* trades; the orders keep
asking the library.
"""

from __future__ import annotations

import math
import time
from datetime import datetime, timedelta

from app.brokers.base import PricedTrade

ACK_LEAD_S = 0.7  # an order is built about this long before its acknowledgement (median 0.69 s)
HALF_ROUND_TRIP_S = 0.35  # ... and accepted about half of that before it


def time_mode_expiry(placed_at: float, duration_s: int) -> int:
    """The epoch second at which a trade built at `placed_at` (epoch seconds) ends."""
    now = datetime.fromtimestamp(int(placed_at))
    if duration_s < 60:
        shift = 1 if now.second >= 30 else 0
        return int(
            time.mktime(
                (now.replace(second=0, microsecond=0) + timedelta(minutes=shift + 1)).timetuple()
            )
        )
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    since = int((now - midnight).total_seconds())
    step = 2 if since % duration_s > duration_s / 2 else 1
    return int(
        (midnight + timedelta(seconds=((since // duration_s) + step) * duration_s)).timestamp()
    )


def quotex_priced_trade(
    acked_at: float, duration_s: int, *, offset_s: float = 0.0, time_mode: str = "TIME"
) -> PricedTrade:
    """Where the prices of a trade acknowledged at `acked_at` (this PC's clock) are read, in
    Quotex's own clock (`offset_s` ahead of this PC's). The entry is the latest price known when
    Quotex accepted the order, about half a round trip before the acknowledgement. In `TIME` mode
    the trade ends at the clock-aligned moment the library asked for, which is in Quotex's time;
    in `TIMER` mode a countdown of the length from when Quotex accepted it."""
    accepted = acked_at + offset_s - HALF_ROUND_TRIP_S
    entry_after = math.floor(accepted) - 1
    if time_mode.upper() == "TIMER":
        end = math.floor(accepted) + duration_s
    else:
        end = time_mode_expiry(acked_at - ACK_LEAD_S, duration_s)
    return PricedTrade(entry_after=entry_after, exit_at=end, ends_at=end - offset_s)
