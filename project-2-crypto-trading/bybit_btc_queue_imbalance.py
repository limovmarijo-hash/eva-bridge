"""Pure statistical layer for the pre-registered Bybit top-of-book QI study.

Historical/PAPER-only. This module does not download data, place orders, or
reconstruct books; it consumes validated sample rows from a separate replay
stage so the statistical contract can be tested independently.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable


HORIZONS = ("1s", "5s", "30s")
PRIMARY_HORIZON = "1s"
HIGH_QI = 0.5
LOW_QI = -0.5
MIN_TOTAL_SAMPLES = 10_000
MIN_GROUP_SAMPLES = 1_000
BOOTSTRAP_REPLICATES = 10_000
BOOTSTRAP_SEED = 20270101


def _positive_decimal(value: Any, field: str) -> Decimal:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{field}_must_be_finite_positive") from exc
    if not number.is_finite() or number <= 0:
        raise ValueError(f"{field}_must_be_finite_positive")
    return number


def queue_imbalance(best_bid_size: Any, best_ask_size: Any) -> float:
    """Return (bid size - ask size) / (bid size + ask size)."""
    bid = _positive_decimal(best_bid_size, "best_bid_size")
    ask = _positive_decimal(best_ask_size, "best_ask_size")
    return float((bid - ask) / (bid + ask))


def forward_mid_return_bps(entry_mid: Any, exit_mid: Any) -> float:
    """Return the simple forward mid-price return in basis points."""
    entry = _positive_decimal(entry_mid, "entry_mid")
    exit_price = _positive_decimal(exit_mid, "exit_mid")
    return float((exit_price / entry - Decimal(1)) * Decimal(10_000))


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field}_must_be_finite_number")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{field}_must_be_finite_number") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field}_must_be_finite_number")
    return number


def _percentile(sorted_values: list[float], probability: float) -> float:
    if not sorted_values:
        raise ValueError("bootstrap_distribution_empty")
    position = (len(sorted_values) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return sorted_values[lower]
    weight = position - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def summarize_queue_imbalance_samples(
    samples: Iterable[dict[str, Any]],
    *,
    min_total_samples: int = MIN_TOTAL_SAMPLES,
    min_group_samples: int = MIN_GROUP_SAMPLES,
    bootstrap_replicates: int = BOOTSTRAP_REPLICATES,
    random_seed: int = BOOTSTRAP_SEED,
) -> dict[str, Any]:
    """Summarize fixed sample rows and paired 10-minute block-bootstrap contrast.

    Each row requires block_10m, qi, and return_{1s,5s,30s}_bps. The caller is
    responsible for causal book reconstruction and the pre-registered sample
    freshness/integrity gates. This function never tunes thresholds.
    """
    if type(min_total_samples) is not int or min_total_samples < 1:
        raise ValueError("min_total_samples_invalid")
    if type(min_group_samples) is not int or min_group_samples < 1:
        raise ValueError("min_group_samples_invalid")
    if type(bootstrap_replicates) is not int or bootstrap_replicates < 1:
        raise ValueError("bootstrap_replicates_invalid")
    if type(random_seed) is not int:
        raise ValueError("random_seed_invalid")

    blocks: dict[str, dict[str, dict[str, Any]]] = defaultdict(
        lambda: {
            "high": {"count": 0, "sums": {h: 0.0 for h in HORIZONS}},
            "low": {"count": 0, "sums": {h: 0.0 for h in HORIZONS}},
        }
    )
    total = high_count = low_count = 0
    all_sums = {h: {"high": 0.0, "low": 0.0} for h in HORIZONS}

    for row in samples:
        if not isinstance(row, dict):
            raise ValueError("sample_row_must_be_object")
        block = row.get("block_10m")
        if not isinstance(block, str) or not block:
            raise ValueError("sample_block_10m_required")
        qi = _finite_number(row.get("qi"), "qi")
        if qi < -1.0 or qi > 1.0:
            raise ValueError("qi_out_of_range")
        returns = {
            horizon: _finite_number(row.get(f"return_{horizon}_bps"), f"return_{horizon}_bps")
            for horizon in HORIZONS
        }
        total += 1
        group = "high" if qi >= HIGH_QI else "low" if qi <= LOW_QI else None
        if group is None:
            continue
        if group == "high":
            high_count += 1
        else:
            low_count += 1
        blocks[block][group]["count"] += 1
        for horizon, value in returns.items():
            blocks[block][group]["sums"][horizon] += value
            all_sums[horizon][group] += value

    result: dict[str, Any] = {
        "schema_version": 1,
        "sample_count": total,
        "high_qi_count": high_count,
        "low_qi_count": low_count,
        "middle_qi_count": total - high_count - low_count,
        "block_count": len(blocks),
        "bootstrap_replicates_requested": bootstrap_replicates,
        "bootstrap_seed": random_seed,
        "thresholds": {"high_qi_gte": HIGH_QI, "low_qi_lte": LOW_QI},
        "sample_gates": {
            "minimum_total": min_total_samples,
            "minimum_each_extreme_group": min_group_samples,
            "passed": total >= min_total_samples
            and high_count >= min_group_samples
            and low_count >= min_group_samples,
        },
    }
    if not result["sample_gates"]["passed"]:
        result["status"] = "INSUFFICIENT_SAMPLE"
        result["horizons"] = {}
        return result

    # Draw each 10-minute block sample once per replicate and reuse it for
    # every horizon. This preserves the paired cross-horizon bootstrap design.
    block_ids = sorted(blocks)
    distributions: dict[str, list[float]] = {horizon: [] for horizon in HORIZONS}
    rng = random.Random(random_seed)
    for _ in range(bootstrap_replicates):
        high_n = low_n = 0
        high_sums = {horizon: 0.0 for horizon in HORIZONS}
        low_sums = {horizon: 0.0 for horizon in HORIZONS}
        for _ in range(len(block_ids)):
            block = blocks[block_ids[rng.randrange(len(block_ids))]]
            high = block["high"]
            low = block["low"]
            high_n += high["count"]
            low_n += low["count"]
            for horizon in HORIZONS:
                high_sums[horizon] += high["sums"][horizon]
                low_sums[horizon] += low["sums"][horizon]
        if high_n and low_n:
            for horizon in HORIZONS:
                distributions[horizon].append(
                    high_sums[horizon] / high_n - low_sums[horizon] / low_n
                )

    horizon_results: dict[str, Any] = {}
    for horizon in HORIZONS:
        high_mean = all_sums[horizon]["high"] / high_count
        low_mean = all_sums[horizon]["low"] / low_count
        observed = high_mean - low_mean
        distribution = distributions[horizon]
        distribution.sort()
        if not distribution:
            lower = upper = None
        else:
            lower = _percentile(distribution, 0.025)
            upper = _percentile(distribution, 0.975)
        horizon_results[horizon] = {
            "high_qi_mean_return_bps": high_mean,
            "low_qi_mean_return_bps": low_mean,
            "high_minus_low_bps": observed,
            "block_bootstrap_95pct_ci": [lower, upper],
            "bootstrap_replicates_completed": len(distribution),
        }

    # Do not silently condition the confidence interval on only the
    # bootstrap draws that happened to contain both extreme groups. That
    # would change the pre-registered resampling distribution and can bias
    # sparse/segregated block samples. Every requested replicate must count.
    bootstrap_complete = all(
        item["bootstrap_replicates_completed"] == bootstrap_replicates
        for item in horizon_results.values()
    )
    if not bootstrap_complete:
        result["status"] = "BOOTSTRAP_INCOMPLETE"
        result["primary_horizon"] = PRIMARY_HORIZON
        result["primary_signal_criterion"] = {
            "minimum_contrast_bps": 0.5,
            "confidence_interval_lower_bound_above_zero": True,
            "supported": False,
        }
        result["horizons"] = horizon_results
        return result

    primary = horizon_results[PRIMARY_HORIZON]
    ci = primary["block_bootstrap_95pct_ci"]
    supported = ci[0] is not None and primary["high_minus_low_bps"] >= 0.5 and ci[0] > 0
    result["status"] = "PRIMARY_CRITERION_MET" if supported else "PRIMARY_CRITERION_NOT_MET"
    result["primary_horizon"] = PRIMARY_HORIZON
    result["primary_signal_criterion"] = {
        "minimum_contrast_bps": 0.5,
        "confidence_interval_lower_bound_above_zero": True,
        "supported": supported,
    }
    result["horizons"] = horizon_results
    return result
