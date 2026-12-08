# Silver Layer — Data Cleaning, Standardization and Validation

## 1. Overview

The Silver layer transforms raw telecom activity data from the Bronze layer into a cleaned and standardized dataset for analytical use cases.

The transformation is implemented with dbt and stored in ClickHouse as a physical MergeTree table.

**Model:** `cell_activity`  
**Database:** `telecom_pulse_silver`  
**Materialization:** Incremental  
**Incremental Strategy:** `insert_overwrite`  
**Storage Engine:** MergeTree  
**Partitioning:** `activity_date`

The model processes each daily dataset independently using a dbt variable named `process_date`.

## 2. Source Data

The model reads data from the Bronze table:

`telecom_pulse_bronze.cell_activity_raw`

The source contains aggregated mobile activity metrics at cell, timestamp, and country-code level. It does not contain individual subscriber records.

The initial implementation used the November 1, 2013 dataset. The pipeline was subsequently extended to process 14 consecutive daily files, covering:

**November 1–14, 2013**

Each daily dataset contains activity observations for 10,000 grid cells.

## 3. Transformations

The Silver model applies the following transformations:

- Preserves the original Unix timestamp in milliseconds as `timestamp_ms`.
- Converts the Unix timestamp into a UTC `event_time` column.
- Retains the source `activity_date` for daily partitioning and filtering.
- Replaces NULL values in activity metrics with zero using `ifNull()`.
- Retains the original cell and country identifiers.
- Preserves all source records.

The activity metrics are:

- `sms_in`
- `sms_out`
- `call_in`
- `call_out`
- `internet_traffic`

### Handling NULL Values

NULL activity values in the source are preserved in Bronze.

In Silver, they are converted to zero to simplify analytical aggregations. This is a modeling assumption: a missing activity value is treated as zero recorded activity for that metric.

No records are removed because of NULL activity metrics.

The source values are scaled and anonymized. They should not automatically be interpreted as actual event counts or physical traffic volumes. The unit of `internet_traffic` is not assumed to be MB or GB.

## 4. Table Structure

The Silver table contains:

| Column | Description |
|---|---|
| `cell_id` | Grid cell identifier |
| `timestamp_ms` | Original Unix timestamp in milliseconds |
| `activity_date` | Source activity date, used for daily partitioning |
| `event_time` | Converted UTC timestamp |
| `country_code` | Country identifier |
| `sms_in` | Incoming SMS activity |
| `sms_out` | Outgoing SMS activity |
| `call_in` | Incoming call activity |
| `call_out` | Outgoing call activity |
| `internet_traffic` | Internet traffic metric |

The combination of `cell_id`, `timestamp_ms`, and `country_code` is used as a uniqueness validation key. It is not claimed to be an official source-system primary key.

## 5. ClickHouse Storage Design

The model is materialized as a physical table using the MergeTree engine.

**Partitioning key:**

`activity_date`

**Sorting key:**

`(cell_id, event_time, country_code)`

The daily partitioning strategy supports date-based data management and incremental processing.

The `insert_overwrite` strategy allows the model to replace the relevant daily partition when a date is processed again, rather than appending another copy of its records.

This design supports repeatable daily transformations and avoids accumulating duplicate data during reprocessing.

## 6. Data Validation

### 6.1 Initial Single-Day Validation

During the initial implementation, the November 1, 2013 dataset was validated against its Bronze source.

| Validation | Result |
|---|---:|
| Bronze row count | 4,842,625 |
| Silver row count | 4,842,625 |
| Row count difference | 0 |
| Unique cells | 10,000 |
| Unique country codes | 246 |
| NULL activity metrics in Silver | 0 |
| Negative activity values | 0 |

The initial timestamp range in UTC was:

- First: `2013-10-31 23:00:00`
- Last: `2013-11-01 22:50:00`

This represents the complete 24-hour source file, with observations at 10-minute intervals. The UTC start date is the previous calendar day because the source data corresponds to Milan local time (UTC+1) on November 1, 2013.

### 6.2 Fourteen-Day Processing Results

The pipeline was extended to process 14 consecutive daily datasets through Apache Airflow.

The final Silver table contained:

**75,795,226 records**

The daily record distribution was verified directly in ClickHouse.

| Activity Date | Row Count | Unique Cells |
|---|---:|---:|
| 2013-11-01 | 4,842,625 | 10,000 |
| 2013-11-02 | 4,745,086 | 10,000 |
| 2013-11-03 | 4,722,579 | 10,000 |
| 2013-11-04 | 5,639,488 | 10,000 |
| 2013-11-05 | 5,874,140 | 10,000 |
| 2013-11-06 | 5,912,097 | 10,000 |
| 2013-11-07 | 5,886,883 | 10,000 |
| 2013-11-08 | 5,918,856 | 10,000 |
| 2013-11-09 | 5,052,416 | 10,000 |
| 2013-11-10 | 4,731,582 | 10,000 |
| 2013-11-11 | 5,478,993 | 10,000 |
| 2013-11-12 | 5,597,591 | 10,000 |
| 2013-11-13 | 5,689,517 | 10,000 |
| 2013-11-14 | 5,703,373 | 10,000 |
| **Total** | **75,795,226** | — |

All 14 expected activity dates were present, and all 14 dates contained 10,000 unique cell identifiers.

### 6.3 Data Quality Checks

Additional quality checks were executed against the complete Silver table.

| Validation | Result |
|---|---:|
| Negative `sms_in` values | 0 |
| Negative `sms_out` values | 0 |
| Negative `call_in` values | 0 |
| Negative `call_out` values | 0 |
| Negative `internet_traffic` values | 0 |
| NULL `event_time` values | 0 |

The results confirm that no negative activity values or NULL event timestamps were found in the 14-day Silver dataset.

Note: The metric columns are converted from NULL to zero during transformation. Therefore, their zero NULL count in Silver does not establish that the original Bronze data contained no NULL metric values.

## 7. dbt Data Tests

The following dbt tests were implemented during the initial model development:

- `not_null` tests for key columns and transformed activity metrics.
- `non_negative` custom tests for all five activity metrics.
- `unique_combination` custom test for the combination of `cell_id`, `timestamp_ms`, and `country_code`.

**Initial test result:** 15 tests passed.

The 14-day validation results described in Section 6 were obtained through separate ClickHouse queries after the complete Airflow pipeline execution.

## 8. Current Scope and Next Steps

The current implementation covers 14 daily source files from the original 62-day dataset.

The Silver layer now provides a standardized, date-partitioned dataset containing more than 75 million records.

The next stage is the Gold layer, where analytical data marts will be built using dbt and ClickHouse.

The initial Gold model will aggregate network activity at hourly and daily levels, providing a foundation for network activity analysis and reporting.
