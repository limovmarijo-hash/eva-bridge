"""EVA TICK quote-flow feature layer v2; historical/PAPER only."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Sequence


def normalize_timestamp(raw: int) -> int:
    """Normalize Binance epoch milliseconds or microseconds to microseconds."""
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError("timestamp must be an integer epoch")
    if raw >= 10**14:
        return raw
    if raw >= 10**11:
        return raw * 1000
    raise ValueError("timestamp is not a plausible epoch ms/us")


@dataclass(frozen=True)
class Trade:
    agg_id: int
    ts_us: int
    price: Decimal
    qty: Decimal
    buyer_maker: bool

    @property
    def aggressive_side(self) -> int:
        return -1 if self.buyer_maker else 1

    @property
    def signed_quote_notional(self) -> Decimal:
        return Decimal(self.aggressive_side) * self.price * self.qty


def parse_aggtrade_row(row: Sequence[str]) -> Trade:
    # Binance Spot aggTrades CSV: aggTradeId, price, qty, firstId, lastId, time, isBuyerMaker[, isBestMatch]
    if len(row) < 7:
        raise ValueError("aggTrade row requires at least 7 fields")
    try:
        agg_id = int(row[0])
        price = Decimal(row[1])
        qty = Decimal(row[2])
        stamp = normalize_timestamp(int(row[5]))
    except (ValueError, TypeError, InvalidOperation) as exc:
        raise ValueError("invalid aggTrade numeric field") from exc
    flag = row[6].strip().lower()
    if flag not in ("true", "false"):
        raise ValueError("buyer-maker flag must be literal true or false")
    if agg_id < 0 or not price.is_finite() or price <= 0 or not qty.is_finite() or qty <= 0:
        raise ValueError("aggTrade ID must be nonnegative; price and quantity must be finite and positive")
    return Trade(agg_id, stamp, price, qty, flag == "true")


def validate_order(trades: Sequence[Trade]) -> None:
    for i in range(1, len(trades)):
        prev, cur = trades[i - 1], trades[i]
        if cur.ts_us < prev.ts_us or cur.agg_id <= prev.agg_id:
            raise ValueError("trades must be chronological with strictly increasing aggregate IDs")


def signed_quote_flow(trades: Sequence[Trade], end_ts_us: int, lookback_us: int) -> dict:
    if isinstance(lookback_us, bool) or lookback_us <= 0:
        raise ValueError("lookback must be a positive integer")
    if isinstance(end_ts_us, bool) or end_ts_us <= 0:
        raise ValueError("end timestamp must be a positive integer")
    validate_order(trades)
    start = end_ts_us - lookback_us
    window = [t for t in trades if start <= t.ts_us <= end_ts_us]
    signed = sum((t.signed_quote_notional for t in window), Decimal(0))
    gross = sum((t.price * t.qty for t in window), Decimal(0))
    return {
        "signed_quote_notional": signed,
        "gross_quote_notional": gross,
        "quote_imbalance": signed / gross if gross else Decimal(0),
        "trade_count": len(window),
        "last_included_ts_us": window[-1].ts_us if window else None,
    }
