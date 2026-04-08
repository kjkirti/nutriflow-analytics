import streamlit as st
import duckdb, os
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

st.title("Drop-off Analysis")
st.markdown("Where are users leaving the funnel — and why?")

DB_PATH = os.path.join(os.path.dirname(__file__), "../../data/events.duckdb")
con = duckdb.connect(DB_PATH, read_only=True)

# Sidebar filters
st.sidebar.header("Filters")
variant = st.sidebar.selectbox("Variant", ["All", "control", "treatment"])
device  = st.sidebar.selectbox("Device",  ["All", "mobile", "desktop", "tablet"])
country = st.sidebar.selectbox("Country", ["All", "DE", "ES", "PT", "GB"])
source  = st.sidebar.selectbox("Source",  ["All", "organic", "paid_search", "social", "email", "referral"])

where_clauses = []
if variant != "All": where_clauses.append(f"variant = '{variant}'")
if device  != "All": where_clauses.append(f"device = '{device}'")
if country != "All": where_clauses.append(f"country = '{country}'")
if source  != "All": where_clauses.append(f"source = '{source}'")
where = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""

# Funnel data with filters applied directly on raw events
query = f"""
SELECT
    event_type,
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
    END AS step_order,
    COUNT(DISTINCT user_id) AS users
FROM raw_events
{where}
GROUP BY 1, 2
ORDER BY 2
"""
df = con.execute(query).df()

# Calculate drop-off
df = df.sort_values("step_order").reset_index(drop=True)
df["prev_users"]     = df["users"].shift(1)
df["dropped"]        = df["prev_users"] - df["users"]
df["dropoff_rate"]   = (df["dropped"] / df["prev_users"] * 100).round(1)
df["retention_rate"] = (df["users"]   / df["prev_users"] * 100).round(1)
df_clean = df.dropna()

# --- Section 1: Drop-off rate bar chart ---
st.subheader("Drop-off rate at each step")
fig1 = px.bar(
    df_clean,
    x="event_type",
    y="dropoff_rate",
    color="dropoff_rate",
    color_continuous_scale="Reds",
    labels={"dropoff_rate": "Drop-off %", "event_type": "Funnel step"},
    text="dropoff_rate",
)
fig1.update_traces(texttemplate="%{text}%", textposition="outside")
fig1.update_layout(xaxis_tickangle=-30, height=400,
                   coloraxis_showscale=False)
st.plotly_chart(fig1, use_container_width=True)

# Highlight biggest drop-off
worst_step = df_clean.loc[df_clean["dropoff_rate"].idxmax()]
st.warning(f"Biggest drop-off: **{worst_step['event_type']}** "
           f"— {worst_step['dropoff_rate']}% of users leave here "
           f"({int(worst_step['dropped']):,} users lost)")

# --- Section 2: Heatmap — drop-off by device × country ---
st.subheader("Drop-off heatmap — by device and country")

heatmap_query = f"""
SELECT
    device,
    country,
    COUNT(DISTINCT user_id) AS total_users,
    COUNT(DISTINCT CASE WHEN event_type = 'subscription_start'
                        THEN user_id END) AS converted,
    ROUND(
        COUNT(DISTINCT CASE WHEN event_type = 'subscription_start'
                            THEN user_id END) * 100.0
        / NULLIF(COUNT(DISTINCT user_id), 0), 2
    ) AS conversion_rate
FROM raw_events
{where}
GROUP BY device, country
ORDER BY device, country
"""
heatmap_df = con.execute(heatmap_query).df()

pivot = heatmap_df.pivot(index="device", columns="country",
                         values="conversion_rate").fillna(0)

fig2 = px.imshow(
    pivot,
    color_continuous_scale="Teal",
    zmin=5, 
    zmax=10,
    labels={"color": "Conversion %"},
    title="Overall conversion rate (%) by device × country",
    text_auto=True,
    aspect="auto",
)

fig2.update_layout(height=300)
st.plotly_chart(fig2, use_container_width=True)

# --- Section 3: Drop-off by acquisition source ---
st.subheader("Conversion rate by acquisition source")

source_query = f"""
SELECT
    source,
    COUNT(DISTINCT user_id) AS total_users,
    COUNT(DISTINCT CASE WHEN event_type = 'subscription_start'
                        THEN user_id END) AS converted,
    ROUND(
        COUNT(DISTINCT CASE WHEN event_type = 'subscription_start'
                            THEN user_id END) * 100.0
        / NULLIF(COUNT(DISTINCT user_id), 0), 2
    ) AS conversion_rate
FROM raw_events
{where}
GROUP BY source
ORDER BY conversion_rate DESC
"""
source_df = con.execute(source_query).df()
if len(source_df) == 1:
    st.info("Tip: set Source filter to 'All' to compare conversion rates across all acquisition channels.")
fig3 = px.bar(
    source_df,
    x="source",
    y="conversion_rate",
    color="conversion_rate",
    color_continuous_scale="Teal",
    text="conversion_rate",
    labels={"conversion_rate": "Conversion %", "source": "Acquisition source"},
)
fig3.update_traces(texttemplate="%{text}%", textposition="outside")
fig3.update_layout(coloraxis_showscale=False, height=380)
st.plotly_chart(fig3, use_container_width=True)

# --- Section 4: Weekly trend ---
st.subheader("Weekly user volume trend")

# Add page_view filter correctly depending on whether other filters exist
page_view_clause = "AND event_type = 'page_view'" if where_clauses else "WHERE event_type = 'page_view'"

trend_query = f"""
SELECT
    DATE_TRUNC('week', CAST(timestamp AS TIMESTAMP)) AS week,
    COUNT(DISTINCT user_id) AS users
FROM raw_events
{where}
{page_view_clause}
GROUP BY 1
ORDER BY 1
"""
trend_df = con.execute(trend_query).df()
trend_df["week"] = pd.to_datetime(trend_df["week"])

fig4 = px.line(
    trend_df,
    x="week",
    y="users",
    labels={"week": "Week", "users": "Unique visitors"},
    markers=True,
)
fig4.update_traces(line_color="#1D9E75", marker_color="#1D9E75")
fig4.update_layout(height=350)
st.plotly_chart(fig4, use_container_width=True)

con.close()