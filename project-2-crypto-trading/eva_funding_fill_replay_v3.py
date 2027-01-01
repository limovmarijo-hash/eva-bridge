"""Exact Decimal, instrument-lot-aware linear-perpetual funding replay v3.

Quantities are expressed in contracts. InstrumentSpecV3 binds each venue and
symbol to its contract lot step and base-asset multiplier. This module handles
position/funding arithmetic only; it does not simulate orders or fills.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, MAX_EMAX, MIN_EMIN, localcontext
from typing import Iterable


def _decimal(value, name: str) -> Decimal:
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError(f"{name} must be Decimal or decimal string; float/bool rejected")
    try:
        result = value if isinstance(value, Decimal) else Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{name} must be a valid decimal") from None
    if not result.is_finite():
        raise ValueError(f"{name} must be finite")
    return result


def _positive(value, name: str) -> Decimal:
    result = _decimal(value, name)
    if result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


def _exact_precision(left: Decimal, right: Decimal) -> int:
    """Precision sufficient for an exact finite Decimal addition."""
    min_exponent = min(left.as_tuple().exponent, right.as_tuple().exponent)
    max_adjusted = max(left.adjusted(), right.adjusted())
    return max(1, max_adjusted - min_exponent + 2)


def _add_exact(left: Decimal, right: Decimal) -> Decimal:
    """Add without rounding or changing the caller's Decimal context."""
    with localcontext() as context:
        context.prec = _exact_precision(left, right)
        context.Emax = MAX_EMAX
        context.Emin = MIN_EMIN
        return left + right


def _multiply_exact(left: Decimal, right: Decimal) -> Decimal:
    """Multiply finite Decimals exactly without changing the caller's context."""
    with localcontext() as context:
        context.prec = max(1, len(left.as_tuple().digits) + len(right.as_tuple().digits))
        context.Emax = MAX_EMAX
        context.Emin = MIN_EMIN
        return left * right


def _is_multiple_of_step(quantity: Decimal, step: Decimal) -> bool:
    """Check lot divisibility with integer ratios, independent of Decimal precision."""
    q_num, q_den = quantity.as_integer_ratio()
    s_num, s_den = step.as_integer_ratio()
    return (q_num * s_den) % (q_den * s_num) == 0


def _aligned(quantity: Decimal, step: Decimal, name: str) -> None:
    if not _is_multiple_of_step(quantity, step):
        raise ValueError(f"{name} is not aligned to instrument quantity step")


def _identity(venue, symbol, name: str) -> tuple[str, str]:
    if not isinstance(venue, str) or not venue.strip():
        raise ValueError(f"{name} venue is required")
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError(f"{name} symbol is required")
    return venue.strip().upper(), symbol.strip().upper()


