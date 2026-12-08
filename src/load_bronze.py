import argparse
import os
import re
import subprocess
from pathlib import Path


TABLE = "telecom_pulse_bronze.cell_activity_raw"


def load_file(file_path):
    file_path = Path(file_path).resolve()

    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    if file_path.suffix != ".gz":
        raise ValueError("Input file must have .gz extension.")

    match = re.search(r"(\d{4}-\d{2}-\d{2})", file_path.name)
    if not match:
        raise ValueError("Could not determine date from filename.")

    process_date = match.group(1)

    password = os.environ.get("CLICKHOUSE_PASSWORD")
    if not password:
        raise RuntimeError("CLICKHOUSE_PASSWORD is not set.")

    # Verify the archive before changing Bronze.
    subprocess.run(["gzip", "-t", str(file_path)], check=True)

    # Replace only the partition for this date.
    drop_query = (
        f"ALTER TABLE {TABLE} "
        f"DROP PARTITION '{process_date}'"
    )

    subprocess.run(
        ["clickhouse-client", "--password", password, "--query", drop_query],
        check=True,
    )

    query = (
        f"INSERT INTO {TABLE} "
        "SETTINGS async_insert = 0 "
        "FORMAT TabSeparated"
    )

    print(f"Loading {file_path.name} into Bronze...")

    with subprocess.Popen(
        ["gzip", "-cd", str(file_path)],
        stdout=subprocess.PIPE,
    ) as gzip_process:
        clickhouse_process = subprocess.run(
            [
                "clickhouse-client",
                "--password", password,
                "--input_format_tsv_empty_as_default=1",
                "--query", query,
            ],
            stdin=gzip_process.stdout,
            check=False,
        )
        gzip_process.stdout.close()
        gzip_return_code = gzip_process.wait()

    if clickhouse_process.returncode != 0:
        raise RuntimeError(
            f"ClickHouse Bronze loading failed with exit code "
            f"{clickhouse_process.returncode}."
        )

    if gzip_return_code != 0:
        raise RuntimeError(
            f"GZIP decompression failed with exit code {gzip_return_code}."
        )

    print(f"Bronze loading completed for {process_date}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", help="Path to the .txt.gz file")
    args = parser.parse_args()

    load_file(args.file)
