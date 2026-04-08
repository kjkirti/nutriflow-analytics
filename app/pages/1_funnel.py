import streamlit as st
import duckdb, os, plotly.express as px, plotly.graph_objects as go

st.title("Funnel Overview")

DB_PATH = os.path.join(os.path.dirname(__file__), "../../data/events.duckdb")
con = duckdb.connect(DB_PATH, read_only=True)

col1, col2 = st.columns(2)
device  = col1.selectbox("Device",  ["All", "mobile", "desktop", "tablet"])
country = col2.selectbox("Country", ["All", "DE", "ES", "PT", "GB"])

where_clauses = []
if device  != "All": where_clauses.append(f"device = '{device}'")
if country != "All": where_clauses.append(f"country = '{country}'")
where = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""

query = f"""
SELECT event_type, step_order, SUM(users) AS users
FROM fct_funnel
{where}
GROUP BY event_type, step_order
ORDER BY step_order
"""
df = con.execute(query).df()
con.close()

# Funnel bar chart
fig = go.Figure(go.Funnel(
    y=df["event_type"],
    x=df["users"],
    textinfo="value+percent initial",
    marker_color=[
    "#AEE8CF", "#85D9BA", "#5DCAA5", "#39D2A6",
    "#2DBD92", "#27B288", "#22A87E", "#1D9E75", "#0F6E56"
],
))
fig.update_layout(title="User funnel — all steps", height=500)
st.plotly_chart(fig, use_container_width=True)


# Conversion rate between steps
df = df.sort_values("step_order")
df["prev_users"] = df["users"].shift(1)
df["step_conversion"] = (df["users"] / df["prev_users"] * 100).round(1)
df_clean = df.dropna()

fig2 = px.bar(df_clean, x="event_type", y="step_conversion",
              title="Step-to-step conversion rate (%)",
              color="step_conversion",
              color_continuous_scale="RdYlGn")
fig2.update_layout(
    xaxis_title="Funnel step",
    yaxis_title="Step-to-step conversion (%)",
    xaxis_tickangle=-30
)
st.plotly_chart(fig2, use_container_width=True)


worst_step = df_clean.loc[df_clean["step_conversion"].idxmin()]
st.info(f"Key insight: The biggest drop is at "
        f"**{worst_step['event_type']}** with only "
        f"{worst_step['step_conversion']}% of users converting "
        f"from the previous step. This is the highest-priority "
        f"optimisation opportunity.")