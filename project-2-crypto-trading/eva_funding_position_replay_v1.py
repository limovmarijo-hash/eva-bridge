#!/usr/bin/env python3
"""Resolve linear-perpetual PAPER funding cashflows from timestamped position states.

Position updates are signed base-quantity snapshots: positive=long, negative=short.
The resolver refuses ambiguous same-timestamp updates and stale/missing state.
It does not estimate execution, basis PnL, settlement-mark provenance or fees.
"""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class PositionState:
    venue: str
    symbol: str
    effective_ms: int
    signed_quantity_base: float

@dataclass(frozen=True)
class FundingSettlement:
    venue: str
    symbol: str
    settlement_ms: int
    funding_rate: float
    mark_price: float
    interval_hours: int

def _finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite numeric")

def resolve_funding_cashflows(settlements, position_states, max_state_age_ms=300_000):
    if isinstance(max_state_age_ms, bool) or not isinstance(max_state_age_ms, int) or max_state_age_ms < 0:
        raise ValueError("max_state_age_ms must be a non-negative integer")
    states = {}
    for p in position_states:
        if not isinstance(p, PositionState) or not isinstance(p.venue, str) or not p.venue.strip() or p.symbol not in ("BTCUSDT", "SOLUSDT"):
            raise ValueError("invalid position state")
        if isinstance(p.effective_ms, bool) or not isinstance(p.effective_ms, int) or p.effective_ms <= 0:
            raise ValueError("invalid position timestamp")
        _finite(p.signed_quantity_base, "signed_quantity_base")
        states.setdefault((p.venue, p.symbol), []).append(p)
    for key in states:
        states[key].sort(key=lambda x: x.effective_ms)
        times = [x.effective_ms for x in states[key]]
        if len(times) != len(set(times)):
            raise ValueError("duplicate position-state timestamp")
    seen, out = set(), []
    for s in settlements:
        if not isinstance(s, FundingSettlement) or not isinstance(s.venue, str) or not s.venue.strip() or s.symbol not in ("BTCUSDT", "SOLUSDT"):
            raise ValueError("invalid settlement")
        if isinstance(s.settlement_ms, bool) or not isinstance(s.settlement_ms, int) or s.settlement_ms <= 0:
            raise ValueError("invalid settlement timestamp")
        if isinstance(s.interval_hours, bool) or not isinstance(s.interval_hours, int) or s.interval_hours <= 0:
            raise ValueError("invalid interval_hours")
        _finite(s.funding_rate, "funding_rate")
        _finite(s.mark_price, "mark_price")
        if s.mark_price <= 0:
            raise ValueError("mark_price must be positive")
        k = (s.venue, s.symbol, s.settlement_ms)
        if k in seen:
            raise ValueError("duplicate settlement")
        seen.add(k)
        prior = [p for p in states.get((s.venue, s.symbol), []) if p.effective_ms < s.settlement_ms]
        if not prior:
            raise ValueError("no strictly prior position state")
        p = prior[-1]
        age = s.settlement_ms - p.effective_ms
        if age > max_state_age_ms:
            raise ValueError("position state too stale")
        cashflow = -p.signed_quantity_base * s.mark_price * s.funding_rate
        out.append({"venue": s.venue, "symbol": s.symbol, "settlement_ms": s.settlement_ms,
                    "position_state_ms": p.effective_ms, "position_state_age_ms": age,
                    "signed_quantity_base": p.signed_quantity_base, "mark_price": s.mark_price,
                    "funding_rate": s.funding_rate, "interval_hours": s.interval_hours,
                    "cashflow_usd": cashflow})
    return sorted(out, key=lambda r: (r["settlement_ms"], r["venue"], r["symbol"]))
