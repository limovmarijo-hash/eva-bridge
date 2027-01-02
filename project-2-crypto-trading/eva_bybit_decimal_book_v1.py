"""Exact-decimal Bybit Linear order-book snapshot features.

This module parses one identity-bound STANDARD order-book snapshot. It does not
replay deltas, model queue position, or establish executable fills. Inputs must
retain the exchange's plain decimal strings; float inputs are rejected to avoid
silently preserving already-rounded binary values.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from typing import Any


_DECIMAL_WIRE_PATTERN = re.compile(r"[0-9]+(?:\.[0-9]+)?", re.ASCII)
_SYMBOL_WIRE_PATTERN = re.compile(r"[A-Z0-9]+", re.ASCII)


def _positive_decimal(value: Any, field: str) -> Decimal:
    if not isinstance(value, str) or not _DECIMAL_WIRE_PATTERN.fullmatch(value):
        raise ValueError(f"{field} must be a plain decimal string")
    try:
        result = Decimal(value)
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field} must be a valid decimal string") from None
    if not result.is_finite() or result <= 0:
        raise ValueError(f"{field} must be finite and positive")
    return result


def _nonnegative_int(value: Any, field: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a non-negative integer")
    return value


@dataclass(frozen=True)
class DecimalBookLevel:
    price: Decimal
    size: Decimal


@dataclass(frozen=True)
class DecimalBookSnapshot:
    symbol: str
    depth: int
    ts_ms: int
    cts_ms: int
    update_id: int
    sequence: int
    bids: tuple[DecimalBookLevel, ...]
    asks: tuple[DecimalBookLevel, ...]

    @classmethod
    def from_bybit_event(
        cls, event: dict[str, Any], *, expected_symbol: str, expected_depth: int = 200
    ) -> "DecimalBookSnapshot":
        if not isinstance(expected_symbol, str) or not _SYMBOL_WIRE_PATTERN.fullmatch(expected_symbol):
            raise ValueError("expected_symbol must be non-empty uppercase ASCII alphanumeric text")
        if type(expected_depth) is not int or expected_depth not in (1, 50, 200, 1000):
            raise ValueError("unsupported standard order-book depth")
        if not isinstance(event, dict) or event.get("type") != "snapshot":
            raise ValueError("a standard order-book snapshot event is required")
        if event.get("topic") != f"orderbook.{expected_depth}.{expected_symbol}":
            raise ValueError("missing or mismatched order-book topic")
        data = event.get("data")
        if not isinstance(data, dict) or data.get("s") != expected_symbol:
            raise ValueError("missing or mismatched order-book symbol")

        ts_ms = _nonnegative_int(event.get("ts"), "ts")
        cts_ms = _nonnegative_int(event.get("cts"), "cts")
        update_id = _nonnegative_int(data.get("u"), "u")
        sequence = _nonnegative_int(data.get("seq"), "seq")
        if ts_ms == 0 or cts_ms == 0 or update_id == 0:
            raise ValueError("timestamps and update ID must be positive")

        def parse_side(name: str, *, descending: bool) -> tuple[DecimalBookLevel, ...]:
            raw = data.get(name)
            if not isinstance(raw, list) or not raw:
                raise ValueError(f"{name} must be a non-empty level array")
            levels: list[DecimalBookLevel] = []
            for item in raw:
                if not isinstance(item, (list, tuple)) or len(item) != 2:
                    raise ValueError(f"{name} levels must contain price and size")
                price = _positive_decimal(item[0], f"{name} price")
                size = _positive_decimal(item[1], f"{name} size")
                if levels:
                    previous = levels[-1].price
                    if (descending and previous <= price) or (not descending and previous >= price):
                        raise ValueError(f"{name} prices must be strictly ordered and unique")
                levels.append(DecimalBookLevel(price, size))
            if len(levels) > expected_depth:
                raise ValueError(f"{name} exceeds subscribed depth")
            return tuple(levels)

        bids = parse_side("b", descending=True)
        asks = parse_side("a", descending=False)
        if bids[0].price >= asks[0].price:
            raise ValueError("crossed or locked top of book")
        return cls(
            symbol=expected_symbol, depth=expected_depth, ts_ms=ts_ms,
            cts_ms=cts_ms, update_id=update_id, sequence=sequence,
            bids=bids, asks=asks,
        )

    def features(self, levels: int = 5) -> dict[str, Decimal]:
        if type(levels) is not int or levels < 1:
            raise ValueError("levels must be a positive integer")
        with localcontext() as context:
            context.prec = 50
            bid = self.bids[0]
            ask = self.asks[0]
            mid = (bid.price + ask.price) / Decimal(2)
            bid_depth = sum((level.size for level in self.bids[:levels]), Decimal(0))
            ask_depth = sum((level.size for level in self.asks[:levels]), Decimal(0))
            total_depth = bid_depth + ask_depth
            microprice = (
                ask.price * bid.size + bid.price * ask.size
            ) / (bid.size + ask.size)
            ten_thousand = Decimal(10_000)
            return {
                "mid": mid,
                "spread_bps": (ask.price - bid.price) / mid * ten_thousand,
                "l1_imbalance": (bid.size - ask.size) / (bid.size + ask.size),
                "depth_imbalance": (bid_depth - ask_depth) / total_depth,
                "microprice": microprice,
                "microprice_displacement_bps": (microprice - mid) / mid * ten_thousand,
                "bid_depth_base": bid_depth,
                "ask_depth_base": ask_depth,
            }
