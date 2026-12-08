# Business Context and Gold Layer Design

## 1. Business Context

Telecom networks generate large volumes of activity data across different cells and time intervals. Turning this raw data into meaningful analytical information can help network teams understand traffic distribution, identify high-activity cells, and support network planning decisions.

TelecomPulse is designed as an end-to-end data engineering and analytics project that demonstrates how raw telecom activity data can be transformed into structured, business-oriented analytical outputs.

Rather than focusing only on data ingestion and transformation technologies, the project connects the technical pipeline to practical network analytics use cases.

## 2. Business Problem

Network monitoring and planning teams need visibility into how telecom activity is distributed across network cells and how different types of activity contribute to overall network traffic.

The project explores how cell-level activity data can be used to answer questions such as:

- Which cells have the highest SMS activity?
- Which cells have the highest incoming and outgoing call activity?
- How is internet traffic distributed across network cells?
- What proportion of each activity metric is associated with individual cells?
- How does activity vary across different hours and days?
- Which cells may require further investigation based on their activity levels?

These questions provide the business direction for the Gold layer.

## 3. Target Users

The intended analytical users include:

- **Network Monitoring Teams:** To review traffic distribution and identify high-activity cells.
- **Network Planning Teams:** To understand cell-level activity patterns and support capacity planning.
- **Business and Technical Analysts:** To explore telecom activity indicators and prepare analytical reports.

These are intended use cases for the project, not claims that the current dataset represents a production network monitoring system.

## 4. Available Data

The project uses the Telecom Italia mobile activity dataset, which contains aggregated activity observations associated with network grid cells and time intervals.

The source data includes:

| Column | Description |
|---|---|
| cell_id | Network grid cell identifier |
| timestamp | Unix timestamp in milliseconds |
| country_code | Country calling code |
| sms_in | Incoming SMS activity |
| sms_out | Outgoing SMS activity |
| call_in | Incoming call activity |
| call_out | Outgoing call activity |
| internet_traffic | Internet traffic activity |

The source data is aggregated by cell, time interval, and country code. It does not contain individual subscriber records or MSISDN identifiers.

### Current Data Coverage

The original dataset contains 62 daily files.

The current pipeline has successfully downloaded and processed 14 consecutive days:

**November 1–14, 2013**

The Silver layer currently contains 75,795,226 records across these 14 days, covering 10,000 unique grid cells per day.

The remaining daily files are outside the current processing scope.

## 5. Gold Layer Design Principles

The Gold layer is designed around business questions and analytical requirements, rather than simply aggregating all available Silver data.

Each Data Mart should have a clear purpose and a defined analytical consumer.

Before implementing a Gold model, the following points should be established:

1. **Business Question:** What specific question or business problem does the Mart address?
2. **Target Consumer:** Which team or user will consume the output?
3. **Required Metrics:** Which indicators, calculations, and aggregations are needed?
4. **Grain:** What does one row in the Mart represent?
5. **Source Models:** Which Silver models and reference datasets are required?
6. **Consumption:** How will the output support reports, dashboards, or further analysis?

Different business requirements may lead to multiple independent Data Marts, each with its own data model and transformation logic.

A single source table can be sufficient for a Data Mart when it contains the required information and its grain supports the intended analytical question. Additional source tables and reference data should be introduced when the business requirement needs them.

## 6. Gold Data Mart Design

The Gold layer will be developed incrementally, starting with network-wide hourly analysis.

### 6.1 Network Hourly Activity — `gold_network_hourly`

**Business Question:**

How does overall telecom network activity change throughout the day, and when do network-wide activity peaks occur?

**Target Consumers:**

Network monitoring teams, network planning teams, and technical analysts.

**Grain:**

One row per activity date and hour.

**Source:**

`telecom_pulse_silver.cell_activity`

**Planned Metrics:**

- Total incoming SMS activity
- Total outgoing SMS activity
- Total incoming call activity
- Total outgoing call activity
- Total internet traffic metric
- Number of active cells

**Analytical Use Cases:**

- Hourly network activity profiles
- Identification of peak activity hours
- Comparison of activity patterns across days
- Analysis of the contribution of different activity categories

This will be the first Gold model implemented in the project.

### 6.2 Cell Daily Activity — `gold_cell_daily`

**Business Question:**

How is telecom activity distributed across individual network cells?

**Grain:**

One row per activity date and cell.

**Planned Metrics:**

- Daily SMS activity by direction
- Daily call activity by direction
- Daily internet traffic metric
- Number of time intervals with recorded activity
- Maximum activity observed in a single interval

**Analytical Use Cases:**

- Ranking cells by individual activity metrics
- Identifying high-activity cells
- Comparing cell activity across different days
- Calculating each cell's share of network-wide activity

### 6.3 Country Hourly Activity — `gold_country_hourly`

**Business Question:**

How does activity associated with different country calling codes vary over time?

**Grain:**

One row per activity date, hour, and country code.

**Planned Metrics:**

- Incoming and outgoing SMS activity
- Incoming and outgoing call activity
- Internet traffic metric
- Contribution of each country code to individual activity metrics

Country codes represent calling-code identifiers and should not be interpreted as the geographic locations of network cells.

## 7. Data Limitations and Assumptions

The current implementation processes 14 days from the original 62-day collection.

Important limitations:

- Current analysis covers only November 1–14, 2013 and cannot represent the full original collection period.
- The source contains aggregated observations, not individual subscriber-level records.
- Activity values are scaled and anonymized. They should not automatically be interpreted as actual SMS counts, call counts, or traffic volumes in MB or GB.
- The current data does not provide geographic coordinates or a cell-to-region mapping.
- Country calling codes do not identify the geographic location of a network cell.
- Null activity values are preserved in Bronze and normalized to zero in Silver as a documented modeling assumption.

These limitations must be considered when defining metrics and presenting analytical results.

## 8. Expected Business Value

TelecomPulse demonstrates how raw telecom activity data can be transformed into structured analytical datasets that support practical questions about network traffic distribution.

The expected outcomes include:

- Better visibility into cell-level activity distribution
- Easier identification of high-activity cells
- Understanding of hourly and daily network activity patterns
- Consistent definitions of analytical metrics
- Reusable datasets for reporting and dashboards
- A clear separation between raw data, standardized data, and business-oriented analytical outputs

The project is a portfolio implementation of these concepts, not a production network monitoring platform.

## 9. Implementation Architecture

The project follows a Medallion architecture:

- **Bronze:** Stores the raw source data with its original activity values and nulls.
- **Silver:** Standardizes timestamps, normalizes activity metrics, and applies data quality checks.
- **Gold:** Provides business-oriented Data Marts based on defined analytical requirements.

The technology stack is:

| Component | Technology | Responsibility |
|---|---|---|
| Data Source | Harvard Dataverse | Source dataset |
| Data Ingestion | Python | Download and validation |
| Orchestration | Apache Airflow | Pipeline scheduling and task execution |
| Analytical Database | ClickHouse | Data storage and analytical queries |
| Transformation | dbt | SQL models and data tests |

Gold models will be implemented using dbt on ClickHouse and integrated into the existing Airflow DAG.

The implementation will begin with `gold_network_hourly`. Additional Data Marts will be introduced incrementally as their analytical requirements are implemented and validated.
