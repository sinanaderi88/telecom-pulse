{{
    config(
        materialized='incremental',
        incremental_strategy='insert_overwrite',
        engine='MergeTree()',
        partition_by=['activity_date'],
        order_by='(cell_id, event_time, country_code)'
    )
}}

SELECT
    cell_id,
    timestamp AS timestamp_ms,
    activity_date,
    fromUnixTimestamp64Milli(toInt64(timestamp), 'UTC') AS event_time,
    country_code,

    ifNull(sms_in, 0) AS sms_in,
    ifNull(sms_out, 0) AS sms_out,
    ifNull(call_in, 0) AS call_in,
    ifNull(call_out, 0) AS call_out,
    ifNull(internet_traffic, 0) AS internet_traffic

FROM {{ source('telecom_bronze', 'cell_activity_raw') }}

WHERE activity_date = toDate('{{ var("process_date") }}')
