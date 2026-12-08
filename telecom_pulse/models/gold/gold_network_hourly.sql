{{
    config(
        materialized='incremental',
        incremental_strategy='insert_overwrite',
        engine='MergeTree()',
        partition_by=['activity_date'],
        order_by='(activity_date, hour_start)'
    )
}}

SELECT
    activity_date,

    toStartOfHour(
        toTimeZone(event_time, 'Europe/Rome')
    ) AS hour_start,

    sum(sms_in) AS total_sms_in,
    sum(sms_out) AS total_sms_out,
    sum(call_in) AS total_call_in,
    sum(call_out) AS total_call_out,
    sum(internet_traffic) AS total_internet_traffic,

    uniqExactIf(
        cell_id,
        sms_in > 0 OR sms_out > 0
    ) AS sms_active_cells,

    uniqExactIf(
        cell_id,
        call_in > 0 OR call_out > 0
    ) AS call_active_cells

FROM {{ ref('cell_activity') }}

WHERE activity_date = toDate('{{ var("process_date") }}')

GROUP BY
    activity_date,
    hour_start
