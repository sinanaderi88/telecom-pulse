import os
import subprocess
from pathlib import Path

from airflow.hooks.base import BaseHook

PROJECT_DIR = Path(__file__).resolve().parent.parent
DOWNLOAD_SCRIPT = PROJECT_DIR / "src" / "download.py"
PROJECT_PYTHON = PROJECT_DIR / "dbt-venv" / "bin" / "python"


def download_data(start_date, end_date):
    connection = BaseHook.get_connection("dataverse_api")

    token = connection.password
    email = (connection.extra_dejson or {}).get("email")

    if not token:
        raise RuntimeError("Dataverse API token is missing.")

    if not email:
        raise RuntimeError("Dataverse Guestbook email is missing.")

    if not PROJECT_PYTHON.exists():
        raise RuntimeError(f"Project Python not found: {PROJECT_PYTHON}")

    env = os.environ.copy()
    env["DATAVERSE_API_TOKEN"] = token
    env["DATAVERSE_GUESTBOOK_EMAIL"] = email

    command = [
        str(PROJECT_PYTHON),
        str(DOWNLOAD_SCRIPT),
        "--start-date", start_date,
        "--end-date", end_date,
    ]

    subprocess.run(
        command,
        cwd=PROJECT_DIR,
        env=env,
        check=True,
    )
