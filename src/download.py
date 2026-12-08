import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

from datetime import date, timedelta
from pathlib import Path


BASE_URL = "https://dataverse.harvard.edu"
PERSISTENT_ID = "doi:10.7910/DVN/EGZHFV"
GUESTBOOK_ID = 96

GUESTBOOK_EMAIL = os.environ.get("DATAVERSE_GUESTBOOK_EMAIL")

PROJECT_DIR = Path(__file__).resolve().parent.parent
BRONZE_DIR = PROJECT_DIR / "data" / "bronze"
VALIDATOR = PROJECT_DIR / "src" / "validate.py"

CHUNK_SIZE = 1024 * 1024

FILE_PATTERN = re.compile(
    r"^sms-call-internet-mi-(\d{4}-\d{2}-\d{2})\.txt$"
)


def get_api_headers():
    token = os.environ.get("DATAVERSE_API_TOKEN")

    if not token:
        raise RuntimeError(
            "DATAVERSE_API_TOKEN environment variable is not set."
        )

    if not GUESTBOOK_EMAIL:
        raise RuntimeError(
            "DATAVERSE_GUESTBOOK_EMAIL environment variable is not set."
        )

    return {"X-Dataverse-key": token}


def api_get_json(url, headers):
    request_headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        **headers,
    }

    request = urllib.request.Request(url, headers=request_headers)

    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))

    if result.get("status") != "OK":
        raise RuntimeError(f"Dataverse API error: {result}")

    return result["data"]


def get_dataset_files():
    params = urllib.parse.urlencode({
        "persistentId": PERSISTENT_ID
    })

    url = (
        f"{BASE_URL}/api/datasets/:persistentId/"
        f"versions/:latest-published/files?{params}"
    )

    return api_get_json(url, {})

def get_file_metadata(files):
    daily_files = {}

    for item in files:
        filename = item.get("label", "")
        match = FILE_PATTERN.match(filename)

        if not match:
            continue

        file_date = match.group(1)
        data_file = item["dataFile"]

        checksum = data_file.get("checksum", {})

        md5 = (
            checksum.get("value")
            if checksum.get("type", "").upper() == "MD5"
            else data_file.get("md5")
        )

        if not md5:
            raise RuntimeError(
                f"MD5 checksum missing for {filename}"
            )

        daily_files[file_date] = {
            "id": data_file["id"],
            "filename": filename,
            "filesize": int(data_file["filesize"]),
            "md5": md5.lower(),
        }

    return daily_files


def calculate_md5(file_path):
    digest = hashlib.md5()

    with open(file_path, "rb") as file:
        for chunk in iter(
            lambda: file.read(CHUNK_SIZE), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def calculate_gzip_md5(file_path):
    digest = hashlib.md5()

    with gzip.open(file_path, "rb") as file:
        for chunk in iter(
            lambda: file.read(CHUNK_SIZE), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def get_guestbook_url(file_id, headers):
    url = f"{BASE_URL}/api/access/datafile/{file_id}"

    payload = json.dumps({
        "guestbookResponse": {
            "email": GUESTBOOK_EMAIL
        }
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=payload,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
            "X-Dataverse-key": headers["X-Dataverse-key"],
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))

    if result.get("status") != "OK":
        raise RuntimeError("Guestbook submission failed.")

    signed_url = result.get("data", {}).get("signedUrl")

    if not signed_url:
        raise RuntimeError("Dataverse did not return a signed URL.")

    return signed_url

def download_file(metadata, headers, output_path):
    signed_url = get_guestbook_url(
        metadata["id"],
        headers,
    )

    temporary_path = output_path.with_suffix(
        output_path.suffix + ".part"
    )

    try:
        print("Guestbook accepted. Downloading file...")

        subprocess.run(
            [
                "curl",
                "-fL",
                "--retry", "3",
                "--retry-delay", "5",
                "--output", str(temporary_path),
                signed_url,
            ],
            check=True,
        )

        downloaded_size = temporary_path.stat().st_size

        if downloaded_size != metadata["filesize"]:
            raise RuntimeError(
                f"File size mismatch: expected "
                f"{metadata['filesize']:,}, "
                f"got {downloaded_size:,}"
            )

        actual_md5 = calculate_md5(temporary_path)

        if actual_md5 != metadata["md5"]:
            raise RuntimeError(
                f"MD5 mismatch for {metadata['filename']}"
            )

        temporary_path.replace(output_path)

        print("Download and MD5 verification passed.")

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def validate_file(file_path):
    print(f"\nRunning validation: {file_path.name}")

    result = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            str(file_path),
        ],
        cwd=PROJECT_DIR,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Validation failed for {file_path.name}"
        )

    print("Validation passed.")


