"""EVA TICK quote-flow v3: validated immutable tape and causal as-of features.
Historical/PAPER only. No execution or order placement.
"""
from bisect import bisect_right
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable, Sequence


def _decimal(value) -> Decimal:
    try:
        d = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("price/quantity must be valid decimals") from exc
    if not d.is_finite() or d <= 0:
        raise ValueError("price and quantity must be finite and positive")
    return d


def normalize_timestamp(raw: int) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError("timestamp must be integer epoch ms/us")
    if raw >= 10**14:
        return raw
    if raw >= 10**11:
        return raw * 1000
    raise ValueError("timestamp is not plausible epoch ms/us")


@dataclass(frozen=True)
class Trade:
    agg_id: int
    ts_us: int
    price: Decimal
    qty: Decimal
    buyer_maker: bool

    def __post_init__(self):
        if isinstance(self.agg_id, bool) or not isinstance(self.agg_id, int) or self.agg_id < 0:
            raise ValueError("aggregate ID must be a nonnegative integer")
        if isinstance(self.ts_us, bool) or not isinstance(self.ts_us, int) or self.ts_us <= 0:
            raise ValueError("timestamp must be a positive integer in microseconds")
        if type(self.buyer_maker) is not bool:
            raise ValueError("buyer_maker must be bool")
        object.__setattr__(self, "price", _decimal(self.price))
        object.__setattr__(self, "qty", _decimal(self.qty))

    @property
    def aggressive_side(self) -> int:
        return -1 if self.buyer_maker else 1

    @property
    def signed_quote_notional(self) -> Decimal:
        return Decimal(self.aggressive_side) * self.price * self.qty


def parse_aggtrade_row(row: Sequence[str]) -> Trade:
    if len(row) < 7:
        raise ValueError("aggTrade row requires at least 7 fields")
    try:
        agg_id = int(row[0])
        ts_us = normalize_timestamp(int(row[5]))
    except (ValueError, TypeError) as exc:
        raise ValueError("invalid aggTrade ID or timestamp") from exc
    flag = row[6].strip().lower()
    if flag not in ("true", "false"):
        raise ValueError("buyer-maker flag must be literal true or false")
    return Trade(agg_id, ts_us, _decimal(row[1]), _decimal(row[2]), flag == "true")


@dataclass(frozen=True, init=False)
class ValidatedTradeTape:
    """One immutable symbol/venue tape. Validate once before feature queries."""
    symbol: str
    venue: str
    trades: tuple[Trade, ...]
    _timestamps: tuple[int, ...]

    def __init__(self, trades: Iterable[Trade], *, symbol: str, venue: str):
        if not symbol or not venue:
            raise ValueError("symbol and venue are required to prevent cross-market mixing")
        items = tuple(trades)
        for i, t in enumerate(items):
            if not isinstance(t, Trade):
                raise ValueError("tape contains non-Trade object")
            if i:
                p = items[i - 1]
                if t.ts_us < p.ts_us or t.agg_id <= p.agg_id:
                    raise ValueError("tape must be chronological with strictly increasing aggregate IDs")
        object.__setattr__(self, "symbol", symbol)
        object.__setattr__(self, "venue", venue)
        object.__setattr__(self, "trades", items)
        object.__setattr__(self, "_timestamps", tuple(t.ts_us for t in items))

    def signed_quote_flow(self, end_ts_us: int, lookback_us: int) -> dict:
        if isinstance(end_ts_us, bool) or not isinstance(end_ts_us, int) or end_ts_us <= 0:
            raise ValueError("end timestamp must be positive integer microseconds")
        if isinstance(lookback_us, bool) or not isinstance(lookback_us, int) or lookback_us <= 0:
            raise ValueError("lookback must be positive integer microseconds")
        stop = bisect_right(self._timestamps, end_ts_us)
        start_ts = end_ts_us - lookback_us
        start = bisect_right(self._timestamps, start_ts - 1, 0, stop)
        window = self.trades[start:stop]
        signed = sum((t.signed_quote_notional for t in window), Decimal(0))
        gross = sum((t.price * t.qty for t in window), Decimal(0))
        return {
            "symbol": self.symbol, "venue": self.venue,
            "signed_quote_notional": signed, "gross_quote_notional": gross,
            "quote_imbalance": signed / gross if gross else Decimal(0),
            "trade_count": len(window),
            "last_included_ts_us": window[-1].ts_us if window else None,
            "first_included_ts_us": window[0].ts_us if window else None,
            "decision_ts_us": end_ts_us,
            "decision_after_event_required": True,
        }
