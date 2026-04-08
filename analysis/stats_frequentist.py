import duckdb
import numpy as np
from scipy import stats

con = duckdb.connect("data/events.duckdb")
df  = con.execute("SELECT * FROM fct_ab_test").df()
con.close()

control   = df[df.variant == "control"].iloc[0]
treatment = df[df.variant == "treatment"].iloc[0]

# Two-proportion z-test
n_c, x_c = int(control.reached_paywall),   int(control.converted)
n_t, x_t = int(treatment.reached_paywall),  int(treatment.converted)

p_c = x_c / n_c
p_t = x_t / n_t
p_pool = (x_c + x_t) / (n_c + n_t)

z_stat = (p_t - p_c) / np.sqrt(p_pool * (1 - p_pool) * (1/n_c + 1/n_t))
p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))

# 95% CI on the difference
se_diff = np.sqrt(p_c*(1-p_c)/n_c + p_t*(1-p_t)/n_t)
ci_low  = (p_t - p_c) - 1.96 * se_diff
ci_high = (p_t - p_c) + 1.96 * se_diff

results = {
    "control_rate":   round(p_c, 4),
    "treatment_rate": round(p_t, 4),
    "absolute_lift":  round(p_t - p_c, 4),
    "z_statistic":    round(z_stat, 3),
    "p_value":        round(p_value, 4),
    "ci_95":          (round(ci_low, 4), round(ci_high, 4)),
    "significant":    p_value < 0.05,
}
print(results)