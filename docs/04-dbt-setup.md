# dbt Setup and ClickHouse Connection

## 1. Overview

dbt is used in TelecomPulse to manage SQL-based data transformations in ClickHouse.

It will be responsible for building and maintaining the Silver and Gold data models, while Airflow will orchestrate the overall pipeline execution.

## 2. Installation Environment

A dedicated Python virtual environment was created for dbt to isolate its dependencies from other Python-based tools.

Environment location:

`~/bigdata-lab/telecom-pulse/dbt-venv`

The environment was created and activated using:

```bash
cd ~/bigdata-lab/telecom-pulse

python3 -m venv dbt-venv
source dbt-venv/bin/activate
```

Python version:

`3.12.3`

## 3. Installed Packages

The following packages were installed:

```bash
python -m pip install dbt-core dbt-clickhouse
```

Verified versions:

| Package | Version |
|---|---|
| dbt Core | 1.12.8 |
| dbt-clickhouse | 1.10.4 |

The ClickHouse adapter provides the connection between dbt and the ClickHouse database.

## 4. dbt Project Initialization

The dbt project was initialized with the name:

`telecom_pulse`

Project location:

`~/bigdata-lab/telecom-pulse/telecom_pulse`

The project configuration file is `dbt_project.yml`.

Key settings include:

- Project name: `telecom_pulse`
- Project version: `1.0.0`
- Profile name: `telecom_pulse`
- Model directory: `models`

## 5. ClickHouse Connection Profile

The dbt profile is stored outside the project directory at:

`~/.dbt/profiles.yml`

The profile connects dbt to the local ClickHouse server using its HTTP interface.

Connection settings:

| Setting | Value |
|---|---|
| Adapter | clickhouse |
| Host | localhost |
| Port | 8123 |
| User | default |
| Default database | telecom_pulse_silver |
| Secure connection | false |

The profile uses the `telecom_pulse` profile name and the `dev` target.

The database password is stored locally in the profile file and is not included in the project repository.

The default database is set to Silver because it is the primary destination for the initial dbt transformation models. Bronze and Gold database references will be configured as needed when the models are developed.

## 6. Connection Validation

The connection was tested from the dbt project directory using:

```bash
dbt debug
```

The command completed successfully with:

`All checks passed!`

This confirmed that:

- The dbt project configuration was valid.
- The profile file was found.
- The ClickHouse connection was established successfully.

## 7. Airflow Integration Approach

dbt and Airflow use separate Python environments.

The dbt virtual environment remains independent from the Airflow environment. Airflow will orchestrate dbt commands as part of the pipeline rather than requiring dbt dependencies to be installed in the Airflow environment.

The orchestration workflow will be implemented after the initial dbt models are developed and tested.

## 8. Setup Status

The dbt installation and ClickHouse connection are complete.

The next step is to inspect the generated dbt project structure, remove unused example configurations where appropriate, and develop the first Silver models using the Bronze source table.