def _timestamp(value, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")


@dataclass(frozen=True)
class InstrumentSpecV3:
    venue: str
    symbol: str
    quantity_step_contracts: Decimal | str
    contract_multiplier_base: Decimal | str


@dataclass(frozen=True)
class InitialPositionV3:
    venue: str
    symbol: str
    signed_quantity_contracts: Decimal | str


@dataclass(frozen=True)
class FillEventV3:
    venue: str
    symbol: str
    event_ms: int
    sequence: int
    signed_delta_contracts: Decimal | str
    reduce_only: bool = False


@dataclass(frozen=True)
class SettlementEventV3:
    venue: str
    symbol: str
    settlement_ms: int
    funding_rate: Decimal | str
    mark_price: Decimal | str


def replay_funding_positions_v3(
    instrument_specs: Iterable[InstrumentSpecV3],
    initial_positions: Iterable[InitialPositionV3],
    fills: Iterable[FillEventV3],
    settlements: Iterable[SettlementEventV3],
) -> list[dict]:
    specs = {}
    for spec in instrument_specs:
        if not isinstance(spec, InstrumentSpecV3):
            raise ValueError("invalid instrument specification")
        key = _identity(spec.venue, spec.symbol, "instrument")
        if key in specs:
            raise ValueError("duplicate instrument specification")
        step = _positive(spec.quantity_step_contracts, "quantity step")
        multiplier = _positive(spec.contract_multiplier_base, "contract multiplier")
        specs[key] = (step, multiplier)

    initial = {}
    for position in initial_positions:
        if not isinstance(position, InitialPositionV3):
            raise ValueError("invalid initial position")
        key = _identity(position.venue, position.symbol, "initial position")
        if key not in specs:
            raise ValueError("missing instrument specification")
        if key in initial:
            raise ValueError("duplicate initial position")
        quantity = _decimal(position.signed_quantity_contracts, "initial quantity")
        _aligned(quantity, specs[key][0], "initial quantity")
        initial[key] = quantity

    grouped = {}
    seen_sequences = set()
    for fill in fills:
        if not isinstance(fill, FillEventV3):
            raise ValueError("invalid fill")
        key = _identity(fill.venue, fill.symbol, "fill")
        if key not in specs:
            raise ValueError("missing instrument specification")
        _timestamp(fill.event_ms, "fill timestamp")
        if isinstance(fill.sequence, bool) or not isinstance(fill.sequence, int) or fill.sequence < 0:
            raise ValueError("invalid fill sequence")
        delta = _decimal(fill.signed_delta_contracts, "fill delta")
        if delta == 0:
            raise ValueError("zero-size fill")
        _aligned(delta, specs[key][0], "fill delta")
        if not isinstance(fill.reduce_only, bool):
            raise ValueError("reduce_only must be boolean")
        sequence_key = (key, fill.event_ms, fill.sequence)
        if sequence_key in seen_sequences:
            raise ValueError("duplicate fill sequence at timestamp")
        seen_sequences.add(sequence_key)
        grouped.setdefault(key, []).append((fill, delta))

    for key, instrument_fills in grouped.items():
        if key not in initial:
            raise ValueError("missing explicit initial position")
        instrument_fills.sort(key=lambda item: (item[0].event_ms, item[0].sequence))

    seen_settlements = set()
    rows = []
    for settlement in settlements:
        if not isinstance(settlement, SettlementEventV3):
            raise ValueError("invalid settlement")
        key = _identity(settlement.venue, settlement.symbol, "settlement")
        if key not in specs:
            raise ValueError("missing instrument specification")
        if key not in initial:
            raise ValueError("missing explicit initial position")
        _timestamp(settlement.settlement_ms, "settlement timestamp")
        funding_rate = _decimal(settlement.funding_rate, "funding rate")
        mark_price = _positive(settlement.mark_price, "mark price")
        settlement_key = (key, settlement.settlement_ms)
        if settlement_key in seen_settlements:
            raise ValueError("duplicate settlement")
        seen_settlements.add(settlement_key)

        step, multiplier = specs[key]
        quantity = initial[key]
        applied = 0
        for fill, delta in grouped.get(key, []):
            if fill.event_ms == settlement.settlement_ms:
                raise ValueError("fill timestamp equals settlement; ordering ambiguous")
            if fill.event_ms > settlement.settlement_ms:
                break
            if fill.reduce_only and (
                quantity == 0
                or quantity.is_signed() == delta.is_signed()
                or delta.copy_abs() > quantity.copy_abs()
            ):
                raise ValueError("reduce-only fill would increase or reverse position")
            quantity = _add_exact(quantity, delta)
            _aligned(quantity, step, "resulting position")
            applied += 1

        base_quantity = _multiply_exact(quantity, multiplier)
        cashflow = _multiply_exact(
            _multiply_exact(base_quantity, mark_price), funding_rate
        ).copy_negate()
        rows.append({
            "venue": key[0],
            "symbol": key[1],
            "settlement_ms": settlement.settlement_ms,
            "signed_quantity_contracts": quantity,
            "signed_quantity_base": base_quantity,
            "applied_fill_count": applied,
            "mark_price": mark_price,
            "funding_rate": funding_rate,
            "cashflow_usd": cashflow,
        })
    return sorted(rows, key=lambda row: (row["settlement_ms"], row["venue"], row["symbol"]))
