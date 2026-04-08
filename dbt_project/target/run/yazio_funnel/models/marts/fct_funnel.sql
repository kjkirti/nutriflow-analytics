
  
    
    

    create  table
      "events"."main"."fct_funnel__dbt_tmp"
  
    as (
      WITH base AS (SELECT * FROM "events"."main"."stg_events"),

funnel_order AS (
    SELECT *,
        CASE event_type
            WHEN 'page_view'          THEN 1
            WHEN 'cta_click'          THEN 2
            WHEN 'signup_start'       THEN 3
            WHEN 'signup_complete'    THEN 4
            WHEN 'onboarding_step_1'  THEN 5
            WHEN 'onboarding_step_2'  THEN 6
            WHEN 'onboarding_step_3'  THEN 7
            WHEN 'paywall_view'       THEN 8
            WHEN 'subscription_start' THEN 9
        END AS step_order
    FROM base
)

SELECT
    event_type,
    step_order,
    device,
    country,
    source,
    COUNT(DISTINCT user_id)   AS users,
    COUNT(DISTINCT session_id) AS sessions
FROM funnel_order
GROUP BY 1, 2, 3, 4, 5
ORDER BY step_order
    );
  
  