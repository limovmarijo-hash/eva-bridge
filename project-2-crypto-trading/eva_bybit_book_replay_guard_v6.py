#!/usr/bin/env python3
"""Bybit standard-book guard v6: rejects duplicate price keys in a delta side.

PAPER research only. Inherits v5 fail-closed synchronization and bounded-depth
semantics. This is a narrow validation patch, not a certified replay engine.
"""
from eva_bybit_book_replay_guard_v5 import (
    BybitStandardBook as _V5Book,
    BookSyncError,
    BookState,
)


class BybitStandardBook(_V5Book):
    @classmethod
    def _apply_side(cls, book, rows):
        seen = set()
        for row in rows:
            if len(row) < 2:
                raise BookSyncError("delta level must contain price and size")
            price = cls._number(row[0], "delta price")
            size = cls._number(row[1], "delta size")
            if price <= 0 or size < 0:
                raise BookSyncError("invalid delta price/size")
            if price in seen:
                raise BookSyncError("duplicate price key within delta side")
            seen.add(price)
            if size == 0:
                book.pop(price, None)
            else:
                book[price] = size
