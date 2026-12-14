#!/usr/bin/env python3
"""Funding-carry cost gate for two-venue, equal-notional perpetual PAPER studies.

This is an arithmetic guard, not a strategy simulator. Funding is assumed to be
an 8-hour *realized/settled differential* in basis points. Four fills are
assumed: entry and exit on each of two venues. Per-fill execution bps must
include fee plus spread/impact/slippage exactly once.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class CarryGate:
    notional_per_venue: float
    funding_spread_bps_per_8h: float
    cost_bps_per_fill: float
    fills: int = 4

    def validate(self):
        vals=(self.notional_per_venue,self.funding_spread_bps_per_8h,self.cost_bps_per_fill)
        if any(not isinstance(x,(int,float)) or isinstance(x,bool) for x in vals):
            raise ValueError("inputs must be numeric")
        if self.notional_per_venue <= 0 or self.funding_spread_bps_per_8h <= 0:
            raise ValueError("notional and funding spread must be positive")
        if self.cost_bps_per_fill < 0 or self.fills != 4:
            raise ValueError("cost must be non-negative; this model requires four fills")

    @property
    def total_round_trip_cost_usd(self):
        self.validate()
        return self.notional_per_venue * self.fills * self.cost_bps_per_fill / 10_000

    @property
    def funding_usd_per_8h(self):
        self.validate()
        return self.notional_per_venue * self.funding_spread_bps_per_8h / 10_000

    @property
    def break_even_8h_intervals(self):
        self.validate()
        return self.total_round_trip_cost_usd / self.funding_usd_per_8h

    def required_spread_bps(self, holding_intervals):
        self.validate()
        if not isinstance(holding_intervals,int) or isinstance(holding_intervals,bool) or holding_intervals <= 0:
            raise ValueError("holding_intervals must be a positive integer")
        return self.fills * self.cost_bps_per_fill / holding_intervals

    def gross_funding_usd(self, settled_spreads_bps):
        self.validate()
        if not settled_spreads_bps:
            raise ValueError("at least one settled funding spread is required")
        if any(not isinstance(x,(int,float)) or isinstance(x,bool) for x in settled_spreads_bps):
            raise ValueError("settled spreads must be numeric")
        return self.notional_per_venue * sum(settled_spreads_bps) / 10_000

    def net_funding_only_usd(self, settled_spreads_bps):
        return self.gross_funding_usd(settled_spreads_bps) - self.total_round_trip_cost_usd
