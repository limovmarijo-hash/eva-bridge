"""Exact-Decimal replay for Bybit's standard snapshot/delta order-book channel.

This is a deterministic research primitive. It does not infer packet loss from
standard-channel update-ID jumps, model queue position, or claim executable fills.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re
from typing import Any

from eva_bybit_decimal_book_v1 import DecimalBookLevel, DecimalBookSnapshot


class DecimalBookReplayError(ValueError):
    """The event cannot safely be applied to the current standard book."""


class DecimalStandardBook:
    def __init__(self, *, expected_symbol: str, depth: int = 200, max_levels: int | None = None):
        if not isinstance(expected_symbol, str) or not expected_symbol or not expected_symbol.isascii() or not expected_symbol.isupper() or not expected_symbol.isalnum():
            raise ValueError("expected_symbol must be uppercase ASCII alphanumeric text")
        if type(depth) is not int or depth not in (1, 50, 200, 1000):
            raise ValueError("unsupported standard order-book depth")
        if max_levels is None:
            max_levels = depth
        if type(max_levels) is not int or not 1 <= max_levels <= depth:
            raise ValueError("max_levels must be between one and subscribed depth")
        self.expected_symbol = expected_symbol
        self.depth = depth
        self.max_levels = max_levels
        self._bids: dict[Decimal, Decimal] = {}
        self._asks: dict[Decimal, Decimal] = {}
        self._snapshot: DecimalBookSnapshot | None = None

    @staticmethod
    def _integer(value: Any, field: str, *, allow_zero: bool = False) -> int:
        if type(value) is not int or value < (0 if allow_zero else 1):
            raise DecimalBookReplayError(f"{field} must be a {'non-negative' if allow_zero else 'positive'} integer")
        return value

    @staticmethod
    def _level_rows(rows: Any, field: str, *, allow_zero_size: bool) -> list[tuple[Decimal, Decimal]]:
        if not isinstance(rows, list):
            raise DecimalBookReplayError(f"{field} must be a list")
        parsed: list[tuple[Decimal, Decimal]] = []
        seen: set[Decimal] = set()
        for item in rows:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                raise DecimalBookReplayError(f"{field} levels must contain price and size")
            price_text, size_text = item
            if not isinstance(price_text, str) or not isinstance(size_text, str):
                raise DecimalBookReplayError(f"{field} price and size must be decimal strings")
            decimal_pattern = r"[0-9]+(?:\.[0-9]+)?"
            if not re.fullmatch(decimal_pattern, price_text) or not re.fullmatch(decimal_pattern, size_text):
                raise DecimalBookReplayError(f"{field} values must be plain decimal strings")
            try:
                price, size = Decimal(price_text), Decimal(size_text)
            except InvalidOperation:
                raise DecimalBookReplayError(f"{field} contains an invalid decimal") from None
            if not price.is_finite() or price <= 0 or not size.is_finite():
                raise DecimalBookReplayError(f"{field} contains a non-finite or non-positive price")
            if size < 0 or (size == 0 and not allow_zero_size):
                raise DecimalBookReplayError(f"{field} contains an invalid size")
            if price in seen:
                raise DecimalBookReplayError(f"{field} contains a duplicate price")
            seen.add(price)
            parsed.append((price, size))
        return parsed

    @staticmethod
    def _ordered(rows: list[tuple[Decimal, Decimal]], field: str, *, descending: bool) -> None:
        prices = [price for price, _ in rows]
        if any(
            (prices[index] <= prices[index + 1] if descending else prices[index] >= prices[index + 1])
            for index in range(len(prices) - 1)
        ):
            raise DecimalBookReplayError(f"{field} prices must be strictly ordered and unique")

    def _make_snapshot(self, bids: dict[Decimal, Decimal], asks: dict[Decimal, Decimal],
                       ts: int, cts: int, update_id: int, sequence: int) -> DecimalBookSnapshot:
        bid_rows = sorted(bids.items(), reverse=True)[:self.max_levels]
        ask_rows = sorted(asks.items())[:self.max_levels]
        if not bid_rows or not ask_rows:
            raise DecimalBookReplayError("empty side; book unavailable")
        if bid_rows[0][0] >= ask_rows[0][0]:
            raise DecimalBookReplayError("crossed or locked reconstructed book")
        return DecimalBookSnapshot(
            symbol=self.expected_symbol,
            depth=self.depth,
            ts_ms=ts,
            cts_ms=cts,
            update_id=update_id,
            sequence=sequence,
            bids=tuple(DecimalBookLevel(price, size) for price, size in bid_rows),
            asks=tuple(DecimalBookLevel(price, size) for price, size in ask_rows),
        )

    def apply(self, event: dict[str, Any]) -> DecimalBookSnapshot:
        if not isinstance(event, dict):
            raise DecimalBookReplayError("event must be an object")
        event_type = event.get("type")
        if event_type not in ("snapshot", "delta"):
            raise DecimalBookReplayError("unknown standard order-book event type")
        if event.get("topic") != f"orderbook.{self.depth}.{self.expected_symbol}":
            raise DecimalBookReplayError("missing or mismatched order-book topic")
        data = event.get("data")
        if not isinstance(data, dict) or data.get("s") != self.expected_symbol:
            raise DecimalBookReplayError("missing or mismatched order-book symbol")

        try:
            ts = self._integer(event.get("ts"), "ts")
            cts = self._integer(event.get("cts"), "cts")
            update_id = self._integer(data.get("u"), "u")
            sequence = self._integer(data.get("seq"), "seq", allow_zero=True)
            bids = self._level_rows(data.get("b"), "bids", allow_zero_size=event_type == "delta")
            asks = self._level_rows(data.get("a"), "asks", allow_zero_size=event_type == "delta")

            if event_type == "snapshot":
                self._ordered(bids, "bids", descending=True)
                self._ordered(asks, "asks", descending=False)
                new_bids = {price: size for price, size in bids if size > 0}
                new_asks = {price: size for price, size in asks if size > 0}
                snapshot = self._make_snapshot(new_bids, new_asks, ts, cts, update_id, sequence)
            else:
                if self._snapshot is None:
                    raise DecimalBookReplayError("delta before valid snapshot")
                previous = self._snapshot
                if update_id <= previous.update_id:
                    raise DecimalBookReplayError("stale or duplicate update ID")
                if sequence < previous.sequence:
                    raise DecimalBookReplayError("cross-sequence regressed")
                if ts < previous.ts_ms or cts < previous.cts_ms:
                    raise DecimalBookReplayError("system or matching-engine timestamp regressed")
                new_bids, new_asks = dict(self._bids), dict(self._asks)
                for price, size in bids:
                    if size == 0:
                        new_bids.pop(price, None)
                    else:
                        new_bids[price] = size
                for price, size in asks:
                    if size == 0:
                        new_asks.pop(price, None)
                    else:
                        new_asks[price] = size
                snapshot = self._make_snapshot(new_bids, new_asks, ts, cts, update_id, sequence)
        except DecimalBookReplayError:
            # A malformed event for this stream invalidates the replay baseline.
            self._bids = {}
            self._asks = {}
            self._snapshot = None
            raise

        self._bids = {level.price: level.size for level in snapshot.bids}
        self._asks = {level.price: level.size for level in snapshot.asks}
        self._snapshot = snapshot
        return snapshot

    def state(self) -> DecimalBookSnapshot:
        if self._snapshot is None:
            raise DecimalBookReplayError("book is not synchronized")
        return self._snapshot
