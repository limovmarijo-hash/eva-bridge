#!/usr/bin/env python3
"""Strict Bybit public trade/book feature adapter, PAPER research only."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from typing import Sequence
import math

@dataclass(frozen=True)
class Trade:
    ts_ms: int
    price: float
    size: float
    taker_side: str
    exec_id: str = ""

    @property
    def signed_quote_notional(self) -> float:
        return (self.size if self.taker_side == "Buy" else -self.size) * self.price


def parse_bybit_trade(row: dict) -> Trade:
    side = str(row["side"]).capitalize()
    if side not in ("Buy", "Sell"):
        raise ValueError(f"invalid Bybit taker side: {side!r}")
    ts = int(row["time"])
    price, size = float(row["price"]), float(row["size"])
    if ts <= 0 or not math.isfinite(price) or price <= 0 or not math.isfinite(size) or size <= 0:
        raise ValueError("invalid timestamp, price, or size")
    return Trade(ts, price, size, side, str(row.get("execId", "")))

@dataclass(frozen=True)
class Book:
    ts_ms: int
    bids: tuple[tuple[float, float], ...]
    asks: tuple[tuple[float, float], ...]
    seq: int = 0

    @classmethod
    def from_bybit_snapshot(cls, row: dict) -> "Book":
        ts = int(row["cts"] if "cts" in row else row["ts"])
        seq = int(row.get("seq", 0))
        bids = tuple((float(p), float(q)) for p, q in row["b"])
        asks = tuple((float(p), float(q)) for p, q in row["a"])
        if ts <= 0 or seq < 0 or not bids or not asks:
            raise ValueError("book requires valid timestamp/sequence and both sides")
        for p, q in bids + asks:
            if not math.isfinite(p) or not math.isfinite(q) or p <= 0 or q <= 0:
                raise ValueError("book levels must have finite positive price and size")
        if bids[0][0] >= asks[0][0]:
            raise ValueError("crossed/locked top of book; quarantine snapshot")
        if any(bids[i][0] <= bids[i+1][0] for i in range(len(bids)-1)):
            raise ValueError("bids must be strictly descending without duplicate prices")
        if any(asks[i][0] >= asks[i+1][0] for i in range(len(asks)-1)):
            raise ValueError("asks must be strictly ascending without duplicate prices")
        return cls(ts, bids, asks, seq)

    def features(self, levels: int = 5) -> dict[str, float]:
        if levels < 1:
            raise ValueError("levels must be positive")
        bpx, bq = self.bids[0]
        apx, aq = self.asks[0]
        mid = (bpx + apx) / 2
        bid_depth = sum(q for _, q in self.bids[:levels])
        ask_depth = sum(q for _, q in self.asks[:levels])
        total = bid_depth + ask_depth
        micro = (apx * bq + bpx * aq) / (bq + aq)
        return {
            "mid": mid,
            "spread_bps": (apx - bpx) / mid * 10_000,
            "l1_imbalance": (bq-aq)/(bq+aq),
            "depth_imbalance": (bid_depth-ask_depth)/total if total else 0.0,
            "microprice_displacement_bps": (micro-mid)/mid*10_000,
            "bid_depth_base": bid_depth,
            "ask_depth_base": ask_depth,
        }


def signed_flow(trades: Sequence[Trade], end_ts_ms: int, lookback_ms: int) -> dict[str, float]:
    if lookback_ms <= 0:
        raise ValueError("lookback must be positive")
    if any(trades[i].ts_ms > trades[i+1].ts_ms for i in range(len(trades)-1)):
        raise ValueError("trades must be sorted by timestamp")
    window = [t for t in trades if end_ts_ms-lookback_ms <= t.ts_ms <= end_ts_ms]
    signed = sum(t.signed_quote_notional for t in window)
    gross = sum(t.size*t.price for t in window)
    return {"signed_quote_notional": signed, "gross_quote_notional": gross,
            "quote_imbalance": signed/gross if gross else 0.0,
            "trade_count": float(len(window))}


def asof_book(book_rows: Sequence[Book], event_ts_ms: int, max_age_ms: int) -> Book | None:
    if max_age_ms < 0:
        raise ValueError("max_age_ms must be non-negative")
    eligible = [b for b in book_rows if b.ts_ms <= event_ts_ms]
    if not eligible:
        return None
    chosen = max(eligible, key=lambda b: (b.ts_ms, b.seq))
    return chosen if event_ts_ms-chosen.ts_ms <= max_age_ms else None


@dataclass(frozen=True)
class ArchiveTrade:
    """Exact-decimal trade parsed from Bybit's public daily linear CSV archive."""

    ts_us: int
    price: Decimal
    size: Decimal
    taker_side: str
    exec_id: str

    @property
    def signed_quote_notional(self) -> Decimal:
        sign = Decimal(1) if self.taker_side == "Buy" else Decimal(-1)
        with localcontext() as context:
            context.prec = max(
                28,
                len(self.price.as_tuple().digits)
                + len(self.size.as_tuple().digits) + 1,
            )
            return sign * self.price * self.size


def parse_bybit_archive_trade(row: dict, expected_symbol: str | None = None) -> ArchiveTrade:
    """Parse public archive fields without losing 100-microsecond precision.

    The archive uses decimal Unix seconds, side as taker side, and trdMatchID.
    This is separate from parse_bybit_trade(), which accepts API rows in ms.
    """
    try:
        timestamp = Decimal(str(row["timestamp"]))
        price = Decimal(str(row["price"]))
        size = Decimal(str(row["size"]))
    except (KeyError, TypeError, ValueError, InvalidOperation):
        raise ValueError("invalid Bybit archive timestamp, price, or size") from None
    if not timestamp.is_finite() or timestamp <= 0:
        raise ValueError("invalid Bybit archive timestamp")
    timestamp_us_decimal = timestamp * Decimal(1_000_000)
    if timestamp_us_decimal != timestamp_us_decimal.to_integral_value():
        raise ValueError("Bybit archive timestamp exceeds microsecond precision")
    if not price.is_finite() or price <= 0 or not size.is_finite() or size <= 0:
        raise ValueError("invalid Bybit archive price or size")

    side = str(row.get("side", "")).capitalize()
    if side not in ("Buy", "Sell"):
        raise ValueError(f"invalid Bybit archive taker side: {side!r}")
    symbol = str(row.get("symbol", ""))
    if not symbol or symbol != symbol.upper():
        raise ValueError("invalid Bybit archive symbol")
    if expected_symbol is not None and symbol != expected_symbol:
        raise ValueError("Bybit archive symbol does not match the requested symbol")
    exec_id = str(row.get("trdMatchID", "")).strip()
    if not exec_id:
        raise ValueError("Bybit archive trade is missing trdMatchID")

    return ArchiveTrade(
        ts_us=int(timestamp_us_decimal),
        price=price,
        size=size,
        taker_side=side,
        exec_id=exec_id,
    )
