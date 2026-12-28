#!/usr/bin/env python3
"""Decimal, instrument-lot-aware funding position replay (linear contracts).

Inputs should be Decimal or decimal strings from source data. Floats are rejected
so binary rounding cannot silently erase residual exposure. This module handles
position/funding arithmetic only; it does not prove fill completeness or venue
settlement ordering.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from typing import Iterable

@dataclass(frozen=True)
class InstrumentSpec:
    venue: str
    symbol: str
    quantity_step: Decimal | str

@dataclass(frozen=True)
class InitialPosition:
    venue: str
    symbol: str
    signed_quantity_base: Decimal | str

@dataclass(frozen=True)
class FillEvent:
    venue: str
    symbol: str
    event_ms: int
    sequence: int
    signed_delta_base: Decimal | str
    reduce_only: bool = False

@dataclass(frozen=True)
class SettlementEvent:
    venue: str
    symbol: str
    settlement_ms: int
    funding_rate: Decimal | str
    mark_price: Decimal | str

def _decimal(value, name: str) -> Decimal:
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError(f"{name} must be Decimal or decimal string; float/bool rejected")
    try:
        out = value if isinstance(value, Decimal) else Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{name} must be a valid decimal") from None
    if not out.is_finite():
        raise ValueError(f"{name} must be finite")
    return out

def _exact_precision(left: Decimal, right: Decimal) -> int:
    """Precision sufficient for an exact finite Decimal addition."""
    min_exponent = min(left.as_tuple().exponent, right.as_tuple().exponent)
    max_adjusted = max(left.adjusted(), right.adjusted())
    return max(1, max_adjusted - min_exponent + 2)


def _add_exact(left: Decimal, right: Decimal) -> Decimal:
    """Add without rounding or changing the caller's Decimal context."""
    with localcontext() as context:
        context.prec = _exact_precision(left, right)
        return left + right


def _multiply_exact(left: Decimal, right: Decimal) -> Decimal:
    """Multiply finite Decimals exactly without changing the caller's context."""
    with localcontext() as context:
        context.prec = max(1, len(left.as_tuple().digits) + len(right.as_tuple().digits))
        return left * right


def _is_multiple_of_step(quantity: Decimal, step: Decimal) -> bool:
    """Check lot divisibility with integer ratios, independent of Decimal precision."""
    q_num, q_den = quantity.as_integer_ratio()
    s_num, s_den = step.as_integer_ratio()
    return (q_num * s_den) % (q_den * s_num) == 0


def _timestamp(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")

def replay_funding_positions(instrument_specs: Iterable[InstrumentSpec],
                             initial_positions: Iterable[InitialPosition],
                             fills: Iterable[FillEvent],
                             settlements: Iterable[SettlementEvent]):
    specs = {}
    for spec in instrument_specs:
        if not isinstance(spec, InstrumentSpec) or not spec.venue or not spec.symbol:
            raise ValueError("invalid instrument spec")
        key = (spec.venue, spec.symbol)
        if key in specs:
            raise ValueError("duplicate instrument spec")
        step = _decimal(spec.quantity_step, "quantity_step")
        if step <= 0:
            raise ValueError("quantity_step must be positive")
        specs[key] = step

    def checked_qty(value, key, name):
        if key not in specs:
            raise ValueError(f"missing instrument spec for {key}")
        qty = _decimal(value, name)
        if not _is_multiple_of_step(qty, specs[key]):
            raise ValueError(f"{name} is not a multiple of instrument quantity_step")
        return qty

    initial = {}
    for p in initial_positions:
        if not isinstance(p, InitialPosition) or not p.venue or not p.symbol:
            raise ValueError("invalid initial position")
        key = (p.venue, p.symbol)
        if key in initial:
            raise ValueError("duplicate initial position")
        initial[key] = checked_qty(p.signed_quantity_base, key, "initial quantity")

    grouped, seen_seq = {}, set()
    for f in fills:
        if not isinstance(f, FillEvent) or not f.venue or not f.symbol:
            raise ValueError("invalid fill")
        _timestamp(f.event_ms, "fill timestamp")
        if isinstance(f.sequence, bool) or not isinstance(f.sequence, int) or f.sequence < 0:
            raise ValueError("invalid fill sequence")
        if not isinstance(f.reduce_only, bool):
            raise ValueError("reduce_only must be boolean")
        key = (f.venue, f.symbol)
        delta = checked_qty(f.signed_delta_base, key, "fill delta")
        if delta == 0:
            raise ValueError("zero-size fill")
        sk = (key, f.event_ms, f.sequence)
        if sk in seen_seq:
            raise ValueError("duplicate fill sequence at timestamp")
        seen_seq.add(sk)
        grouped.setdefault(key, []).append((f, delta))
    for key in grouped:
        grouped[key].sort(key=lambda pair: (pair[0].event_ms, pair[0].sequence))

    seen_settlements, rows = set(), []
    for s in settlements:
        if not isinstance(s, SettlementEvent) or not s.venue or not s.symbol:
            raise ValueError("invalid settlement")
        _timestamp(s.settlement_ms, "settlement timestamp")
        key = (s.venue, s.symbol)
        rate = _decimal(s.funding_rate, "funding_rate")
        mark = _decimal(s.mark_price, "mark_price")
        if mark <= 0:
            raise ValueError("mark_price must be positive")
        sk = (s.venue, s.symbol, s.settlement_ms)
        if sk in seen_settlements:
            raise ValueError("duplicate settlement")
        seen_settlements.add(sk)
        if key not in initial:
            raise ValueError("missing explicit initial position")
        qty, applied = initial[key], 0
        for f, delta in grouped.get(key, []):
            if f.event_ms == s.settlement_ms:
                raise ValueError("fill timestamp equals settlement; ordering ambiguous")
            if f.event_ms > s.settlement_ms:
                break
            if f.reduce_only and (qty == 0 or qty.is_signed() == delta.is_signed() or delta.copy_abs() > qty.copy_abs()):
                raise ValueError("reduce-only fill would increase or reverse position")
            qty = _add_exact(qty, delta)
            applied += 1
        cashflow = _multiply_exact(_multiply_exact(qty, mark), rate).copy_negate()
        rows.append({"venue": s.venue, "symbol": s.symbol,
                     "settlement_ms": s.settlement_ms,
                     "signed_quantity_base": qty,
                     "applied_fill_count": applied,
                     "mark_price": mark, "funding_rate": rate,
                     "cashflow_usd": cashflow})
    return sorted(rows, key=lambda r: (r["settlement_ms"], r["venue"], r["symbol"]))
