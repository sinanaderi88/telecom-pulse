import argparse
import sys
from pathlib import Path

import pandas as pd


EXPECTED_COLUMNS = [
    "cell_id",
    "timestamp",
    "country_code",
    "sms_in",
    "sms_out",
    "call_in",
    "call_out",
    "internet_traffic",
]

KEY_COLUMNS = ["cell_id", "timestamp", "country_code"]

ACTIVITY_COLUMNS = [
    "sms_in",
    "sms_out",
    "call_in",
    "call_out",
    "internet_traffic",
]

INTEGER_COLUMNS = ["cell_id", "timestamp", "country_code"]

EXPECTED_UNIQUE_CELLS = 10_000
CHUNK_SIZE = 500_000


def validate_file(file_path):
    file_path = Path(file_path)

    errors = []

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not file_path.is_file() or file_path.stat().st_size == 0:
        raise ValueError(f"File is empty or not a regular file: {file_path}")

    total_rows = 0
    unique_cells = set()
    timestamp_min = None
    timestamp_max = None
    negative_counts = {column: 0 for column in ACTIVITY_COLUMNS}
    null_counts = {column: 0 for column in ACTIVITY_COLUMNS}

    try:
        reader = pd.read_csv(
            file_path,
            sep="\t",
            header=None,
            chunksize=CHUNK_SIZE,
            on_bad_lines="error",
        )

        for chunk_number, chunk in enumerate(reader, start=1):

            if chunk.shape[1] != len(EXPECTED_COLUMNS):
                errors.append(
                    f"Chunk {chunk_number}: expected 8 columns, "
                    f"found {chunk.shape[1]}"
                )
                continue

            chunk.columns = EXPECTED_COLUMNS
            total_rows += len(chunk)

            # Convert columns to numeric values
            for column in EXPECTED_COLUMNS:
                original = chunk[column]
                converted = pd.to_numeric(original, errors="coerce")

                invalid = original.notna() & converted.isna()

                if invalid.any():
                    errors.append(
                        f"Chunk {chunk_number}: "
                        f"{invalid.sum()} invalid values in {column}"
                    )

                chunk[column] = converted

            # Required columns must not contain NULL values
            for column in KEY_COLUMNS:
                null_count = chunk[column].isna().sum()

                if null_count:
                    errors.append(
                        f"Chunk {chunk_number}: "
                        f"{null_count} NULL values in {column}"
                    )

            # Identifier and timestamp columns must be integers
            for column in INTEGER_COLUMNS:
                values = chunk[column].dropna()

                if ((values % 1) != 0).any():
                    errors.append(
                        f"Chunk {chunk_number}: "
                        f"non-integer values found in {column}"
                    )

            # Activity metrics may contain NULL, but not negative values
            for column in ACTIVITY_COLUMNS:
                null_counts[column] += chunk[column].isna().sum()

                negative_count = (chunk[column] < 0).sum()
                negative_counts[column] += negative_count

                if negative_count:
                    errors.append(
                        f"Chunk {chunk_number}: "
                        f"{negative_count} negative values in {column}"
                    )

            # Collect unique cells
            unique_cells.update(
                chunk["cell_id"].dropna().unique().tolist()
            )

            # Track timestamp range
            valid_timestamps = chunk["timestamp"].dropna()

            if not valid_timestamps.empty:
                chunk_min = valid_timestamps.min()
                chunk_max = valid_timestamps.max()

                timestamp_min = (
                    chunk_min if timestamp_min is None
                    else min(timestamp_min, chunk_min)
                )

                timestamp_max = (
                    chunk_max if timestamp_max is None
                    else max(timestamp_max, chunk_max)
                )

    except pd.errors.EmptyDataError:
        errors.append("The file contains no readable data.")

    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        errors.append(f"File parsing failed: {exc}")

    # Final checks
    if total_rows == 0:
        errors.append("No valid data rows were read.")

    if len(unique_cells) != EXPECTED_UNIQUE_CELLS:
        errors.append(
            f"Expected {EXPECTED_UNIQUE_CELLS} unique cells, "
            f"found {len(unique_cells)}"
        )

    if timestamp_min is None or timestamp_max is None:
        errors.append("No valid timestamps found.")
    else:
        if timestamp_min <= 0 or timestamp_max <= 0:
            errors.append("Timestamps must be positive Unix milliseconds.")

        if timestamp_min > timestamp_max:
            errors.append("Invalid timestamp range.")

    # Report results
    print("\n--- TelecomPulse File Validation ---")
    print(f"File: {file_path.name}")
    print(f"Rows: {total_rows:,}")
    print(f"Unique cells: {len(unique_cells):,}")

    if timestamp_min is not None and timestamp_max is not None:
        print(
            "Timestamp range (UTC): "
            f"{pd.to_datetime(timestamp_min, unit='ms', utc=True)} "
            "to "
            f"{pd.to_datetime(timestamp_max, unit='ms', utc=True)}"
        )

    print("\nNULL activity values:")
    for column, count in null_counts.items():
        print(f"  {column}: {count:,}")

    print("\nNegative activity values:")
    for column, count in negative_counts.items():
        print(f"  {column}: {count:,}")

    if errors:
        print("\nVALIDATION FAILED")

        for error in errors:
            print(f"- {error}")

        return False

    print("\nVALIDATION PASSED")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Validate a TelecomPulse daily TSV dataset."
    )

    parser.add_argument(
        "file",
        help="Path to the daily TSV dataset",
    )

    args = parser.parse_args()

    try:
        success = validate_file(args.file)
    except (FileNotFoundError, ValueError) as exc:
        print(f"VALIDATION FAILED: {exc}")
        success = False

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
