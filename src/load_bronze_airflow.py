import os
import subprocess
from pathlib import Path

from airflow.sdk.bases.hook import BaseHook


PROJECT_DIR = Path(__file__).resolve().parent.parent
LOAD_SCRIPT = PROJECT_DIR / "src" / "load_bronze.py"
PROJECT_PYTHON = PROJECT_DIR / "dbt-venv" / "bin" / "python"


def load_bronze(file_path):
    connection = BaseHook.get_connection("clickhouse_local")
    password = connection.password

    if not password:
        raise RuntimeError("ClickHouse password is missing from Airflow Connection.")

    if not PROJECT_PYTHON.exists():
        raise RuntimeError(f"Project Python not found: {PROJECT_PYTHON}")

    env = os.environ.copy()
    env["CLICKHOUSE_PASSWORD"] = password

    command = [
        str(PROJECT_PYTHON),
        str(LOAD_SCRIPT),
        file_path,
    ]

    subprocess.run(
        command,
        cwd=PROJECT_DIR,
        env=env,
        check=True,
    )
