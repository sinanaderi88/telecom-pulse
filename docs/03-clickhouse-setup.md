# ClickHouse Setup and Bronze Ingestion

## 1. ClickHouse Installation

ClickHouse was selected as the analytical database for TelecomPulse.

It was installed on Ubuntu 24.04.4 LTS using the official ClickHouse APT repository.

Installed version:

`26.11.8.18`

The ClickHouse server was enabled to start automatically and started as a system service.

The service can be managed using:

```bash
sudo systemctl status clickhouse-server
sudo systemctl start clickhouse-server
sudo systemctl stop clickhouse-server
```

The command-line client is used to connect to the local server:

```bash
clickhouse-client --password
```

## 2. Database Architecture

The project uses three separate ClickHouse databases to implement the Medallion architecture.

| Database | Purpose |
|---|---|
| `telecom_pulse_bronze` | Stores source data in its original structure |
| `telecom_pulse_silver` | Stores cleaned and transformed data |
| `telecom_pulse_gold` | Stores aggregated datasets for analytics |

The databases were created with the following SQL statements:

```sql
CREATE DATABASE IF NOT EXISTS telecom_pulse_bronze;

CREATE DATABASE IF NOT EXISTS telecom_pulse_silver;

CREATE DATABASE IF NOT EXISTS telecom_pulse_gold;
```

## 3. Bronze Table Design

The first table was created in the Bronze database to store the original daily dataset.

Table name:

`telecom_pulse_bronze.cell_activity_raw`

The table preserves the eight columns provided by the source file.

### Table Definition

```sql
CREATE TABLE telecom_pulse_bronze.cell_activity_raw
(
    cell_id UInt32,
    timestamp UInt64,
    country_code UInt16,
    sms_in Nullable(Float64),
    sms_out Nullable(Float64),
    call_in Nullable(Float64),
    call_out Nullable(Float64),
    internet_traffic Nullable(Float64)
)
ENGINE = MergeTree
ORDER BY (cell_id, timestamp, country_code);
```

### Design Decisions

- `cell_id` uses `UInt32` to store grid cell identifiers.
- `timestamp` uses `UInt64` because source timestamps are Unix epoch values in milliseconds.
- `country_code` uses `UInt16` for the source country codes.
- Activity metrics use `Nullable(Float64)` to preserve empty values from the source dataset.
- `MergeTree` is used as the table engine.
- The sorting key is `(cell_id, timestamp, country_code)` to support queries based on geographical cell and time.

The original activity metric nulls are preserved in Bronze. Their treatment is deferred to the Silver transformation stage.

## 4. Initial Data Ingestion

The first daily file was loaded into the Bronze table:

`data/bronze/sms-call-internet-mi-2013-11-01.txt`

The source file is tab-separated and contains empty fields for some activity metrics.

During the initial insertion, empty TSV fields caused a parsing error because ClickHouse attempted to interpret them as numeric values.

The issue was resolved by enabling:

`input_format_tsv_empty_as_default=1`

This setting allows empty TSV fields to use the column default. For nullable columns without an explicit default, this preserves them as NULL.

### Ingestion Command

The following command was used to load the file:

```bash
clickhouse-client --password --input_format_tsv_empty_as_default=1 --query="
INSERT INTO telecom_pulse_bronze.cell_activity_raw
FORMAT TabSeparated
" < ~/bigdata-lab/telecom-pulse/data/bronze/sms-call-internet-mi-2013-11-01.txt
```

## 5. Ingestion Validation

After loading, the total number of records was checked:

```sql
SELECT count()
FROM telecom_pulse_bronze.cell_activity_raw;
```

Result:

`4,842,625`

Additional validation was performed to compare the loaded data with the initial Python exploration.

```sql
SELECT
    count() AS total_rows,
    uniqExact(cell_id) AS unique_cells,
    uniqExact(country_code) AS unique_countries,
    countIf(sms_in IS NULL) AS null_sms_in,
    countIf(internet_traffic IS NULL) AS null_internet
FROM telecom_pulse_bronze.cell_activity_raw;
```

The results matched the initial source validation:

| Validation | Result |
|---|---:|
| Total records | 4,842,625 |
| Unique grid cells | 10,000 |
| Unique country codes | 246 |
| Null `sms_in` values | 1,981,177 |
| Null `internet_traffic` values | 2,488,626 |

## 6. Bronze Layer Status

The initial Bronze ingestion was completed successfully.

The first daily source file is stored in ClickHouse, and the loaded record counts and selected null statistics match the results obtained during Python-based source validation.

At this stage, only the November 1, 2013 daily file has been loaded.

The next stage is to use dbt to build the Silver transformation models on top of the Bronze data.

## Bronze Table Partitioning

The Bronze table uses daily partitioning to support independent
data management and reprocessing for each dataset date.

### Final Table Structure

The `cell_activity_raw` table includes an additional
`activity_date` column:

- Data type: `Date`
- Definition: `MATERIALIZED` column derived from the Unix timestamp.
- Time zone: `Europe/Rome`, matching the dataset's local calendar date.

The table uses the following physical design:

- Engine: `MergeTree`
- Partition key: `activity_date`
- Sorting key: `(cell_id, timestamp, country_code)`

### Migration from the Initial Table

The initial Bronze table was created without partitioning.
After validating the existing data, a new partitioned table
was created and populated from the original table.

The migration was verified by comparing row counts and
aggregated activity metrics between the two tables.
The original table was removed after successful verification.

### Validation Results

The migrated Bronze table contains:

| Metric | Result |
|---|---:|
| Total rows | 4,842,625 |
| Unique cells | 10,000 |
| Daily partitions | 1 |
| Activity date | 2013-11-01 |

All five activity metric totals were preserved within
minor floating-point rounding differences.

### Partitioning Rationale

Daily partitioning provides a way to manage and reprocess
individual dataset dates independently.

For repeatable daily ingestion, the pipeline can load a date
into a staging table and replace the corresponding target
partition after successful validation.

Partitioning alone does not prevent duplicate inserts.
The ingestion workflow must explicitly implement the
staging and partition-replacement process.
