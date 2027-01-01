"""Predeclared Decimal book-pressure feature contract for Project 2.

Historical/PAPER-only feature extraction. No strategy, fill or PnL simulation.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from eva_bybit_decimal_book_v1 import DecimalBookSnapshot


LEVELS_USED = 5


def _direction(value: Decimal) -> int:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError("book_pressure_feature_must_be_finite_decimal")
    return 1 if value > 0 else -1 if value < 0 else 0


def compute_book_pressure(snapshot: DecimalBookSnapshot) -> dict[str, Any]:
    """Return the two preregistered signals from one validated five-level state."""
    if not isinstance(snapshot, DecimalBookSnapshot):
        raise ValueError("validated_decimal_book_snapshot_required")
    if len(snapshot.bids) < LEVELS_USED or len(snapshot.asks) < LEVELS_USED:
        raise ValueError("five_valid_levels_required_on_both_sides")

    features = snapshot.features(levels=LEVELS_USED)
    displacement = features["microprice_displacement_bps"]
    depth_imbalance = features["depth_imbalance"]
    if not all(
        isinstance(value, Decimal) and value.is_finite()
        for value in (displacement, depth_imbalance)
    ):
        raise ValueError("book_pressure_feature_must_be_finite_decimal")

    return {
        "levels_used": LEVELS_USED,
        "mid": features["mid"],
        "microprice": features["microprice"],
        "microprice_displacement_bps": displacement,
        "depth_imbalance": depth_imbalance,
        "microprice_direction": _direction(displacement),
        "depth_direction": _direction(depth_imbalance),
    }
