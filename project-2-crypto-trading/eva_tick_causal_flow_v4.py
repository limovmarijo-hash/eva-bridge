"""EVA TICK causal flow v4: explicit timestamp units and strict pre-cutoff windows.
Historical/PAPER only. No execution or order placement.
"""
from bisect import bisect_left
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable, Sequence


def _positive_decimal(value, field):
    try:
        d = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{field} must be a valid decimal") from exc
    if not d.is_finite() or d <= 0:
        raise ValueError(f"{field} must be finite and positive")
    return d


def _nonnegative_csv_integer(value, field):
    """Parse an exact unsigned decimal integer from a Binance CSV field."""
    if not isinstance(value, str) or not value or not value.isascii() or not value.isdigit():
        raise ValueError(f"{field} must be a nonnegative integer")
    return int(value)


def _csv_boolean(value, field):
    """Accept only the lowercase boolean tokens emitted by Binance CSV archives."""
    if value == "true":
        return True
    if value == "false":
        return False
    raise ValueError(f"{field} must be literal true or false")


def timestamp_to_us(raw, unit: str) -> int:
    if isinstance(raw, bool):
        raise ValueError("timestamp must be an integer")
    try:
        n = int(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError("timestamp must be an integer") from exc
    if str(raw).strip() not in (str(n), f"+{n}"):
        raise ValueError("timestamp must be an exact integer representation")
    if n <= 0:
        raise ValueError("timestamp must be positive")
    if unit == "ms":
        return n * 1000
    if unit == "us":
        return n
    raise ValueError("timestamp unit must be explicitly 'ms' or 'us'")


@dataclass(frozen=True)
class Trade:
    agg_id: int
    ts_us: int
    price: Decimal
    qty: Decimal
    buyer_maker: bool
    first_trade_id: int | None = None
    last_trade_id: int | None = None
    best_match: bool | None = None

    def __post_init__(self):
        if isinstance(self.agg_id, bool) or not isinstance(self.agg_id, int) or self.agg_id < 0:
            raise ValueError("aggregate ID must be a nonnegative integer")
        if isinstance(self.ts_us, bool) or not isinstance(self.ts_us, int) or self.ts_us <= 0:
            raise ValueError("timestamp must be positive integer microseconds")
        if type(self.buyer_maker) is not bool:
            raise ValueError("buyer_maker must be bool")
        metadata = (self.first_trade_id, self.last_trade_id, self.best_match)
        if any(value is not None for value in metadata):
            if (
                isinstance(self.first_trade_id, bool)
                or not isinstance(self.first_trade_id, int)
                or self.first_trade_id < 0
                or isinstance(self.last_trade_id, bool)
                or not isinstance(self.last_trade_id, int)
                or self.last_trade_id < self.first_trade_id
                or (self.best_match is not None and type(self.best_match) is not bool)
            ):
                raise ValueError("underlying trade ID range and best-match flag must be complete and valid")
        object.__setattr__(self, "price", _positive_decimal(self.price, "price"))
        object.__setattr__(self, "qty", _positive_decimal(self.qty, "quantity"))

    @property
    def signed_quote_notional(self):
        sign = -1 if self.buyer_maker else 1
        return Decimal(sign) * self.price * self.qty


@dataclass(frozen=True, init=False)
class CausalTradeTape:
    symbol: str
    venue: str
    timestamp_unit: str
    trades: tuple[Trade, ...]
    _timestamps: tuple[int, ...]

    def __init__(self, trades: Iterable[Trade], *, symbol: str, venue: str, timestamp_unit: str):
        if not isinstance(symbol, str) or not symbol.strip() or not isinstance(venue, str) or not venue.strip():
            raise ValueError("symbol and venue are required")
        if timestamp_unit not in ("ms", "us"):
            raise ValueError("timestamp unit must be explicit")
        items = tuple(trades)
        for i, t in enumerate(items):
            if not isinstance(t, Trade):
                raise ValueError("tape contains non-Trade object")
            if i:
                p = items[i - 1]
                if t.ts_us < p.ts_us or t.agg_id <= p.agg_id:
                    raise ValueError("tape must be chronological with strictly increasing aggregate IDs")
                if (
                    p.last_trade_id is not None
                    and t.first_trade_id is not None
                    and t.first_trade_id <= p.last_trade_id
                ):
                    raise ValueError(
                        "underlying trade ID ranges must be strictly increasing and non-overlapping"
                    )
        object.__setattr__(self, "symbol", symbol.strip().upper())
        object.__setattr__(self, "venue", venue.strip().upper())
        object.__setattr__(self, "timestamp_unit", timestamp_unit)
        object.__setattr__(self, "trades", items)
        object.__setattr__(self, "_timestamps", tuple(t.ts_us for t in items))

    def signed_quote_flow_before(self, decision_ts_us: int, lookback_us: int, *, latency_us: int):
        """Use only events strictly earlier than decision_ts_us-latency_us.

        Every event sharing the cutoff timestamp is excluded; this avoids inventing
        an ordering among exchange events with equal timestamp precision.
        """
        for name, value in (("decision_ts_us", decision_ts_us), ("lookback_us", lookback_us), ("latency_us", latency_us)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if decision_ts_us <= 0 or lookback_us <= 0:
            raise ValueError("decision timestamp and lookback must be positive")
        cutoff = decision_ts_us - latency_us
        if cutoff <= 0:
            raise ValueError("latency leaves no positive cutoff")
        start_ts = cutoff - lookback_us
        start = bisect_left(self._timestamps, start_ts)
        stop = bisect_left(self._timestamps, cutoff)
        window = self.trades[start:stop]
        signed = sum((t.signed_quote_notional for t in window), Decimal(0))
        gross = sum((t.price * t.qty for t in window), Decimal(0))
        return {
            "symbol": self.symbol,
            "venue": self.venue,
            "timestamp_unit": self.timestamp_unit,
            "signed_quote_notional": signed,
            "gross_quote_notional": gross,
            "quote_imbalance": signed / gross if gross else Decimal(0),
            "trade_count": len(window),
            "first_included_ts_us": window[0].ts_us if window else None,
            "last_included_ts_us": window[-1].ts_us if window else None,
            "exclusive_cutoff_ts_us": cutoff,
            "lookback_start_inclusive_ts_us": start_ts,
            "latency_us": latency_us,
        }


def parse_aggtrade_row(row: Sequence[str], *, timestamp_unit: str) -> Trade:
    """Parse the complete eight-column Binance Spot aggTrades CSV schema."""
    if not isinstance(row, (list, tuple)) or len(row) != 8:
        raise ValueError("Binance Spot aggTrade row requires exactly eight fields")
    agg_id = _nonnegative_csv_integer(row[0], "aggregate trade ID")
    first_trade_id = _nonnegative_csv_integer(row[3], "first trade ID")
    last_trade_id = _nonnegative_csv_integer(row[4], "last trade ID")
    if last_trade_id < first_trade_id:
        raise ValueError("last trade ID must not precede first trade ID")
    buyer_maker = _csv_boolean(row[6], "buyer-maker flag")
    best_match = _csv_boolean(row[7], "best-match flag")
    return Trade(
        agg_id,
        timestamp_to_us(row[5], timestamp_unit),
        _positive_decimal(row[1], "price"),
        _positive_decimal(row[2], "quantity"),
        buyer_maker,
        first_trade_id,
        last_trade_id,
        best_match,
    )

def parse_um_aggtrade_row(row: Sequence[str]) -> Trade:
    """Parse the seven-column Binance USD-M Futures aggTrades CSV schema.

    USD-M Futures archives follow /fapi/v1/aggTrades and use millisecond
    timestamps. Unlike Spot aggTrades, they do not contain a best-match flag.
    Source: https://github.com/binance/binance-public-data#data-information
    """
    if not isinstance(row, (list, tuple)) or len(row) != 7:
        raise ValueError("Binance USD-M Futures aggTrade row requires exactly seven fields")
    agg_id = _nonnegative_csv_integer(row[0], "aggregate trade ID")
    first_trade_id = _nonnegative_csv_integer(row[3], "first trade ID")
    last_trade_id = _nonnegative_csv_integer(row[4], "last trade ID")
    if last_trade_id < first_trade_id:
        raise ValueError("last trade ID must not precede first trade ID")
    buyer_maker = _csv_boolean(row[6], "buyer-maker flag")
    return Trade(
        agg_id,
        timestamp_to_us(row[5], "ms"),
        _positive_decimal(row[1], "price"),
        _positive_decimal(row[2], "quantity"),
        buyer_maker,
        first_trade_id,
        last_trade_id,
        None,
    )
