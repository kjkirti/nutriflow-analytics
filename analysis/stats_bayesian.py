import numpy as np
import duckdb

con = duckdb.connect("data/events.duckdb")
df  = con.execute("SELECT * FROM fct_ab_test").df()
con.close()

control   = df[df.variant == "control"].iloc[0]
treatment = df[df.variant == "treatment"].iloc[0]

n_c, x_c = int(control.reached_paywall),  int(control.converted)
n_t, x_t = int(treatment.reached_paywall), int(treatment.converted)

# Beta-Binomial model
# Prior: Beta(1,1) = uniform (no prior assumption)
# Posterior: Beta(1 + successes, 1 + failures)
N_SAMPLES = 100_000

alpha_c, beta_c = 1 + x_c, 1 + (n_c - x_c)
alpha_t, beta_t = 1 + x_t, 1 + (n_t - x_t)

samples_c = np.random.beta(alpha_c, beta_c, N_SAMPLES)
samples_t = np.random.beta(alpha_t, beta_t, N_SAMPLES)

prob_treatment_better = np.mean(samples_t > samples_c)
expected_lift         = np.mean(samples_t - samples_c)
ci_low, ci_high       = np.percentile(samples_t - samples_c, [2.5, 97.5])

results = {
    "prob_treatment_better": round(prob_treatment_better, 4),
    "expected_lift":         round(expected_lift, 4),
    "credible_interval_95":  (round(ci_low, 4), round(ci_high, 4)),
    "posterior_samples_c":   samples_c,   # used for plotting in Streamlit
    "posterior_samples_t":   samples_t,
}
print(f"P(treatment > control) = {prob_treatment_better:.1%}")
print(f"Expected lift: {expected_lift:.2%}")