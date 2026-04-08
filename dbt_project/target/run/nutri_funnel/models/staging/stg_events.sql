
  
  create view "events"."main"."stg_events__dbt_tmp" as (
    SELECT
    event_id,
    user_id,
    session_id,
    event_type,
    variant,
    device,
    country,
    source,
    CAST(timestamp AS TIMESTAMP) AS event_timestamp,
    DATE_TRUNC('week', CAST(timestamp AS TIMESTAMP)) AS event_week
FROM raw_events
WHERE event_id IS NOT NULL
  AND user_id IS NOT NULL
  );
