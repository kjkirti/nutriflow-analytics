import streamlit as st
import duckdb, os
import numpy as np
import plotly.graph_objects as go
from scipy import stats

st.title("A/B Experiment Results")
st.markdown("Comparing **control** vs **treatment** onboarding flow on subscription conversion.")

DB_PATH = os.path.join(os.path.dirname(__file__), "../../data/events.duckdb")
con = duckdb.connect(DB_PATH, read_only=True)

tables = con.execute("SHOW TABLES").df()["name"].tolist()

if "fct_ab_test" not in tables:
    st.error("The table fct_ab_test does not exist. Please run dbt first.")
    con.close()
    st.stop()

df = con.execute("SELECT * FROM fct_ab_test").df()
con.close()

if len(df) < 2:
    st.error("Not enough variant data found in fct_ab_test.")
    st.stop()

control_rows   = df[df.variant == "control"]
treatment_rows = df[df.variant == "treatment"]

if control_rows.empty or treatment_rows.empty:
    st.error("Could not find both control and treatment variants.")
    st.stop()

control   = control_rows.iloc[0]
treatment = treatment_rows.iloc[0]

n_c = int(control.reached_paywall)
x_c = int(control.converted)
n_t = int(treatment.reached_paywall)
x_t = int(treatment.converted)

if n_c == 0 or n_t == 0:
    st.error("One or both variants have zero users at the paywall step. Please run dbt first.")
    st.stop()

# ── Frequentist z-test ──────────────────────────────────────────────
p_c     = x_c / n_c
p_t     = x_t / n_t
p_pool  = (x_c + x_t) / (n_c + n_t)
z_stat  = (p_t - p_c) / np.sqrt(p_pool * (1 - p_pool) * (1/n_c + 1/n_t))
p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))
se_diff = np.sqrt(p_c*(1-p_c)/n_c + p_t*(1-p_t)/n_t)
ci_low  = (p_t - p_c) - 1.96 * se_diff
ci_high = (p_t - p_c) + 1.96 * se_diff

# ── Bayesian Beta-Binomial ──────────────────────────────────────────
N_SAMPLES = 100_000
np.random.seed(42)
samples_c     = np.random.beta(1 + x_c, 1 + (n_c - x_c), N_SAMPLES)
samples_t     = np.random.beta(1 + x_t, 1 + (n_t - x_t), N_SAMPLES)
lift_samples  = samples_t - samples_c
prob_better   = float(np.mean(samples_t > samples_c))
expected_lift = float(np.mean(lift_samples))
cred_low, cred_high = np.percentile(lift_samples, [2.5, 97.5])

# ── Summary metrics ─────────────────────────────────────────────────
st.subheader("Sample sizes")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Control — paywall",     f"{n_c:,}")
col2.metric("Control — converted",   f"{x_c:,}")
col3.metric("Treatment — paywall",   f"{n_t:,}")
col4.metric("Treatment — converted", f"{x_t:,}")

st.divider()

# ── Side by side results ────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("Frequentist (z-test)")
    st.metric("Control rate",   f"{p_c:.2%}")
    st.metric("Treatment rate", f"{p_t:.2%}",
              delta=f"{p_t - p_c:+.2%} lift")
    st.metric("p-value", f"{p_value:.4f}",
              delta="✓ Significant at α=0.05" if p_value < 0.05 else "✗ Not significant",
              delta_color="normal" if p_value < 0.05 else "inverse")
    st.caption(f"z-statistic: {z_stat:.3f}")
    st.caption(f"95% confidence interval on lift: [{ci_low:.3%}, {ci_high:.3%}]")

with col2:
    st.subheader("Bayesian (Beta-Binomial)")
    st.metric("P(treatment > control)", f"{prob_better:.1%}")
    st.metric("Expected lift",          f"{expected_lift:.2%}")
    st.caption(f"95% credible interval: [{cred_low:.3%}, {cred_high:.3%}]")
    st.caption("Prior: Beta(1,1) — uniform, no prior assumption")

st.divider()

# ── Posterior distribution plot ─────────────────────────────────────
st.subheader("Posterior distributions")
st.caption("Each curve shows the probability distribution of the true conversion rate per variant.")

fig1 = go.Figure()
fig1.add_trace(go.Histogram(
    x=samples_c,
    nbinsx=80,
    name="Control",
    opacity=0.6,
    marker_color="#5DCAA5",
))
fig1.add_trace(go.Histogram(
    x=samples_t,
    nbinsx=80,
    name="Treatment",
    opacity=0.6,
    marker_color="#7F77DD",
))
fig1.update_layout(
    barmode="overlay",
    xaxis_title="Conversion rate",
    yaxis_title="Sample count",
    height=380,
    legend=dict(orientation="h", y=1.1),
)
st.plotly_chart(fig1, use_container_width=True)

# ── Lift distribution plot ──────────────────────────────────────────
st.subheader("Distribution of lift (treatment − control)")
st.caption("Shows the probability distribution of how much better (or worse) treatment is vs control.")

fig2 = go.Figure()
fig2.add_trace(go.Histogram(
    x=lift_samples,
    nbinsx=80,
    marker_color="#7F77DD",
    opacity=0.75,
    name="Lift",
))
fig2.add_vline(
    x=0,
    line_dash="dash",
    line_color="red",
    annotation_text="No effect (zero lift)",
    annotation_position="top right",
)
fig2.add_vline(
    x=float(expected_lift),
    line_dash="dot",
    line_color="#1D9E75",
    annotation_text=f"Expected lift {expected_lift:.2%}",
    annotation_position="top left",
)
fig2.update_layout(
    xaxis_title="Lift (treatment rate − control rate)",
    yaxis_title="Sample count",
    height=350,
    showlegend=False,
)
st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ── Interpretation ──────────────────────────────────────────────────
st.subheader("Interpretation — why the two approaches can disagree")

significance = "reject" if p_value < 0.05 else "fail to reject"

st.markdown(f"""
**Frequentist conclusion:** With p = {p_value:.4f}, we **{significance}** the null
hypothesis at α = 0.05. This tells us the probability of observing a result this extreme
*if there were no true effect* — it says nothing directly about the probability that
treatment is actually better.

**Bayesian conclusion:** There is a **{prob_better:.1%} probability** that the treatment
variant genuinely has a higher conversion rate. The expected lift is **{expected_lift:.2%}**,
with a 95% credible interval of [{cred_low:.2%}, {cred_high:.2%}].

**Key difference:** The Bayesian credible interval directly answers *"where is the
true lift likely to be?"* The frequentist confidence interval is more subtle — it means
that if we repeated this experiment 100 times, 95% of such intervals would contain the
true parameter. These are fundamentally different statements, even when numerically similar.

**Practical implication for a product team:** The Bayesian approach gives you an
*actionable probability* you can take into a business decision. Saying
*"there is a {prob_better:.0%} chance treatment is better"* is more intuitive for
stakeholders than *"p = {p_value:.4f}"*. However, the frequentist approach is easier
to pre-register and audit, which matters for rigorous experimentation frameworks.

**Causation note:** Even if treatment wins, we cannot conclude the onboarding flow
*caused* the improvement without ruling out confounders — device mix, country
distribution, and time effects could all influence results independently of the variant.
""")