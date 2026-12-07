#!/usr/bin/env python3
"""Bybit standard public order-book snapshot/delta guard. PAPER research only.

This implementation intentionally does NOT infer a lost packet from a jump in
`u` on the standard snapshot/delta channel: Bybit's standard channel docs do
not specify the full-depth channel's consecutive-u contract. Full-depth delta-
only synchronization is a separate protocol and is not implemented here.
"""
from dataclasses import dataclass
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
        if max_levels < 1:
            raise ValueError('max_levels must be positive')
        self.max_levels = max_levels
        self.bids: Dict[float, float] = {}
        self.asks: Dict[float, float] = {}
        self.u: Optional[int] = None
        self.seq: Optional[int] = None
        self.ts: Optional[int] = None
        self.cts: Optional[int] = None
        self.synced = False

    @staticmethod
    def _levels(rows):
        out = {}
        for p, q, *_ in rows:
            p, q = float(p), float(q)
            if p <= 0 or q < 0:
                raise BookSyncError('invalid price/size')
            if q > 0:
                out[p] = q
        return out

    def _trim(self):
        self.bids = dict(sorted(self.bids.items(), reverse=True)[:self.max_levels])
        self.asks = dict(sorted(self.asks.items())[:self.max_levels])

    @staticmethod
    def _apply_side(book, rows):
        for p, q, *_ in rows:
            p, q = float(p), float(q)
            if p <= 0 or q < 0:
                raise BookSyncError('invalid delta price/size')
            if q == 0:
                book.pop(p, None)
            else:
                book[p] = q

    def apply(self, event: dict) -> BookState:
        typ = str(event['type']).lower()
        data = event.get('data', event)
        ts = int(event.get('ts', data.get('ts', 0)))
        cts = int(event.get('cts', data.get('cts', ts)))
        u, seq = int(data['u']), int(data['seq'])
        if ts <= 0 or cts <= 0 or u < 1 or seq < 0:
            raise BookSyncError('invalid timestamp or sequence metadata')

        if typ == 'snapshot' or u == 1:
            self.bids = self._levels(data.get('b', []))
            self.asks = self._levels(data.get('a', []))
            self.u, self.seq, self.ts, self.cts = u, seq, ts, cts
            self.synced = True
        elif typ == 'delta':
            if not self.synced:
                raise BookSyncError('delta before valid snapshot')
            if u <= self.u:
                raise BookSyncError('stale/duplicate update ID; quarantine and verify stream ordering')
            if seq < self.seq:
                self.synced = False
                raise BookSyncError('cross-sequence regressed; resnapshot required')
            if ts < self.ts or cts < self.cts:
                self.synced = False
                raise BookSyncError('system or matching-engine timestamp regressed; resnapshot required')
            self._apply_side(self.bids, data.get('b', []))
            self._apply_side(self.asks, data.get('a', []))
            self.u, self.seq, self.ts, self.cts = u, seq, ts, cts
            self._trim()
        else:
            raise BookSyncError(f'unknown event type: {typ}')

        if not self.bids or not self.asks:
            self.synced = False
            raise BookSyncError('empty side; book unavailable')
        bid, ask = max(self.bids), min(self.asks)
        if bid >= ask:
            self.synced = False
            raise BookSyncError('crossed/locked reconstructed book')
        return self.state()

    def state(self):
        if not self.synced:
            raise BookSyncError('book is not synchronized')
        return BookState(self.ts, self.cts, self.u, self.seq,
                         tuple(sorted(self.bids.items(), reverse=True)),
                         tuple(sorted(self.asks.items())))


def validate_full_depth_continuity(previous_u: int, current_u: int, previous_seq: int, current_seq: int):
    """Full-depth delta-only contract check; caller must separately bootstrap/match REST snapshot."""
    if current_u == 1:
        raise BookSyncError('full-depth reset: REST snapshot bootstrap required')
    if current_u != previous_u + 1:
        raise BookSyncError('full-depth update-ID gap: restart buffered snapshot reconciliation')
    if current_seq < previous_seq:
        raise BookSyncError('full-depth cross-sequence regressed: discard delta')
    return True
