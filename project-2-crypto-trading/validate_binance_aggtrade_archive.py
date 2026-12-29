"""Checksum-verified, streaming validator for Binance Vision aggTrade archives."""
import argparse
import csv
import hashlib
import io
import json
import zipfile
from itertools import chain
from pathlib import Path

from eva_tick_causal_flow_v6 import parse_aggtrade_row


def validate_archive(zip_path, checksum_path, *, market_type, timestamp_unit):
    zip_path = Path(zip_path)
    checksum_path = Path(checksum_path)
    sidecar_tokens = checksum_path.read_text(encoding="ascii").strip().split()
    if not sidecar_tokens or len(sidecar_tokens[0]) != 64:
        raise ValueError("invalid SHA-256 sidecar")
    digest = hashlib.sha256()
    with zip_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest().lower() != sidecar_tokens[0].lower():
        raise ValueError("archive SHA-256 does not match sidecar")

    expected_columns = 7 if market_type == "um" else 8 if market_type == "spot" else None
    if expected_columns is None:
        raise ValueError("market_type must be 'um' or 'spot'")

    with zipfile.ZipFile(zip_path) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"ZIP CRC failure in {bad_member}")
        csv_members = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if len(csv_members) != 1:
            raise ValueError("archive must contain exactly one CSV member")
        with archive.open(csv_members[0], "r") as raw:
            with io.TextIOWrapper(raw, encoding="utf-8", newline="") as text:
                reader = csv.reader(text)
                first = next(reader, None)
                if first is None:
                    raise ValueError("archive CSV is empty")
                header_rows = 0
                if first and not first[0].strip().isascii() or (first and not first[0].strip().isdecimal()):
                    if len(first) != expected_columns:
                        raise ValueError("CSV header has an unexpected number of columns")
                    header_rows = 1
                    rows = reader
                else:
                    rows = chain((first,), reader)

                count = 0
                first_agg_id = None
                last_agg_id = None
                first_timestamp_us = None
                previous_timestamp_us = None
                for line_number, row in enumerate(rows, start=2 if header_rows else 1):
                    record = parse_aggtrade_row(
                        row, market_type=market_type, timestamp_unit=timestamp_unit
                    )
                    if last_agg_id is not None and record.agg_id <= last_agg_id:
                        raise ValueError(f"aggregate IDs are not strictly increasing at CSV line {line_number}")
                    if previous_timestamp_us is not None and record.timestamp_us < previous_timestamp_us:
                        raise ValueError(f"timestamps move backwards at CSV line {line_number}")
                    if first_agg_id is None:
                        first_agg_id = record.agg_id
                        first_timestamp_us = record.timestamp_us
                    last_agg_id = record.agg_id
                    previous_timestamp_us = record.timestamp_us
                    count += 1
                if count == 0:
                    raise ValueError("archive contains no aggTrade records")

    return {
        "market_type": market_type,
        "timestamp_unit": timestamp_unit,
        "zip_name": zip_path.name,
        "csv_member": csv_members[0],
        "sha256": digest.hexdigest(),
        "header_rows": header_rows,
        "record_count": count,
        "first_aggregate_id": first_agg_id,
        "last_aggregate_id": last_agg_id,
        "first_timestamp_us": first_timestamp_us,
        "last_timestamp_us": previous_timestamp_us,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", required=True, dest="zip_path")
    parser.add_argument("--checksum", required=True, dest="checksum_path")
    parser.add_argument("--market-type", choices=("um", "spot"), required=True)
    parser.add_argument("--timestamp-unit", choices=("ms", "us"), required=True)
    args = parser.parse_args()
    print(json.dumps(validate_archive(
        args.zip_path, args.checksum_path,
        market_type=args.market_type, timestamp_unit=args.timestamp_unit,
    ), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
