#!/usr/bin/env python3
"""Event-sourced linear-perpetual PAPER position replay for funding settlements.

Fill deltas are signed base quantity (+ buy, - sell). Initial positions must be
explicitly supplied per venue/symbol. Fills at the exact settlement millisecond
are rejected as ambiguous; venue sequence IDs do not necessarily share a clock
or ordering domain with funding settlement events.
"""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class InitialPosition:
    venue: str
    symbol: str
    signed_quantity_base: float

@dataclass(frozen=True)
class FillEvent:
    venue: str
    symbol: str
    event_ms: int
    sequence: int
    signed_delta_base: float
    reduce_only: bool = False

@dataclass(frozen=True)
class SettlementEvent:
    venue: str
    symbol: str
    settlement_ms: int
    funding_rate: float
    mark_price: float

def _finite(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{name} must be finite numeric")

def replay_funding_positions(initial_positions, fills, settlements):
    initial = {}
    for p in initial_positions:
        if not isinstance(p, InitialPosition) or not p.venue or not p.symbol:
            raise ValueError("invalid initial position")
        _finite(p.signed_quantity_base, "initial signed quantity")
        key = (p.venue, p.symbol)
        if key in initial:
            raise ValueError("duplicate initial position")
        initial[key] = float(p.signed_quantity_base)

    grouped = {}
    seen_seq = set()
    for f in fills:
        if not isinstance(f, FillEvent) or not f.venue or not f.symbol:
            raise ValueError("invalid fill")
        if isinstance(f.event_ms, bool) or not isinstance(f.event_ms, int) or f.event_ms <= 0:
            raise ValueError("invalid fill timestamp")
        if isinstance(f.sequence, bool) or not isinstance(f.sequence, int) or f.sequence < 0:
            raise ValueError("invalid fill sequence")
        _finite(f.signed_delta_base, "fill delta")
        if f.signed_delta_base == 0:
            raise ValueError("zero-size fill")
        if not isinstance(f.reduce_only, bool):
            raise ValueError("reduce_only must be boolean")
        key = (f.venue, f.symbol)
        sk = (key, f.event_ms, f.sequence)
        if sk in seen_seq:
            raise ValueError("duplicate fill sequence at timestamp")
        seen_seq.add(sk)
        grouped.setdefault(key, []).append(f)

    for key in grouped:
        grouped[key].sort(key=lambda f: (f.event_ms, f.sequence))

    seen_settlements = set()
    rows = []
    for s in settlements:
        if not isinstance(s, SettlementEvent) or not s.venue or not s.symbol:
            raise ValueError("invalid settlement")
        if isinstance(s.settlement_ms, bool) or not isinstance(s.settlement_ms, int) or s.settlement_ms <= 0:
            raise ValueError("invalid settlement timestamp")
        _finite(s.funding_rate, "funding rate")
        _finite(s.mark_price, "mark price")
        if s.mark_price <= 0:
            raise ValueError("mark price must be positive")
        key = (s.venue, s.symbol)
        sk = (s.venue, s.symbol, s.settlement_ms)
        if sk in seen_settlements:
            raise ValueError("duplicate settlement")
        seen_settlements.add(sk)
        if key not in initial:
            raise ValueError("missing explicit initial position")
        qty = initial[key]
        applied = 0
        for f in grouped.get(key, []):
            if f.event_ms == s.settlement_ms:
                raise ValueError("fill timestamp equals settlement; ordering ambiguous")
            if f.event_ms > s.settlement_ms:
                break
            if f.reduce_only:
                if qty == 0 or qty * f.signed_delta_base >= 0 or abs(f.signed_delta_base) > abs(qty) + 1e-12:
                    raise ValueError("reduce-only fill would increase or reverse position")
            qty += f.signed_delta_base
            if abs(qty) < 1e-12:
                qty = 0.0
            applied += 1
        rows.append({
            "venue": s.venue, "symbol": s.symbol, "settlement_ms": s.settlement_ms,
            "signed_quantity_base": qty, "applied_fill_count": applied,
            "mark_price": s.mark_price, "funding_rate": s.funding_rate,
            "cashflow_usd": -qty * s.mark_price * s.funding_rate,
        })
    return sorted(rows, key=lambda r: (r["settlement_ms"], r["venue"], r["symbol"]))
