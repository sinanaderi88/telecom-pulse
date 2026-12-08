# Dataverse API Integration and Airflow Orchestration

## 1. Overview

Apache Airflow orchestrates the daily data ingestion and transformation workflow for the TelecomPulse project.

The pipeline processes 14 days of Telecom Italia mobile activity data, from November 1 to November 14, 2013.

Each day's workflow consists of three sequential tasks:

1. Download the daily dataset file from Harvard Dataverse.
2. Load the downloaded file into the ClickHouse Bronze layer.
3. Run the dbt Silver transformation for that date.

The daily workflows are also chained sequentially. Processing of the next day starts only after the previous day's Silver transformation has completed successfully.

The DAG contains 42 tasks in total:

- 14 download tasks
- 14 Bronze loading tasks
- 14 Silver transformation tasks

## 2. Airflow Connections

Airflow Connections are used to keep credentials outside the project source code.

### 2.1 Dataverse Connection

**Connection ID:** `dataverse_api`

**Connection Type:** Generic

The connection stores:

- API token in the Password field
- Guestbook email in the Extra field as `email`

The download task retrieves these values at runtime using Airflow's connection interface and passes them to the download script through environment variables.

### 2.2 ClickHouse Connection

**Connection ID:** `clickhouse_local`

**Connection Type:** Generic

The connection stores the ClickHouse password in the Password field.

The Bronze loading task retrieves the password at runtime and passes it to the loading script through the `CLICKHOUSE_PASSWORD` environment variable.

This avoids hardcoding database credentials in the project scripts.

## 3. Download Integration

The Airflow integration uses a separate helper module:

`src/download_airflow.py`

Its responsibilities are to:

- Retrieve the Dataverse credentials from the Airflow Connection.
- Set the required environment variables.
- Execute the existing `src/download.py` script using the project's Python virtual environment.
- Pass the requested start and end dates to the downloader.

The original download script remains independent of Airflow and can still be executed manually.

The downloader handles:

- Dataverse metadata retrieval
- Guestbook access
- Signed download URL retrieval
- File downloading
- File size and checksum verification
- GZIP compression
- File validation

## 4. Bronze Loading Integration

The Airflow integration uses:

`src/load_bronze_airflow.py`

This helper retrieves the ClickHouse credentials from the `clickhouse_local` connection and executes the existing Bronze loading script.

The original `src/load_bronze.py` remains independently executable outside Airflow.

### Loading Strategy

The daily files are stored in compressed GZIP format.

The loading process:

1. Validates the compressed file.
2. Identifies the target activity date.
3. Drops the existing ClickHouse partition for that date, if present.
4. Streams the decompressed file into the Bronze table using `clickhouse-client`.
5. Checks the return codes of both the ClickHouse client and GZIP processes.

Dropping the target partition before loading makes a daily reload repeatable without accumulating duplicate records from previous attempts.

The INSERT query uses:

`SETTINGS async_insert = 0`

This ensures synchronous insertion for the loading operation.

## 5. dbt Silver Integration

The Airflow DAG invokes the Silver transformation through:

`src/dbt_airflow.py`

The helper executes the dbt command using the dedicated dbt virtual environment.

Each execution passes the relevant processing date through the dbt `process_date` variable.

The Silver model filters Bronze records by `activity_date`, allowing each daily task to process only its corresponding date.

## 6. Troubleshooting: HTTP 403 Forbidden

### Symptom

The first Airflow execution failed while retrieving the published dataset file metadata.

```text
ERROR: HTTP Error 403: Forbidden
```

The failure occurred before the file download and Guestbook access stages.

### Investigation

The metadata endpoint was tested using `curl` and returned HTTP 200.

The same endpoint was then tested using Python's `urllib`:

- Default Python User-Agent: HTTP 403
- Browser-style User-Agent (`Mozilla/5.0`): HTTP 200

This isolated the issue to the HTTP request headers rather than the API endpoint or Airflow Connection.

### Resolution

The `api_get_json()` function in `src/download.py` was updated to include explicit request headers:

```python
request_headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    **headers,
}

request = urllib.request.Request(
    url,
    headers=request_headers
)
```

This allows the metadata request to use a browser-style User-Agent while preserving any additional headers supplied by the caller.

## 7. Troubleshooting: ClickHouse TSV Parsing Error

### Symptom

The first Bronze loading attempts failed in Airflow.

The initial error reported a GZIP decompression failure. Further investigation exposed the underlying ClickHouse parsing error:

```text
Code: 27. DB::Exception:
Cannot parse input: expected '\t' before: '    '
CANNOT_PARSE_INPUT_ASSERTION_FAILED
```

### Investigation

Several independent checks were performed to distinguish a file integrity problem from an insertion problem.

1. The GZIP file was tested and decompressed successfully.
2. The first records were inspected to verify the tab-separated structure.
3. An `awk` check confirmed that all records contained exactly eight fields.
4. `clickhouse-local` successfully parsed the complete file and returned:

```text
4842625
```

5. A direct INSERT using `clickhouse-client` and a single-line SQL query completed without errors.

These checks confirmed that the source file was valid and could be parsed by ClickHouse.

### Resolution

The SQL query in `src/load_bronze.py` was changed from a multiline string to a single-line query construction:

```python
query = (
    f"INSERT INTO {TABLE} "
    "SETTINGS async_insert = 0 "
    "FORMAT TabSeparated"
)
```

The failed Airflow task was then cleared and executed again.

The loader dropped the target date partition and reloaded the data.

**Result:** The Bronze loading task completed successfully, allowing the subsequent Silver task to run.

## 8. DAG Execution Design

The DAG uses a sequential daily processing pattern.

For each date, the task dependency is:

```text
Download
   |
   v
Load Bronze
   |
   v
Run Silver
```

The final Silver task of one day is connected to the Download task of the following day:

```text
Day 1: Download -> Bronze Load -> Silver
                                      |
                                      v
Day 2: Download -> Bronze Load -> Silver
                                      |
                                      v
                                     ...
                                      |
                                      v
Day 14: Download -> Bronze Load -> Silver
```

The DAG is configured for manual triggering, with `catchup=False` and `max_active_runs=1`.

This design ensures that only one DAG run is active at a time and that daily processing follows the intended sequence.

## 9. Final Execution Results

The complete 14-day DAG execution finished successfully.

| Metric | Result |
|---|---:|
| Processing period | Nov 1–14, 2013 |
| Number of days | 14 |
| Download tasks | 14 |
| Bronze loading tasks | 14 |
| Silver transformation tasks | 14 |
| Total DAG tasks | 42 |
| Final Silver records | 75,795,226 |
| Unique cells per day | 10,000 |

All 14 dates were present in the Silver table.

The daily record counts were also checked against the final table contents.

## 10. Key Takeaways

This integration provided practical experience with:

- Managing external API credentials through Airflow Connections.
- Handling Guestbook-protected Dataverse downloads.
- Troubleshooting HTTP 403 responses caused by request headers.
- Orchestrating daily ETL tasks with explicit dependencies.
- Streaming compressed files into ClickHouse.
- Implementing repeatable, date-based partition loading.
- Integrating Airflow with dbt through a separate execution environment.
- Diagnosing data ingestion failures by testing individual pipeline components.

The final result is a working, date-driven orchestration workflow that successfully processes 14 days of source data through the Bronze and Silver layers.
