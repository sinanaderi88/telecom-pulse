# Gold Layer Implementation

## 1. Overview

The Gold layer is the analytical layer of the TelecomPulse Medallion architecture.

It transforms cleaned and standardized Silver data into aggregated datasets suitable for network-level analysis and reporting.

The first implemented Gold data mart is:

`telecom_pulse_gold.gold_network_hourly`

This data mart provides hourly network activity metrics for the 14-day dataset covering November 1–14, 2013.

## 2. Data Flow

The Gold transformation reads directly from the existing Silver table.

```text
telecom_pulse_silver.cell_activity
                |
                v
       dbt: gold_network_hourly
                |
                v
telecom_pulse_gold.gold_network_hourly
```

The Gold pipeline is independent of the original ingestion pipeline. It does not download source files or reload Bronze and Silver data.

## 3. Data Mart: gold_network_hourly

### Source and Target

| Property | Value |
|---|---|
| Source table | telecom_pulse_silver.cell_activity |
| Target table | telecom_pulse_gold.gold_network_hourly |
| Database engine | ClickHouse |
| Storage engine | MergeTree |
| Materialization | Incremental |
| Incremental strategy | insert_overwrite |
| Partition key | activity_date |
| Sorting key | (activity_date, hour_start) |
| Data grain | One row per date and hour |

### Aggregated Metrics

| Column | Description |
|---|---|
| activity_date | Local activity date |
| hour_start | Start of the hour in Europe/Rome timezone |
| total_sms_in | Total incoming SMS activity |
| total_sms_out | Total outgoing SMS activity |
| total_call_in | Total incoming call activity |
| total_call_out | Total outgoing call activity |
| total_internet_traffic | Total internet traffic |
| sms_active_cells | Number of cells with SMS activity |
| call_active_cells | Number of cells with call activity |

Active cell counts are calculated separately for SMS and calls.

A cell is considered active for SMS when either incoming or outgoing SMS activity is greater than zero. The same rule applies to calls.

## 4. Timezone Handling

The Silver layer stores `event_time` in UTC.

For hourly network reporting, the Gold model converts the event timestamp to the Europe/Rome timezone before applying hourly aggregation.

This ensures that hourly metrics align with the local time context of the original Milan dataset.

## 5. dbt Implementation

Model file:

`telecom_pulse/models/gold/gold_network_hourly.sql`

The model uses:

- Incremental materialization
- ClickHouse MergeTree engine
- `insert_overwrite` incremental strategy
- Daily partitioning by `activity_date`
- A `process_date` variable to process one date at a time

The date filter ensures that each execution processes only the corresponding day's Silver records.

Example manual execution:

```bash
dbt run --select gold_network_hourly \
  --vars '{"process_date": "2013-11-01"}'
```

## 6. Airflow Orchestration

A dedicated Airflow DAG was created:

`telecom_pulse_gold_pipeline`

Unlike the main ingestion DAG, this DAG starts directly from the existing Silver data.

### DAG Structure

The DAG contains 14 PythonOperator tasks, one for each activity date.

```text
run_gold_20131101
        |
        v
run_gold_20131102
        |
        v
       ...
        |
        v
run_gold_20131114
```

Each task calls the `run_gold` function from:

`src/dbt_airflow.py`

The function executes the dbt model with the corresponding `process_date`.

The tasks are chained sequentially to process the 14 dates in order.

### Separation of Responsibilities

| DAG | Responsibility |
|---|---|
| telecom_pulse_pipeline | Dataverse download, Bronze ingestion and Silver transformation |
| telecom_pulse_gold_pipeline | Gold data mart generation from existing Silver data |

This separation allows Gold models to be rebuilt without repeating source downloads or upstream transformations.

## 7. Execution Results

The Gold DAG completed successfully for all 14 dates.

The resulting table contains 24 hourly records per day.

### Validation Query

```sql
SELECT
    count() AS total_rows,
    uniqExact(activity_date) AS total_days,
    min(hour_start) AS first_hour,
    max(hour_start) AS last_hour
FROM telecom_pulse_gold.gold_network_hourly;
```

### Results

| Metric | Result |
|---|---:|
| Total rows | 336 |
| Processed dates | 14 |
| First hour | 2013-11-01 00:00:00 |
| Last hour | 2013-11-14 23:00:00 |

The result matches the expected dataset coverage:

14 days × 24 hours = 336 records.

## 8. Current Scope and Next Steps

The first Gold data mart, `gold_network_hourly`, has been implemented and validated.

Further analytical data marts are planned:

- `gold_cell_daily`: Daily activity metrics at cell level.
- `gold_country_hourly`: Hourly activity aggregation by country code.

These models will extend the analytical capabilities of the Gold layer.
