#!/usr/bin/env python3
"""Fail-closed Bybit STANDARD snapshot/delta replay guard. PAPER research only."""
from dataclasses import dataclass
from math import isfinite
from typing import Dict, Optional

class BookSyncError(ValueError):
    pass

@dataclass(frozen=True)
class BookState:
    ts_ms: int
    cts_ms: int
    update_id: int
    seq: int
    bids: tuple
    asks: tuple

class BybitStandardBook:
    def __init__(self, max_levels: int = 50):
        if not isinstance(max_levels, int) or isinstance(max_levels, bool) or max_levels < 1:
            raise ValueError("max_levels must be a positive integer")
        self.max_levels = max_levels
        self.bids: Dict[float, float] = {}
        self.asks: Dict[float, float] = {}
        self.u: Optional[int] = None
        self.seq: Optional[int] = None
        self.ts: Optional[int] = None
        self.cts: Optional[int] = None
        self.synced = False

    @staticmethod
    def _integer(value, field):
        if isinstance(value, bool):
            raise BookSyncError(f"invalid {field}")
        try:
            n = int(value)
            if str(n) != str(value).strip():
                if not (isinstance(value, int) and not isinstance(value, bool)):
                    raise ValueError
        except (TypeError, ValueError, OverflowError) as exc:
            raise BookSyncError(f"invalid {field}") from exc
        return n

    @staticmethod
    def _number(value, field):
        if isinstance(value, bool):
            raise BookSyncError(f"invalid {field}")
        try:
            x = float(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise BookSyncError(f"invalid {field}") from exc
        if not isfinite(x):
            raise BookSyncError(f"non-finite {field}")
        return x

    @classmethod
    def _levels(cls, rows, side):
        out, last = {}, None
        for row in rows:
            if len(row) < 2:
                raise BookSyncError("level must contain price and size")
            price = cls._number(row[0], "price")
            size = cls._number(row[1], "size")
            if price <= 0 or size <= 0:
                raise BookSyncError("snapshot prices and sizes must be positive")
            if price in out:
                raise BookSyncError("duplicate price level")
            if last is not None and ((side == "b" and price >= last) or (side == "a" and price <= last)):
                raise BookSyncError("snapshot levels must be strictly sorted")
            out[price], last = size, price
        return out

    @classmethod
    def _apply_side(cls, book, rows):
        for row in rows:
            if len(row) < 2:
                raise BookSyncError("delta level must contain price and size")
            price = cls._number(row[0], "delta price")
            size = cls._number(row[1], "delta size")
            if price <= 0 or size < 0:
                raise BookSyncError("invalid delta price/size")
            if size == 0:
                book.pop(price, None)
            else:
                book[price] = size

    def _trim(self):
        self.bids = dict(sorted(self.bids.items(), reverse=True)[:self.max_levels])
        self.asks = dict(sorted(self.asks.items())[:self.max_levels])

    def _apply_validated(self, event):
        if not isinstance(event, dict):
            raise BookSyncError("event must be an object")
        typ = event["type"].lower()
        data = event.get("data", event)
        if not isinstance(data, dict):
            raise BookSyncError("event data must be an object")
        ts = self._integer(event.get("ts", data.get("ts", 0)), "system timestamp")
        cts = self._integer(event.get("cts", data.get("cts", ts)), "matching-engine timestamp")
        u = self._integer(data["u"], "update ID")
        seq = self._integer(data["seq"], "cross sequence")
        if ts <= 0 or cts <= 0 or u < 1 or seq < 0:
            raise BookSyncError("invalid timestamp or sequence metadata")

        is_snapshot = typ == "snapshot" or (typ == "delta" and u == 1)
        if is_snapshot:
            bids = self._levels(data.get("b", []), "b")
            asks = self._levels(data.get("a", []), "a")
            if self.synced and (ts < self.ts or cts < self.cts or seq < self.seq):
                raise BookSyncError("snapshot chronology regressed")
            self.bids, self.asks = bids, asks
            self.u, self.seq, self.ts, self.cts = u, seq, ts, cts
            self.synced = True
        elif typ == "delta":
            if not self.synced:
                raise BookSyncError("delta before valid snapshot")
            if u <= self.u:
                raise BookSyncError("stale/duplicate update ID")
            if seq < self.seq or ts < self.ts or cts < self.cts:
                raise BookSyncError("event chronology regressed")
            new_bids, new_asks = dict(self.bids), dict(self.asks)
            self._apply_side(new_bids, data.get("b", []))
            self._apply_side(new_asks, data.get("a", []))
            self.bids, self.asks = new_bids, new_asks
            self.u, self.seq, self.ts, self.cts = u, seq, ts, cts
            self._trim()
        else:
            raise BookSyncError(f"unknown event type: {typ}")

        if not self.bids or not self.asks:
            raise BookSyncError("empty side; book unavailable")
        if max(self.bids) >= min(self.asks):
            raise BookSyncError("crossed/locked reconstructed book")
        return self.state()

    def apply(self, event):
        try:
            return self._apply_validated(event)
        except Exception as exc:
            # Any rejected book event may mean local state missed an update.
            # Fail closed until a fresh valid snapshot is accepted.
            self.synced = False
            if isinstance(exc, BookSyncError):
                raise
            raise BookSyncError("malformed event; resnapshot required") from exc

    def state(self):
        if not self.synced:
            raise BookSyncError("book is not synchronized")
        return BookState(self.ts, self.cts, self.u, self.seq,
                         tuple(sorted(self.bids.items(), reverse=True)),
                         tuple(sorted(self.asks.items())))

def validate_full_depth_continuity(previous_u, current_u, previous_seq, current_seq):
    """Full-depth protocol only; REST snapshot/buffer bootstrap is separate."""
    if current_u == 1:
        raise BookSyncError("full-depth reset: REST snapshot bootstrap required")
    if current_u != previous_u + 1:
        raise BookSyncError("full-depth update-ID gap")
    if current_seq < previous_seq:
        raise BookSyncError("full-depth cross-sequence regressed")
    return True
