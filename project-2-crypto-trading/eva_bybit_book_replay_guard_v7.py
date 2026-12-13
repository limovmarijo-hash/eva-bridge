#!/usr/bin/env python3
"""Identity-bound Bybit STANDARD order-book guard. PAPER research only.

Requires v6 and therefore preserves its duplicate-level rejection. One instance
must represent exactly one category-independent standard topic/depth/symbol.
"""
from eva_bybit_book_replay_guard_v6 import BybitStandardBook as _V6Book, BookSyncError

class BybitIdentityBoundBook(_V6Book):
    def __init__(self, symbol: str, depth: int = 50, max_levels: int = 50):
        if not isinstance(symbol, str) or not symbol or symbol != symbol.upper():
            raise ValueError("symbol must be a non-empty uppercase string")
        if isinstance(depth, bool) or not isinstance(depth, int) or depth not in (1, 50, 200, 1000):
            raise ValueError("unsupported standard order-book depth")
        if max_levels < 1 or max_levels > depth:
            raise ValueError("max_levels must be between 1 and subscribed depth")
        super().__init__(max_levels=max_levels)
        self.symbol = symbol
        self.depth = depth
        self.topic = f"orderbook.{depth}.{symbol}"

    def apply(self, event):
        try:
            if not isinstance(event, dict):
                raise BookSyncError("event must be an object")
            data = event.get("data", event)
            if not isinstance(data, dict):
                raise BookSyncError("event data must be an object")
            if event.get("topic") != self.topic:
                raise BookSyncError("missing or mismatched order-book topic")
            if data.get("s") != self.symbol:
                raise BookSyncError("missing or mismatched order-book symbol")
            return super().apply(event)
        except Exception as exc:
            self.synced = False
            if isinstance(exc, BookSyncError):
                raise
            raise BookSyncError("identity validation failed; resnapshot required") from exc
