# Data Source and Initial Validation

## 1. Project Dataset

TelecomPulse uses the Telecom Italia Milan mobile activity dataset:

**Dataset:** Telecommunications - SMS, Call, Internet - MI  
**Source:** Harvard Dataverse  
**DOI:** https://doi.org/10.7910/DVN/EGZHFV

The dataset contains aggregated mobile network activity across Milan, Italy.

It covers 62 daily files, from November 1, 2013, to January 1, 2014.

The geographical area is divided into 10,000 grid cells, each approximately 235 × 235 meters. Activity measurements are recorded at 10-minute intervals and grouped by cell, time, and country code.

## 2. Available Metrics

Each record contains eight fields:

| Column | Description |
|---|---|
| `cell_id` | Identifier of the geographical grid cell |
| `timestamp` | Unix timestamp in milliseconds |
| `country_code` | Country code associated with the activity |
| `sms_in` | Incoming SMS activity |
| `sms_out` | Outgoing SMS activity |
| `call_in` | Incoming call activity |
| `call_out` | Outgoing call activity |
| `internet_traffic` | Internet activity measurement |

The dataset contains aggregated network activity rather than individual subscriber records. It does not include MSISDN or individual CDR-level details.

The numerical values are anonymized and scaled. Their units and interpretation should be checked against the original dataset documentation before assigning real-world units.

## 3. Initial Data Exploration

For the initial exploration, only the daily file for November 1, 2013, was downloaded and examined.

**File:**
`sms-call-internet-mi-2013-11-01.txt`

| Property | Result |
|---|---:|
| File size | Approximately 308 MB |
| Total records | 4,842,625 |
| Number of columns | 8 |
| Unique grid cells | 10,000 |
| Unique country codes | 246 |

The file uses tab-separated values (TSV).

## 4. Data Quality Checks

The initial validation was performed using Python and Pandas with chunked reading to avoid loading the entire file into memory at once.

The following checks were performed:

- File existence and non-empty content
- Expected number of columns
- Null values in key columns
- Null values in activity metrics
- Timestamp range
- Unique grid cell count
- Non-negative activity values

### 4.1 Null Values

The initial validation returned the following null counts:

| Column | Null records |
|---|---:|
| `cell_id` | 0 |
| `timestamp` | 0 |
| `country_code` | 0 |
| `sms_in` | 1,981,177 |
| `sms_out` | 3,210,070 |
| `call_in` | 3,329,423 |
| `call_out` | 2,611,016 |
| `internet_traffic` | 2,488,626 |

The key columns (`cell_id`, `timestamp`, and `country_code`) contain no null values.

Null values in activity metrics are treated as structural missing values in the source data. They do not automatically indicate invalid records.

The original null values are preserved in the Bronze layer. Their treatment during Silver transformations will be defined separately.

### 4.2 Timestamp Range

The first daily file contains timestamps within the expected 24-hour period:

- Minimum: `1383260400000`
- Maximum: `1383346200000`

The source timestamps are Unix epoch values in milliseconds.

## 5. Initial Validation Summary

The first daily file passed the initial structural checks:

- The file is readable.
- It contains the expected eight columns.
- Key columns contain no null values.
- The expected 10,000 grid cells are present.
- Activity metric nulls are documented and will be handled during transformation.

No records were removed during this initial validation.

## 6. Data Loading Strategy

The project follows a Medallion architecture:

- **Bronze:** Preserve source data with its original structure and null values.
- **Silver:** Apply data cleaning, type handling, and transformation rules.
- **Gold:** Prepare aggregated datasets for analytical queries.

The initial implementation uses the first daily file. The remaining daily files can be added after the ingestion and transformation workflow is validated.

## 7. Important Scope Limitation

This dataset supports geographical and temporal analysis of aggregated mobile network activity.

It does not support subscriber-level analysis, individual customer journeys, or identification of individual callers.

