# NutriFlow Analytics

A full-stack product analytics pipeline simulating a nutrition app's web funnel — from user acquisition through subscription conversion. Built to demonstrate modern data analytics workflows including event-based data modelling, statistical A/B testing, and interactive dashboarding.

---

## Dataset

**Type:** Synthetic event-based clickstream data  
**Size:** 50,000+ events across 12,000 simulated users  
**Generated with:** Python (`Faker`, `pandas`, `numpy`)

Each row represents one user event in a 9-step funnel:

```
page_view → cta_click → signup_start → signup_complete →
onboarding_step_1 → onboarding_step_2 → onboarding_step_3 →
paywall_view → subscription_start
```

**Event schema:**

| Column | Type | Description |
|---|---|---|
| event_id | UUID | Unique event identifier |
| user_id | String | Unique user identifier |
| session_id | UUID | Session grouping key |
| event_type | String | Funnel step name |
| variant | String | A/B variant: control / treatment |
| device | String | mobile / desktop / tablet |
| country | String | DE / ES / PT / GB |
| source | String | organic / paid_search / social / email / referral |
| timestamp | Datetime | Event timestamp |



## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Data generation | Python, Faker, pandas | Simulate realistic clickstream events |
| Storage | DuckDB | Local SQL-native database |
| Transformation | dbt Core | Staging and mart model layers |
| Statistics | scipy, numpy | Frequentist z-test and Bayesian Beta-Binomial |
| Visualisation | Streamlit, Plotly | Interactive multi-page dashboard |
| Version control | Git, GitHub | Source code management |

---

## Methodology

### Funnel Analysis
Users are tracked through 9 sequential funnel steps. Drop-off rate at each step is calculated as:

```
drop_off_rate = (users_at_step_n - users_at_step_n+1) / users_at_step_n
```

Filters allow segmentation by device, country, acquisition source, and A/B variant to identify which user segments have the highest drop-off.

### A/B Test Design
- **Control:** Original onboarding flow
- **Treatment:** Modified onboarding flow (45% higher conversion boost at paywall)
- **Metric:** Subscription conversion rate from paywall view
- **Sample size:** ~1,500 users per variant

### Frequentist Analysis (Two-Proportion Z-Test)
Tests whether the observed difference in conversion rates between variants is statistically significant:

- **Null hypothesis:** conversion_rate_control = conversion_rate_treatment
- **Test statistic:** z = (p_t - p_c) / sqrt(p_pool × (1 - p_pool) × (1/n_c + 1/n_t))
- **Significance threshold:** α = 0.05
- **Result:** z = 6.977, p < 0.0001 — statistically significant

### Bayesian Analysis (Beta-Binomial Model)
Models the true conversion rate as a Beta distribution updated by observed data:

- **Prior:** Beta(1, 1) — uniform, no prior assumption
- **Posterior:** Beta(1 + successes, 1 + failures)
- **Inference:** 100,000 Monte Carlo samples from each posterior
- **Result:** P(treatment > control) = 100.0%, expected lift = 11.76%, 95% credible interval [8.47%, 15.05%]

### Why both approaches?
Frequentist gives a binary significant/not-significant answer useful for pre-registered experiments. Bayesian gives an actionable probability directly interpretable by stakeholders. With large samples both approaches converge — as demonstrated by the near-identical confidence and credible intervals in this project.

---

## Dashboard Pages

| Page | What it shows |
|---|---|
| Main | Summary metrics: total users, events, conversions, engagement depth |
| Funnel | 9-step funnel chart + step-to-step conversion rates with device/country filters |
| Drop-off | Drop-off rate per step, device × country heatmap, source analysis, weekly trend |
| Experiment | Frequentist z-test + Bayesian Beta-Binomial side by side, posterior distributions, lift chart |
| SQL Explorer | Live SQL queries against the DuckDB database |

---

## Key Findings

- **Biggest drop-off:** `subscription_start` — 70% of users who view the paywall do not subscribe
- **Best acquisition source:** Organic (8.27% conversion) outperforms email (6.33%)
- **Treatment variant:** +11.78% lift in paywall conversion, statistically significant (p < 0.0001)
- **Bayesian confirmation:** 100% posterior probability that treatment outperforms control
- **Device insight:** Tablet users in Spain show the highest conversion rate (8.33%)

---

## Run Locally

```bash
# 1. Create environment
conda create -n nutriflow_project python=3.11
conda activate nutriflow_project
pip install faker pandas numpy scipy duckdb dbt-duckdb streamlit plotly

# 2. Generate data
python data/generate_events.py

# 3. Run dbt transformations
cd dbt_project
dbt run --profiles-dir .
cd ..

# 4. Launch dashboard
streamlit run app/main.py
```