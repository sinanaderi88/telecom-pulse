
# 08 — Superset Dashboard

## 1. Overview

Apache Superset was used as the Business Intelligence and visualization layer of the TelecomPulse project.

It connects to ClickHouse and provides an interactive dashboard for analyzing mobile network activity across Milan, Italy, from November 1 to November 14, 2013.

The dashboard uses aggregated Gold-layer models produced by dbt.

## 2. Environment

- **Apache Superset:** 6.0.0
- **Database:** ClickHouse 26.11.8.18
- **Python:** 3.12.3
- **Installation:** Python virtual environment
- **Dashboard URL:** http://localhost:8088

Superset was installed in a dedicated virtual environment:

`~/bigdata-lab/superset-venv`

## 3. ClickHouse Connection

A database connection was configured in Superset using the ClickHouse SQLAlchemy URI.

```text
clickhousedb://superset_user:<PASSWORD>@172.17.0.1:8123/telecom_pulse_gold
```

The connection was tested successfully.

## 4. Datasets

Two datasets were created from the Gold-layer tables.

### 4.1 Gold - Network Hourly Activity

Source table:

`telecom_pulse_gold.gold_network_hourly`

This dataset contains hourly aggregated network activity, including:

- Incoming and outgoing SMS
- Incoming and outgoing calls
- Internet traffic
- Number of cells active for SMS and calls

It is used for analyzing network activity trends over time.

### 4.2 Gold - Cell Activity Summary

Source table:

`telecom_pulse_gold.gold_cell_activity_summary`

This dataset contains aggregated activity metrics for each cell across the 14-day analysis period.

It includes:

- Total SMS traffic
- Total call traffic
- Total internet traffic
- Number of active days

It is used for comparing activity levels across network cells.

## 5. Dashboard Design

Dashboard title:

**TelecomPulse | Milan Network Analytics**

The dashboard is organized into KPI indicators and analytical charts.

### 5.1 KPI Indicators

Four Big Number charts were created:

| KPI | Dataset | Metric |
|---|---|---|
| Total SMS Traffic | Cell Activity Summary | SUM(total_sms) |
| Total Call Traffic | Cell Activity Summary | SUM(total_calls) |
| Total Internet Traffic | Cell Activity Summary | SUM(total_internet_traffic) |
| Active Cells | Cell Activity Summary | COUNT_DISTINCT(cell_id) |

### 5.2 Analytical Charts

Six charts were created using the two Gold datasets to explore hourly network trends and cell-level activity patterns.

The charts cover network traffic trends and comparisons between cells.

### 5.3 Dashboard Description

The following introductory text was added to the dashboard:

> Interactive analysis of mobile network activity, covering SMS and call traffic, internet usage, and cell-level activity patterns.

The dashboard also displays the analysis location, period, and data source.

## 6. Temporal Filter

A native **Temporal Range** filter named `Activity Date Range` was added using the `activity_date` column.

The filter applies to the hourly activity dataset.

**Important limitation:** The Cell Activity Summary dataset aggregates data across the entire 14-day period and does not contain an activity date column. Therefore, the temporal filter does not affect charts based on this dataset.

## 7. Final Dashboard

The final dashboard provides an interactive overview of mobile network activity through:

- High-level network KPIs
- Hourly SMS and call traffic trends
- Internet traffic analysis
- Cell-level activity comparisons
- Date-range filtering for hourly activity

## 8. Role in the Data Pipeline

Superset is the final visualization layer of TelecomPulse.

The overall workflow is:

**Telecom Italia Dataset → ClickHouse Bronze → ClickHouse Silver → dbt Gold → Apache Superset**

Airflow orchestrates the data processing and Gold-layer transformations, while Superset provides the interface for exploring the resulting analytical data.

