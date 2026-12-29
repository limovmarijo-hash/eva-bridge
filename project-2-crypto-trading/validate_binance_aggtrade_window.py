"""Validate consecutive daily Binance Vision aggTrade archives as one window."""
import argparse
import json
import re
from datetime import date, timedelta
from pathlib import Path

from validate_binance_aggtrade_archive import validate_archive


def validate_window(
    directory,
    symbols,
    *,
    start_date,
    days,
    market_type,
    timestamp_unit,
):
    directory = Path(directory)
    if not isinstance(days, int) or days < 1 or days > 366:
        raise ValueError("days must be between 1 and 366")
    start = date.fromisoformat(start_date)
    symbols = list(symbols)
    if not symbols or len(set(symbols)) != len(symbols):
        raise ValueError("symbols must be a non-empty unique list")
    if any(not re.fullmatch(r"[A-Z0-9]+", symbol) for symbol in symbols):
        raise ValueError("symbols must contain uppercase ASCII letters and digits only")

    by_symbol = {}
    total_records = 0
    archive_count = 0
    for symbol in symbols:
        previous_last_id = None
        previous_last_timestamp_us = None
        symbol_records = 0
        daily_results = []
        for offset in range(days):
            day = (start + timedelta(days=offset)).isoformat()
            zip_name = f"{symbol}-aggTrades-{day}.zip"
            zip_path = directory / zip_name
            checksum_path = directory / f"{zip_name}.CHECKSUM"
            result = validate_archive(
                zip_path,
                checksum_path,
                market_type=market_type,
                timestamp_unit=timestamp_unit,
            )
            if (
                previous_last_id is not None
                and result["first_aggregate_id"] <= previous_last_id
            ):
                raise ValueError(
                    f"{symbol} aggregate IDs do not increase across archive boundary at {day}"
                )
            if (
                previous_last_timestamp_us is not None
                and result["first_timestamp_us"] < previous_last_timestamp_us
            ):
                raise ValueError(
                    f"{symbol} timestamps move backwards across archive boundary at {day}"
                )
            previous_last_id = result["last_aggregate_id"]
            previous_last_timestamp_us = result["last_timestamp_us"]
            symbol_records += result["record_count"]
            daily_results.append({
                "date": day,
                "zip_name": result["zip_name"],
                "sha256": result["sha256"],
                "record_count": result["record_count"],
                "first_aggregate_id": result["first_aggregate_id"],
                "last_aggregate_id": result["last_aggregate_id"],
                "first_timestamp_us": result["first_timestamp_us"],
                "last_timestamp_us": result["last_timestamp_us"],
            })
            archive_count += 1
        by_symbol[symbol] = {
            "archive_count": len(daily_results),
            "record_count": symbol_records,
            "first_aggregate_id": daily_results[0]["first_aggregate_id"],
            "last_aggregate_id": daily_results[-1]["last_aggregate_id"],
            "first_timestamp_us": daily_results[0]["first_timestamp_us"],
            "last_timestamp_us": daily_results[-1]["last_timestamp_us"],
            "archives": daily_results,
        }
        total_records += symbol_records

    return {
        "market_type": market_type,
        "timestamp_unit": timestamp_unit,
        "start_date": start.isoformat(),
        "end_date": (start + timedelta(days=days - 1)).isoformat(),
        "days_per_symbol": days,
        "symbol_count": len(symbols),
        "archive_count": archive_count,
        "record_count": total_records,
        "symbols": by_symbol,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True)
    parser.add_argument("--symbols", nargs="+", required=True)
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--days", type=int, required=True)
    parser.add_argument("--market-type", choices=("um", "spot"), required=True)
    parser.add_argument("--timestamp-unit", choices=("ms", "us"), required=True)
    args = parser.parse_args()
    print(json.dumps(validate_window(
        args.directory,
        args.symbols,
        start_date=args.start_date,
        days=args.days,
        market_type=args.market_type,
        timestamp_unit=args.timestamp_unit,
    ), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
