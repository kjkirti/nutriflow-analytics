
  
    
    

    create  table
      "events"."main"."fct_ab_test__dbt_tmp"
  
    as (
      WITH base AS (SELECT * FROM "events"."main"."stg_events")

SELECT
    variant,
    COUNT(DISTINCT user_id)                                              AS total_users,
    COUNT(DISTINCT CASE WHEN event_type = 'paywall_view'
                        THEN user_id END)                                AS reached_paywall,
    COUNT(DISTINCT CASE WHEN event_type = 'subscription_start'
                        THEN user_id END)                                AS converted,
    ROUND(
        COUNT(DISTINCT CASE WHEN event_type = 'subscription_start'
                            THEN user_id END) * 100.0
        / NULLIF(COUNT(DISTINCT CASE WHEN event_type = 'paywall_view'
                                     THEN user_id END), 0), 2
    )                                                                    AS conversion_rate_pct
FROM base
GROUP BY variant
    );
  
  