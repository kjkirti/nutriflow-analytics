import streamlit as st
import duckdb, os

st.title("SQL Explorer")
st.markdown("""
Run live SQL queries directly against the DuckDB database.
This page lets you explore the raw and transformed data freely.
""")

DB_PATH = os.path.join(os.path.dirname(__file__), "../../data/events.duckdb")

# Show available tables
st.subheader("Available tables")
con = duckdb.connect(DB_PATH, read_only=True)
tables = con.execute("SHOW TABLES").df()
st.dataframe(tables, use_container_width=True)

# Quick reference
with st.expander("Column reference — raw_events"):
    st.code("""
event_id      -- unique event identifier (UUID)
user_id       -- unique user identifier
session_id    -- session grouping key
event_type    -- funnel step name
variant       -- A/B variant: control / treatment
device        -- mobile / desktop / tablet
country       -- DE / ES / PT / GB
source        -- organic / paid_search / social / email / referral
timestamp     -- event datetime
    """)

with st.expander("Example queries to get started"):
    st.code("""
-- Users per funnel step
SELECT event_type, COUNT(DISTINCT user_id) AS users
FROM raw_events
GROUP BY event_type
ORDER BY users DESC;

-- Conversion rate by variant
SELECT variant,
       COUNT(DISTINCT user_id) AS total,
       COUNT(DISTINCT CASE WHEN event_type = 'subscription_start'
                           THEN user_id END) AS converted,
       ROUND(COUNT(DISTINCT CASE WHEN event_type = 'subscription_start'
                                 THEN user_id END) * 100.0
             / COUNT(DISTINCT user_id), 2) AS conversion_pct
FROM raw_events
GROUP BY variant;

-- Top drop-off points
SELECT event_type, COUNT(DISTINCT user_id) AS users
FROM raw_events
GROUP BY event_type
ORDER BY users DESC;

-- Daily active users
SELECT DATE_TRUNC('day', CAST(timestamp AS TIMESTAMP)) AS day,
       COUNT(DISTINCT user_id) AS dau
FROM raw_events
GROUP BY 1
ORDER BY 1;
    """)

# Query input
st.subheader("Write your query")
default_query = """SELECT event_type,
       COUNT(DISTINCT user_id) AS users
FROM raw_events
GROUP BY event_type
ORDER BY users DESC;"""

query = st.text_area("SQL query", value=default_query, height=160)

col1, col2 = st.columns([1, 5])
run = col1.button("Run query ▷")
limit = col2.slider("Row limit", min_value=10, max_value=500,
                    value=100, step=10)

if run:
    try:
        # Wrap query in a limit subquery safely
        safe_query = f"SELECT * FROM ({query.rstrip(';')}) q LIMIT {limit}"
        result = con.execute(safe_query).df()

        st.success(f"{len(result):,} rows returned")
        st.dataframe(result, use_container_width=True)

        # Download button
        csv = result.to_csv(index=False)
        st.download_button(
            label="Download as CSV",
            data=csv,
            file_name="query_result.csv",
            mime="text/csv",
        )

        # Basic stats for numeric columns
        numeric_cols = result.select_dtypes(include="number").columns.tolist()
        if numeric_cols:
            with st.expander("Summary statistics"):
                st.dataframe(result[numeric_cols].describe().round(2),
                             use_container_width=True)

    except Exception as e:
        st.error(f"Query error: {e}")

con.close()