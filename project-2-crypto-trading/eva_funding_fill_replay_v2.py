"""Exact Decimal, instrument-lot-aware linear-perpetual funding replay.

This is an isolated PAPER-only successor to v1. Quantities are expressed in
contracts; InstrumentSpec binds the venue/symbol lot step and base-asset
multiplier. No exchange orders, API access, or execution simulation occur.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable


def _decimal(value, name: str) -> Decimal:
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, str) or type(value) is int:
        try:
            result = Decimal(value)
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError(f"{name} must be finite Decimal input") from None
    else:
        raise ValueError(f"{name} must be Decimal, string, or integer; floats are rejected")
    if not result.is_finite():
        raise ValueError(f"{name} must be finite")
    return result


def _positive(value, name: str) -> Decimal:
    result = _decimal(value, name)
    if result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


def _aligned(quantity: Decimal, step: Decimal, name: str) -> None:
    if quantity % step != 0:
        raise ValueError(f"{name} is not aligned to instrument quantity step")


def _identity(venue, symbol, name: str) -> tuple[str, str]:
    if not isinstance(venue, str) or not venue.strip():
        raise ValueError(f"{name} venue is required")
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError(f"{name} symbol is required")
    return venue.strip().upper(), symbol.strip().upper()


@dataclass(frozen=True)
class InstrumentSpec:
    venue: str
    symbol: str
    quantity_step_contracts: Decimal
    contract_multiplier_base: Decimal


@dataclass(frozen=True)
class InitialPosition:
    venue: str
    symbol: str
    signed_quantity_contracts: Decimal


@dataclass(frozen=True)
class FillEvent:
    venue: str
    symbol: str
    event_ms: int
    sequence: int
    signed_delta_contracts: Decimal
    reduce_only: bool = False


@dataclass(frozen=True)
class SettlementEvent:
    venue: str
    symbol: str
    settlement_ms: int
    funding_rate: Decimal
    mark_price: Decimal


def replay_funding_positions_v2(
    instrument_specs: Iterable[InstrumentSpec],
    initial_positions: Iterable[InitialPosition],
    fills: Iterable[FillEvent],
    settlements: Iterable[SettlementEvent],
) -> list[dict]:
    """Replay exact signed contract quantities at funding settlement times."""
    specs = {}
    for spec in instrument_specs:
        if not isinstance(spec, InstrumentSpec):
            raise ValueError("invalid instrument specification")
        key = _identity(spec.venue, spec.symbol, "instrument")
        if key in specs:
            raise ValueError("duplicate instrument specification")
        step = _positive(spec.quantity_step_contracts, "quantity step")
        multiplier = _positive(spec.contract_multiplier_base, "contract multiplier")
        specs[key] = (step, multiplier)

    initial = {}
    for position in initial_positions:
        if not isinstance(position, InitialPosition):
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
        if not isinstance(fill, FillEvent):
            raise ValueError("invalid fill")
        key = _identity(fill.venue, fill.symbol, "fill")
        if key not in specs:
            raise ValueError("missing instrument specification")
        if isinstance(fill.event_ms, bool) or not isinstance(fill.event_ms, int) or fill.event_ms <= 0:
            raise ValueError("invalid fill timestamp")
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

    for key in grouped:
        grouped[key].sort(key=lambda item: (item[0].event_ms, item[0].sequence))

    seen_settlements = set()
    rows = []
    for settlement in settlements:
        if not isinstance(settlement, SettlementEvent):
            raise ValueError("invalid settlement")
        key = _identity(settlement.venue, settlement.symbol, "settlement")
        if key not in specs:
            raise ValueError("missing instrument specification")
        if key not in initial:
            raise ValueError("missing explicit initial position")
        if isinstance(settlement.settlement_ms, bool) or not isinstance(settlement.settlement_ms, int) or settlement.settlement_ms <= 0:
            raise ValueError("invalid settlement timestamp")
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
            if fill.reduce_only:
                if quantity == 0 or quantity * delta >= 0 or abs(delta) > abs(quantity):
                    raise ValueError("reduce-only fill would increase or reverse position")
            quantity += delta
            _aligned(quantity, step, "resulting position")
            applied += 1

        base_quantity = quantity * multiplier
        cashflow = -(base_quantity * mark_price * funding_rate)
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
