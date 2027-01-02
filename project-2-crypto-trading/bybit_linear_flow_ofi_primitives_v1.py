"""Exact-Decimal primitives for preregistered Project 2 flow and full-depth OFI."""
from __future__ import annotations
import datetime as dt
from decimal import Decimal, localcontext
from typing import Any, Iterable
from eva_bybit_decimal_book_v1 import DecimalBookSnapshot

TRAINING_DATES = frozenset({"2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29"})
SUPPORTED_SYMBOLS = frozenset({"BTCUSDT", "SOLUSDT"})
MINUTE_MS = 60_000
FULL_DEPTH = 200

def _training_day_bounds_seconds(date_utc: str) -> tuple[Decimal, Decimal]:
    try:
        day = dt.date.fromisoformat(date_utc)
    except (TypeError, ValueError):
        raise ValueError("training_date_must_be_allowlisted_iso_utc_date") from None
    if day.isoformat() != date_utc or date_utc not in TRAINING_DATES:
        raise ValueError("training_date_must_be_allowlisted_iso_utc_date")
    start = dt.datetime.combine(day, dt.time.min, tzinfo=dt.timezone.utc)
    start_seconds = Decimal(str(int(start.timestamp())))
    return start_seconds, start_seconds + Decimal(86_400)

def _positive_decimal(value: Any, field: str) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
        raise ValueError(f"{field}_must_be_positive_finite_decimal")
    return value

def aggregate_signed_aggressive_notional(rows: Iterable[dict[str, Any]], *, symbol: str, date_utc: str) -> dict[int, dict[str, Any]]:
    """Aggregate non-RPI signed taker quote notional into completed UTC minutes."""
    if symbol not in SUPPORTED_SYMBOLS:
        raise ValueError("unsupported_bybit_linear_symbol")
    day_start, day_end = _training_day_bounds_seconds(date_utc)
    buckets: dict[int, dict[str, Any]] = {}
    with localcontext() as context:
        context.prec = 50
        for row_number, row in enumerate(rows, start=1):
            if not isinstance(row, dict) or row.get("symbol") != symbol:
                raise ValueError(f"trade_symbol_mismatch_at_row:{row_number}")
            timestamp = row.get("timestamp")
            if not isinstance(timestamp, Decimal) or not timestamp.is_finite():
                raise ValueError(f"trade_timestamp_must_be_decimal_at_row:{row_number}")
            if timestamp < day_start or timestamp >= day_end:
                raise ValueError(f"trade_timestamp_outside_utc_day_at_row:{row_number}")
            side, rpi = row.get("side"), row.get("RPI")
            if side not in ("Buy", "Sell"):
                raise ValueError(f"trade_invalid_taker_side_at_row:{row_number}")
            if rpi not in ("0", "1"):
                raise ValueError(f"trade_invalid_rpi_flag_at_row:{row_number}")
            price = _positive_decimal(row.get("price"), f"trade_price_at_row:{row_number}")
            size = _positive_decimal(row.get("size"), f"trade_size_at_row:{row_number}")
            timestamp_ms = int(timestamp * Decimal(1000))
            minute_start_ms = timestamp_ms // MINUTE_MS * MINUTE_MS
            bucket = buckets.setdefault(minute_start_ms, {
                "symbol": symbol, "date": date_utc, "minute_start_ms": minute_start_ms,
                "signed_quote_notional": Decimal(0), "buy_quote_notional": Decimal(0),
                "sell_quote_notional": Decimal(0), "non_rpi_records": 0,
                "buy_taker_records": 0, "sell_taker_records": 0, "rpi_records": 0,
            })
            if rpi == "1":
                bucket["rpi_records"] += 1
                continue
            notional = price * size
            bucket["non_rpi_records"] += 1
            if side == "Buy":
                bucket["buy_quote_notional"] += notional
                bucket["signed_quote_notional"] += notional
                bucket["buy_taker_records"] += 1
            else:
                bucket["sell_quote_notional"] += notional
                bucket["signed_quote_notional"] -= notional
                bucket["sell_taker_records"] += 1
        for bucket in buckets.values():
            for field in ("signed_quote_notional", "buy_quote_notional", "sell_quote_notional"):
                bucket[field] = str(bucket[field])
    return dict(sorted(buckets.items()))

