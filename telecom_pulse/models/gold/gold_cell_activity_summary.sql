{{
    config(
        materialized='table',
        engine='MergeTree()',
        order_by='(cell_id)'
    )
}}

SELECT
    cell_id,

    sum(sms_in) AS total_sms_in,
    sum(sms_out) AS total_sms_out,
    sum(sms_in + sms_out) AS total_sms,

    sum(call_in) AS total_call_in,
    sum(call_out) AS total_call_out,
    sum(call_in + call_out) AS total_calls,

    sum(internet_traffic) AS total_internet_traffic,

    uniqExact(activity_date) AS active_days

FROM {{ ref('cell_activity') }}

GROUP BY cell_id
