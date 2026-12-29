"""Strict Binance Spot aggTrade archive CSV adapter for causal PAPER research.

This eight-column contract is Spot archive CSV only. Do not use it for USD-M
Futures archive rows or USD-M REST JSON; use the market-specific v6 adapter.
This is ingestion/validation only and does not place orders or model fills.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable, Sequence

from eva_tick_causal_flow_v4 import CausalTradeTape, Trade, timestamp_to_us


def _nonnegative_integer(value: str, field: str) -> int:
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
class BinanceAggTrade:
    """One validated eight-column Binance aggTrade record."""

    agg_id: int
    price: Decimal
    quantity: Decimal
    first_trade_id: int
    last_trade_id: int
    timestamp_us: int
    buyer_maker: bool
    best_match: bool

    def __post_init__(self):
        if isinstance(self.agg_id, bool) or not isinstance(self.agg_id, int) or self.agg_id < 0:
            raise ValueError("aggregate ID must be a nonnegative integer")
        if isinstance(self.first_trade_id, bool) or not isinstance(self.first_trade_id, int) or self.first_trade_id < 0:
            raise ValueError("first trade ID must be a nonnegative integer")
        if isinstance(self.last_trade_id, bool) or not isinstance(self.last_trade_id, int) or self.last_trade_id < 0:
            raise ValueError("last trade ID must be a nonnegative integer")
        if self.first_trade_id > self.last_trade_id:
            raise ValueError("first trade ID cannot exceed last trade ID")
        if isinstance(self.timestamp_us, bool) or not isinstance(self.timestamp_us, int) or self.timestamp_us <= 0:
            raise ValueError("timestamp must be positive integer microseconds")
        if type(self.buyer_maker) is not bool or type(self.best_match) is not bool:
            raise ValueError("aggTrade flags must be bool")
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


def parse_aggtrade_row(row: Sequence[str], *, timestamp_unit: str) -> BinanceAggTrade:
    """Parse the exact Binance aggTrades schema (8 columns, in source order)."""
    if isinstance(row, (str, bytes)) or len(row) != 8:
        raise ValueError("Binance aggTrade row must contain exactly eight fields")
    agg_id = _nonnegative_integer(row[0], "aggregate ID")
    price = _positive_decimal(row[1], "price")
    quantity = _positive_decimal(row[2], "quantity")
    first_trade_id = _nonnegative_integer(row[3], "first trade ID")
    last_trade_id = _nonnegative_integer(row[4], "last trade ID")
    timestamp_us = timestamp_to_us(row[5], timestamp_unit)
    buyer_maker = _strict_bool(row[6], "buyer-maker flag")
    best_match = _strict_bool(row[7], "best-match flag")
    return BinanceAggTrade(
        agg_id=agg_id,
        price=price,
        quantity=quantity,
        first_trade_id=first_trade_id,
        last_trade_id=last_trade_id,
        timestamp_us=timestamp_us,
        buyer_maker=buyer_maker,
        best_match=best_match,
    )


def parse_aggtrade_rows(
    rows: Iterable[Sequence[str]],
    *,
    symbol: str,
    venue: str,
    timestamp_unit: str,
) -> tuple[tuple[BinanceAggTrade, ...], CausalTradeTape]:
    """Validate all source rows, then build the existing strict causal tape."""
    records = tuple(parse_aggtrade_row(row, timestamp_unit=timestamp_unit) for row in rows)
    tape = CausalTradeTape(
        (record.to_causal_trade() for record in records),
        symbol=symbol,
        venue=venue,
        timestamp_unit=timestamp_unit,
    )
    return records, tape
