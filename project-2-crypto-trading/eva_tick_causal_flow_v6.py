"""Market-specific Binance Vision aggTrade archive CSV adapters for PAPER research.

The documented USD-M Futures archive CSV has seven columns; Spot archive CSVs
have eight. Current USD-M REST JSON has a different contract (including `nq`)
and is intentionally not parsed here. This module does not model fills.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable, Sequence

from eva_tick_causal_flow_v4 import CausalTradeTape, Trade, timestamp_to_us


def _integer(value: str, field: str) -> int:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a CSV string")
    text = value.strip()
    if not text or not text.isascii() or not text.isdecimal():
        raise ValueError(f"{field} must be a nonnegative integer")
    return int(text)


def _positive_decimal(value: str, field: str) -> Decimal:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a CSV string")
    try:
        result = Decimal(value.strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{field} must be a valid decimal") from exc
    if not result.is_finite() or result <= 0:
        raise ValueError(f"{field} must be finite and positive")
    return result


def _strict_bool(value: str, field: str) -> bool:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a CSV string")
    normalized = value.strip().lower()
    if normalized not in {"true", "false"}:
        raise ValueError(f"{field} must be literal true or false")
    return normalized == "true"


@dataclass(frozen=True)
class BinanceAggTradeV6:
    market_type: str
    agg_id: int
    price: Decimal
    quantity: Decimal
    first_trade_id: int
    last_trade_id: int
    timestamp_us: int
    buyer_maker: bool
    best_match: bool | None

    def __post_init__(self):
        if self.market_type not in {"um", "spot"}:
            raise ValueError("market_type must be 'um' or 'spot'")
        for field in ("agg_id", "first_trade_id", "last_trade_id"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{field} must be a nonnegative integer")
        if self.first_trade_id > self.last_trade_id:
            raise ValueError("first trade ID cannot exceed last trade ID")
        if isinstance(self.timestamp_us, bool) or not isinstance(self.timestamp_us, int) or self.timestamp_us <= 0:
            raise ValueError("timestamp must be positive integer microseconds")
        if type(self.buyer_maker) is not bool:
            raise ValueError("buyer_maker must be bool")
        if self.market_type == "spot":
            if type(self.best_match) is not bool:
                raise ValueError("Spot best_match must be bool")
        elif self.best_match is not None:
            raise ValueError("USD-M Futures has no best_match source column")
        for field in ("price", "quantity"):
            value = getattr(self, field)
            if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
                raise ValueError(f"{field} must be finite positive Decimal")

    def to_causal_trade(self) -> Trade:
        return Trade(
            agg_id=self.agg_id,
            ts_us=self.timestamp_us,
            price=self.price,
            qty=self.quantity,
            buyer_maker=self.buyer_maker,
        )


def parse_aggtrade_row(
    row: Sequence[str], *, market_type: str, timestamp_unit: str
) -> BinanceAggTradeV6:
    """Parse exactly seven USD-M or eight Spot Binance Vision archive CSV columns."""
    if market_type not in {"um", "spot"}:
        raise ValueError("market_type must be 'um' or 'spot'")
    expected = 7 if market_type == "um" else 8
    if isinstance(row, (str, bytes)) or len(row) != expected:
        raise ValueError(
            f"Binance {market_type} aggTrade row must contain exactly {expected} fields"
        )
    agg_id = _integer(row[0], "aggregate ID")
    price = _positive_decimal(row[1], "price")
    quantity = _positive_decimal(row[2], "quantity")
    first_trade_id = _integer(row[3], "first trade ID")
    last_trade_id = _integer(row[4], "last trade ID")
    timestamp_us = timestamp_to_us(row[5], timestamp_unit)
    buyer_maker = _strict_bool(row[6], "buyer-maker flag")
    best_match = _strict_bool(row[7], "best-match flag") if market_type == "spot" else None
    return BinanceAggTradeV6(
        market_type, agg_id, price, quantity, first_trade_id, last_trade_id,
        timestamp_us, buyer_maker, best_match,
    )


def parse_aggtrade_rows(
    rows: Iterable[Sequence[str]], *, market_type: str, symbol: str,
    venue: str, timestamp_unit: str,
) -> tuple[tuple[BinanceAggTradeV6, ...], CausalTradeTape]:
    records = tuple(
        parse_aggtrade_row(row, market_type=market_type, timestamp_unit=timestamp_unit)
        for row in rows
    )
    tape = CausalTradeTape(
        (record.to_causal_trade() for record in records),
        symbol=symbol, venue=venue, timestamp_unit=timestamp_unit,
    )
    return records, tape
