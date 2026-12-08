# TelecomPulse
### Telecom Network Analytics with ClickHouse, dbt, Airflow & Superset

An end-to-end data engineering project that transforms real-world mobile network activity data into analytical datasets and interactive dashboards.

**Location:** Milan, Italy  
**Analysis Period:** November 1–14, 2013  
**Data Source:** [Telecom Italia Mobile Dataset — Harvard Dataverse](https://doi.org/10.7910/DVN/EGZHFV)

---

## Architecture

```text
Telecom Italia Dataset
        |
        v
   Bronze Layer
   Raw Data Files
        |
        v
   ClickHouse
        |
        v
   Silver Layer
   Validated Data
        |
        v
      dbt
        |
        v
    Gold Layer
   Aggregated Models
        |
        v
    Superset
    Dashboard

  Apache Airflow
  Workflow Orchestration
```

## Technology Stack

| Technology | Purpose |
|---|---|
| ClickHouse | Analytical database |
| dbt | Data transformation and modeling |
| Apache Airflow | Workflow orchestration |
| Apache Superset | Data visualization |
| Python | Data processing and pipeline development |
| SQL | Data modeling and analytics |

## Data Overview

- 14 days of telecom activity data
- 10,000 spatial grid cells
- Approximately 75.8 million records in the Silver layer
- Activity metrics: SMS, calls, and internet traffic
- Aggregated network and cell-level analytical models

The dataset contains aggregated activity measurements, not individual subscriber records.

## Data Layers

- **Bronze:** Original compressed source files and raw data ingestion.
- **Silver:** Validated and structured telecom activity records.
- **Gold:** Aggregated analytical models for hourly network activity and cell-level analysis.

## Gold Models

| Model | Description | Records |
|---|---|---:|
| `gold_network_hourly` | Hourly network activity | 336 |
| `gold_cell_activity_summary` | Aggregated activity per cell | 10,000 |

## Dashboard

**TelecomPulse | Milan Network Analytics**

The Superset dashboard provides:

- Network activity KPIs
- Hourly SMS and call trends
- Internet traffic analysis
- Cell-level activity comparisons
- Date-range filtering for hourly analysis

## Project Structure

```text
telecom-pulse/
│
├── data/
│   ├── bronze/
│   │   ├── sms-call-internet-mi-2013-11-01.txt.gz
│   │   ├── ...
│   │   └── sms-call-internet-mi-2013-11-14.txt.gz
│   ├── silver/
│   └── gold/
│
├── dags/
│
├── docs/
│   ├── 01-data-source-and-validation.md
│   ├── 02-environment-setup.md
│   ├── 03-clickhouse-setup.md
│   ├── 04-dbt-setup.md
│   ├── 05-silver-layer.md
│   ├── 06-business-context-and-gold-layer-design.md
│   ├── 07-dataverse-airflow-integration.md
│   ├── 08-gold-layer-implementation.md
│   └── 08-superset-dashboard.md
│
├── notebooks/
│   └── 01_dataset_validation.ipynb
│
├── sql/
│   ├── bronze/
│   ├── silver/
│   └── gold/
│
├── src/
│   ├── bronze/
│   ├── silver/
│   ├── gold/
│   ├── dbt_airflow.py
│   ├── download.py
│   ├── download_airflow.py
│   ├── load_bronze.py
│   ├── load_bronze_airflow.py
│   └── validate.py
│
├── telecom_pulse/
│   ├── analyses/
│   ├── macros/
│   ├── models/
│   │   ├── gold/
│   │   │   ├── gold_cell_activity_summary.sql
│   │   │   └── gold_network_hourly.sql
│   │   ├── silver/
│   │   │   └── cell_activity.sql
│   │   ├── schema.yml
│   │   └── sources.yml
│   ├── seeds/
│   ├── snapshots/
│   ├── tests/
│   └── dbt_project.yml
│
└── README.md
```

## Documentation

Implementation details, environment setup, data validation, database design, dbt transformations, Airflow orchestration, and Superset dashboard configuration are documented in the `docs/` directory.

## Data Source & Limitations

The project uses the Telecom Italia mobile activity dataset published on Harvard Dataverse.

The data is historical and aggregated. Traffic measurements are preserved as source-provided values without assuming undocumented physical units.

---

**TelecomPulse — From Raw Telecom Data to Network Intelligence.**
