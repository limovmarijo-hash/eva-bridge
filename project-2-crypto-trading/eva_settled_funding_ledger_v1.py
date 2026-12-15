#!/usr/bin/env python3
"""Per-leg settled funding cashflows for PAPER basis/carry research.

This deliberately does NOT subtract quoted APRs or assume synchronized
settlement intervals. Each venue's actual settled event is booked separately.
position_sign: +1 long, -1 short. Positive funding means longs pay shorts.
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
    interval_hours: int

def cashflow_usd(notional_usd: float, position_sign: int, funding_rate: float) -> float:
    if not isinstance(notional_usd, (int, float)) or isinstance(notional_usd, bool) or not math.isfinite(notional_usd) or notional_usd <= 0:
        raise ValueError("notional_usd must be finite and positive")
    if position_sign not in (-1, 1) or isinstance(position_sign, bool):
        raise ValueError("position_sign must be -1 (short) or +1 (long)")
    if not isinstance(funding_rate, (int, float)) or isinstance(funding_rate, bool) or not math.isfinite(funding_rate):
        raise ValueError("funding_rate must be finite numeric")
    return -position_sign * notional_usd * funding_rate

def ledger(notional_by_venue: dict, positions: dict, events: list, symbols=("BTCUSDT", "SOLUSDT")):
    """Return chronological (settlement_ms, venue, symbol, cashflow_usd) rows.

    Events remain separate across venues and settlement times. No interpolation,
    annualization, or synthetic matching of unequal funding intervals occurs.
    """
    if not isinstance(notional_by_venue, dict) or not isinstance(positions, dict):
        raise ValueError("venue maps required")
    seen=set()
    rows=[]
    for e in events:
        if not isinstance(e, FundingEvent):
            raise ValueError("events must be FundingEvent instances")
        if e.venue not in notional_by_venue or e.venue not in positions:
            raise ValueError("unknown venue")
        if e.symbol not in symbols:
            raise ValueError("unsupported symbol")
        if isinstance(e.settlement_ms, bool) or not isinstance(e.settlement_ms, int) or e.settlement_ms <= 0:
            raise ValueError("invalid settlement timestamp")
        if isinstance(e.interval_hours, bool) or not isinstance(e.interval_hours, int) or e.interval_hours <= 0:
            raise ValueError("invalid funding interval")
        if not isinstance(e.mark_price, (int, float)) or isinstance(e.mark_price, bool) or not math.isfinite(e.mark_price) or e.mark_price <= 0:
            raise ValueError("invalid settlement mark price")
        key=(e.venue,e.symbol,e.settlement_ms)
        if key in seen:
            raise ValueError("duplicate venue/symbol settlement")
        seen.add(key)
        amount=cashflow_usd(notional_by_venue[e.venue], positions[e.venue], e.funding_rate)
        rows.append((e.settlement_ms,e.venue,e.symbol,amount))
    return sorted(rows, key=lambda x:(x[0],x[1],x[2]))

def net_after_execution_costs(rows, execution_costs_usd):
    if not isinstance(execution_costs_usd,(int,float)) or isinstance(execution_costs_usd,bool) or not math.isfinite(execution_costs_usd) or execution_costs_usd < 0:
        raise ValueError("execution costs must be finite and non-negative")
    return sum(row[3] for row in rows)-execution_costs_usd
