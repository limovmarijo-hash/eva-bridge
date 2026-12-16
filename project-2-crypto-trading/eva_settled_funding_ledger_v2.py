#!/usr/bin/env python3
"""Per-settlement funding cashflow ledger for linear USDT perpetual PAPER research.

Each event carries its own contract quantity, side and settlement mark. This
prevents a venue-wide notional from being reused across symbols or settlement
sizes. It computes funding cashflow only; basis PnL, collateral and execution
costs remain separate ledgers.
"""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class FundingEvent:
    venue: str
    symbol: str
    settlement_ms: int
    funding_rate: float
    mark_price: float
    position_sign: int
    quantity_base: float
    interval_hours: int


def _finite_positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")


def funding_cashflow_usd(event: FundingEvent) -> float:
    """Linear-contract cashflow: -side * (base_qty * mark) * funding_rate."""
    if not isinstance(event, FundingEvent):
        raise ValueError("FundingEvent required")
    _finite_positive(event.mark_price, "mark_price")
    _finite_positive(event.quantity_base, "quantity_base")
    if isinstance(event.position_sign, bool) or event.position_sign not in (-1, 1):
        raise ValueError("position_sign must be -1 or +1")
    if isinstance(event.funding_rate, bool) or not isinstance(event.funding_rate, (int, float)) or not math.isfinite(event.funding_rate):
        raise ValueError("funding_rate must be finite numeric")
    return -event.position_sign * event.quantity_base * event.mark_price * event.funding_rate


def build_ledger(events, allowed_symbols=("BTCUSDT", "SOLUSDT")):
    seen = set()
    rows = []
    for event in events:
        if not isinstance(event, FundingEvent):
            raise ValueError("events must contain FundingEvent instances")
        if not isinstance(event.venue, str) or not event.venue.strip():
            raise ValueError("venue required")
        if event.symbol not in allowed_symbols:
            raise ValueError("unsupported symbol")
        if isinstance(event.settlement_ms, bool) or not isinstance(event.settlement_ms, int) or event.settlement_ms <= 0:
            raise ValueError("invalid settlement timestamp")
        if isinstance(event.interval_hours, bool) or not isinstance(event.interval_hours, int) or event.interval_hours <= 0:
            raise ValueError("invalid funding interval")
        key = (event.venue, event.symbol, event.settlement_ms)
        if key in seen:
            raise ValueError("duplicate venue/symbol settlement")
        seen.add(key)
        cashflow = funding_cashflow_usd(event)
        rows.append({"settlement_ms": event.settlement_ms, "venue": event.venue,
                     "symbol": event.symbol, "interval_hours": event.interval_hours,
                     "mark_price": event.mark_price, "quantity_base": event.quantity_base,
                     "position_sign": event.position_sign, "funding_rate": event.funding_rate,
                     "cashflow_usd": cashflow})
    return sorted(rows, key=lambda row: (row["settlement_ms"], row["venue"], row["symbol"]))


def net_funding_after_costs(rows, execution_costs_usd):
    if isinstance(execution_costs_usd, bool) or not isinstance(execution_costs_usd, (int, float)) or not math.isfinite(execution_costs_usd) or execution_costs_usd < 0:
        raise ValueError("execution costs must be finite and non-negative")
    return sum(row["cashflow_usd"] for row in rows) - execution_costs_usd