def full_depth_displayed_notional(state: DecimalBookSnapshot) -> tuple[Decimal, Decimal]:
    """Return bid/ask displayed quote notional across exactly the top 200 levels."""
    if not isinstance(state, DecimalBookSnapshot):
        raise ValueError("validated_decimal_book_snapshot_required")
    if state.depth != FULL_DEPTH or len(state.bids) != FULL_DEPTH or len(state.asks) != FULL_DEPTH:
        raise ValueError("complete_200_level_book_required")
    with localcontext() as context:
        context.prec = 50
        bid = sum((_positive_decimal(x.price, "bid_price") * _positive_decimal(x.size, "bid_size") for x in state.bids), Decimal(0))
        ask = sum((_positive_decimal(x.price, "ask_price") * _positive_decimal(x.size, "ask_size") for x in state.asks), Decimal(0))
        return bid, ask

def full_depth_ofi_event(before: DecimalBookSnapshot, after: DecimalBookSnapshot) -> Decimal:
    """Return event delta-bid-notional minus delta-ask-notional."""
    if (not isinstance(before, DecimalBookSnapshot) or not isinstance(after, DecimalBookSnapshot)
        or before.symbol != after.symbol or before.depth != FULL_DEPTH or after.depth != FULL_DEPTH):
        raise ValueError("matching_200_level_book_states_required")
    with localcontext() as context:
        context.prec = 50
        before_bid, before_ask = full_depth_displayed_notional(before)
        after_bid, after_ask = full_depth_displayed_notional(after)
        return (after_bid - before_bid) - (after_ask - before_ask)

def aggregate_full_depth_ofi(events: Iterable[tuple[int, str, DecimalBookSnapshot | None, DecimalBookSnapshot | None]]) -> dict[int, dict[str, Any]]:
    """Aggregate OFI by UTC minute; any snapshot reset invalidates that minute."""
    result: dict[int, dict[str, Any]] = {}
    previous_minute = None
    with localcontext() as context:
        context.prec = 50
        for row_number, (minute, event_type, before, after) in enumerate(events, start=1):
            if type(minute) is not int or minute < 0 or minute % MINUTE_MS:
                raise ValueError(f"invalid_minute_boundary_at_event:{row_number}")
            if previous_minute is not None and minute < previous_minute:
                raise ValueError("book_events_must_remain_in_archive_order")
            previous_minute = minute
            bucket = result.setdefault(minute, {
                "minute_start_ms": minute, "ofi_numerator": Decimal(0),
                "starting_displayed_notional": None, "event_count": 0, "invalid_reason": None,
            })
            bucket["event_count"] += 1
            if event_type == "snapshot":
                bucket["invalid_reason"] = "snapshot_reset_inside_minute"
                continue
            if event_type != "delta":
                bucket["invalid_reason"] = "unknown_book_event_type"
                continue
            if bucket["invalid_reason"] is not None:
                continue
            if before is None or after is None:
                bucket["invalid_reason"] = "missing_before_after_book_state"
                continue
            first_event_in_minute = bucket["starting_displayed_notional"] is None
            before_time_valid = (
                before.cts_ms <= minute
                if first_event_in_minute
                else minute <= before.cts_ms < minute + MINUTE_MS
            )
            if not before_time_valid or not (minute <= after.cts_ms < minute + MINUTE_MS):
                bucket["invalid_reason"] = "minute_baseline_or_event_time_mismatch"
                continue
            try:
                before_bid, before_ask = full_depth_displayed_notional(before)
                if first_event_in_minute:
                    bucket["starting_displayed_notional"] = before_bid + before_ask
                    if bucket["starting_displayed_notional"] <= 0:
                        raise ValueError("empty_starting_displayed_notional")
                bucket["ofi_numerator"] += full_depth_ofi_event(before, after)
            except ValueError:
                bucket["invalid_reason"] = "incomplete_or_invalid_200_level_book"
        for bucket in result.values():
            denominator = bucket["starting_displayed_notional"]
            if bucket["invalid_reason"] is not None or denominator is None:
                bucket["normalized_ofi"] = None
                if bucket["invalid_reason"] is None:
                    bucket["invalid_reason"] = "missing_starting_displayed_notional"
            else:
                bucket["normalized_ofi"] = str(bucket["ofi_numerator"] / denominator)
            bucket["ofi_numerator"] = str(bucket["ofi_numerator"])
            if denominator is not None:
                bucket["starting_displayed_notional"] = str(denominator)
    return dict(sorted(result.items()))