def compress_file(source_path, target_path):
    temporary_path = target_path.with_suffix(
        target_path.suffix + ".part"
    )

    try:
        with open(source_path, "rb") as source:
            with gzip.open(
                temporary_path,
                "wb",
                compresslevel=6,
            ) as compressed:
                for chunk in iter(
                    lambda: source.read(CHUNK_SIZE), b""
                ):
                    compressed.write(chunk)

        temporary_path.replace(target_path)

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def process_file(metadata, headers):
    compressed_path = BRONZE_DIR / (
        metadata["filename"] + ".gz"
    )

    # Skip an existing file only after verifying its content.
    if compressed_path.exists():
        try:
            if (
                calculate_gzip_md5(compressed_path)
                == metadata["md5"]
            ):
                print(
                    f"Already downloaded and verified: "
                    f"{compressed_path.name}"
                )
                return
        except (OSError, EOFError):
            pass

        print("Existing compressed file is invalid.")
        compressed_path.unlink()

    temporary_txt = BRONZE_DIR / metadata["filename"]

    try:
        print(f"\nProcessing {metadata['filename']}")

        download_file(
            metadata,
            headers,
            temporary_txt,
        )

        validate_file(temporary_txt)

        compress_file(
            temporary_txt,
            compressed_path,
        )

        # Verify compressed content against source MD5.
        if (
            calculate_gzip_md5(compressed_path)
            != metadata["md5"]
        ):
            compressed_path.unlink(missing_ok=True)
            raise RuntimeError(
                f"GZIP verification failed: "
                f"{compressed_path.name}"
            )

        print(
            f"GZIP created and verified: "
            f"{compressed_path.name}"
        )

    finally:
        temporary_txt.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Download, validate and gzip TelecomPulse daily files."
        )
    )

    parser.add_argument(
        "--start-date",
        default="2013-11-02",
        help="First date to download (YYYY-MM-DD).",
    )

    parser.add_argument(
        "--end-date",
        default="2014-01-01",
        help="Last date to download (YYYY-MM-DD).",
    )

    args = parser.parse_args()

    start_date = date.fromisoformat(args.start_date)
    end_date = date.fromisoformat(args.end_date)

    if start_date > end_date:
        parser.error("start-date must not be after end-date")

    if not VALIDATOR.is_file():
        raise FileNotFoundError(
            f"Validator not found: {VALIDATOR}"
        )

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    headers = get_api_headers()

    print("Retrieving published dataset file metadata...")

    files = get_dataset_files()
    daily_files = get_file_metadata(files)

    print(
        f"Daily files found in Dataverse: "
        f"{len(daily_files)}"
    )

    current_date = start_date
    processed = 0

    while current_date <= end_date:
        date_string = current_date.isoformat()

        metadata = daily_files.get(date_string)

        if metadata is None:
            raise RuntimeError(
                f"Dataset file not found for {date_string}"
            )

        process_file(metadata, headers)
        processed += 1

        current_date += timedelta(days=1)

    print("\nDownload pipeline completed.")
    print(f"Dates processed: {processed}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        sys.exit(1)
