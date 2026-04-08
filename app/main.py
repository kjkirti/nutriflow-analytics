import streamlit as st

st.set_page_config(
    page_title="Nutrition App Funnel Analytics",
    page_icon="🥗",
    layout="wide",
)

st.title("NutriFlow Analytics")
st.caption("Web funnel intelligence dashboard — acquisition to conversion")
st.markdown("""
This dashboard simulates a full product analytics pipeline for a nutrition app:
event-based clickstream data → dbt transformations → statistical A/B testing.
""")

col1, col2, col3 = st.columns(3)
import duckdb, os

DB_PATH = os.path.join(os.path.dirname(__file__), "../data/events.duckdb")
con = duckdb.connect(DB_PATH, read_only=True)

total_users  = con.execute("SELECT COUNT(DISTINCT user_id) FROM raw_events").fetchone()[0]
total_events = con.execute("SELECT COUNT(*) FROM raw_events").fetchone()[0]
converted    = con.execute(
    "SELECT COUNT(DISTINCT user_id) FROM raw_events WHERE event_type='subscription_start'"
).fetchone()[0]

con.close()

# col1.metric("Total users",  f"{total_users:,}")
# col2.metric("Total events", f"{total_events:,}")
# col3.metric("Conversions",  f"{converted:,}",
#             delta=f"{converted/total_users:.1%} overall rate")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total users",       f"{total_users:,}")
col2.metric("Total events",      f"{total_events:,}")
col3.metric("Conversions",       f"{converted:,}",
            delta=f"{converted/total_users:.1%} overall rate")
col4.metric("Avg events/user",   
            f"{total_events/total_users:.1f}",
            delta="engagement depth")

st.divider()
st.markdown("""
| Page | What it shows |
|---|---|
| Funnel | Step-by-step conversion rates with device and country filters |
| Drop-off | Where users leave, heatmap by segment, weekly trends |
| Experiment | Bayesian vs Frequentist A/B test on onboarding variants |
| SQL Explorer | Live queries against the raw event database |
""")