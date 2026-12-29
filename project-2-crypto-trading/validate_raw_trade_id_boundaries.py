"""Validation of raw trade-ID continuity between adjacent UTC-day archives."""

from collections.abc import Iterable, Mapping


def validate_raw_trade_id_boundaries(
    records: Iterable[Mapping[str, object]],
    symbols: Iterable[str],
    days: Iterable[str],
) -> dict[str, dict[str, int | bool]]:
    """Validate adjacent-day boundaries; gaps inside one archive are allowed."""
    rows = list(records)
    ordered_days = sorted(days)
    if len(set(ordered_days)) != len(ordered_days):
        raise ValueError("Expected UTC days must be unique")

    result: dict[str, dict[str, int | bool]] = {}

    for symbol in symbols:
        symbol_rows = sorted(
            (row for row in rows if row.get("symbol") == symbol),
            key=lambda row: str(row.get("date_utc", "")),
        )
        if len(symbol_rows) != len(ordered_days):
            raise ValueError(
                f"Expected {len(ordered_days)} reports for {symbol}, "
                f"found {len(symbol_rows)}"
            )

        actual_days = [row.get("date_utc") for row in symbol_rows]
        if actual_days != ordered_days:
            raise ValueError(
                f"Expected one report for each UTC day for {symbol}; "
                f"found dates {actual_days!r}"
            )

        checked = 0
        for previous, current in zip(symbol_rows, symbol_rows[1:]):
            previous_last = previous.get("last_trade_id")
            current_first = current.get("first_trade_id")
            if (
                not isinstance(previous_last, int)
                or isinstance(previous_last, bool)
                or not isinstance(current_first, int)
                or isinstance(current_first, bool)
            ):
                raise ValueError(
                    f"Missing or invalid raw trade IDs at {symbol} boundary "
                    f"{previous.get('date_utc')} -> {current.get('date_utc')}"
                )
            if current_first != previous_last + 1:
                raise ValueError(
                    f"Raw trade-ID discontinuity for {symbol} at "
                    f"{previous.get('date_utc')} -> {current.get('date_utc')}: "
                    f"previous last={previous_last}, current first={current_first}"
                )
            checked += 1

        result[symbol] = {
            "adjacent_day_boundaries_checked": checked,
            "continuous": checked == len(ordered_days) - 1,
        }

    return result
