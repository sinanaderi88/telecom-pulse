import subprocess
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DBT_PROJECT_DIR = PROJECT_DIR / "telecom_pulse"
DBT_EXECUTABLE = PROJECT_DIR / "dbt-venv" / "bin" / "dbt"
PROFILES_DIR = Path.home() / ".dbt"


def run_silver(process_date):
    command = [
        str(DBT_EXECUTABLE),
        "run",
        "--project-dir", str(DBT_PROJECT_DIR),
        "--profiles-dir", str(PROFILES_DIR),
        "--select", "cell_activity",
        "--vars", f'{{"process_date": "{process_date}"}}',
    ]
    subprocess.run(command, cwd=DBT_PROJECT_DIR, check=True)


def run_gold(process_date):
    command = [
        str(DBT_EXECUTABLE),
        "run",
        "--project-dir", str(DBT_PROJECT_DIR),
        "--profiles-dir", str(PROFILES_DIR),
        "--select", "gold_network_hourly",
        "--vars", f'{{"process_date": "{process_date}"}}',
    ]
    subprocess.run(command, cwd=DBT_PROJECT_DIR, check=True)


def run_gold_cell_summary():
    command = [
        str(DBT_EXECUTABLE),
        "run",
        "--project-dir", str(DBT_PROJECT_DIR),
        "--profiles-dir", str(PROFILES_DIR),
        "--select", "gold_cell_activity_summary",
    ]
    subprocess.run(command, cwd=DBT_PROJECT_DIR, check=True)
