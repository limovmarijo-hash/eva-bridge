from dataclasses import dataclass
from math import isfinite
from typing import Sequence

@dataclass(frozen=True)
class Trade:
    agg_id: int
    ts_us: int
    price: float
    qty: float
    buyer_maker: bool

    @property
    def aggressive_side(self) -> int:
        return -1 if self.buyer_maker else 1

    @property
    def signed_quote_notional(self) -> float:
        return self.aggressive_side * self.price * self.qty

def normalize_timestamp(raw: int) -> int:
    """Normalize Binance Spot epoch ms/us timestamps to microseconds."""
    if raw >= 10**14: return raw
    if raw >= 10**11: return raw * 1000
    raise ValueError("invalid Binance epoch timestamp")

def parse_aggtrade_row(row: Sequence[str]) -> Trade:
    """Parse documented Spot aggTrades CSV: id, price, qty, ..., timestamp, buyer-maker."""
    if len(row) < 7: raise ValueError("aggTrade row requires at least 7 fields")
    agg_id = int(row[0])
    price, qty = float(row[1]), float(row[2])
    stamp = normalize_timestamp(int(row[5]))
    flag = row[6].strip().lower()
    if flag not in ("true", "false"): raise ValueError("buyer-maker flag must be literal true or false")
    if agg_id < 0 or not isfinite(price) or price <= 0 or not isfinite(qty) or qty <= 0:
        raise ValueError("invalid aggregate ID, price, or quantity")
    return Trade(agg_id, stamp, price, qty, flag == "true")

def signed_quote_flow(trades: Sequence[Trade], end_ts_us: int, lookback_us: int) -> dict:
    """Causal inclusive event-time window; decision must occur after end_ts_us is observed."""
    if lookback_us <= 0: raise ValueError("lookback must be positive")
    for i in range(len(trades)-1):
        a, b = trades[i], trades[i+1]
        if a.ts_us > b.ts_us or a.agg_id >= b.agg_id:
            raise ValueError("trades must be ordered by timestamp and strictly increasing aggregate ID")
    start = end_ts_us - lookback_us
    window = [t for t in trades if start <= t.ts_us <= end_ts_us]
    signed = sum(t.signed_quote_notional for t in window)
    gross = sum(t.price * t.qty for t in window)
    return {"signed_quote_notional": signed, "gross_quote_notional": gross,
            "quote_imbalance": signed / gross if gross else 0.0,
            "trade_count": len(window),
            "last_included_ts_us": window[-1].ts_us if window else None}
