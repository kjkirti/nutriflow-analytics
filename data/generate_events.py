import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
import random
import duckdb

fake = Faker()
np.random.seed(42)
random.seed(42)

N_USERS = 12000
START_DATE = datetime(2024, 1, 1)

# Each rate is the probability of proceeding FROM the previous step
# Not cumulative — so these compound less aggressively
FUNNEL_STEPS = [
    ("page_view",          1.00),
    ("cta_click",          0.75),
    ("signup_start",       0.80),
    ("signup_complete",    0.75),
    ("onboarding_step_1",  0.90),
    ("onboarding_step_2",  0.88),
    ("onboarding_step_3",  0.85),
    ("paywall_view",       0.82),
    ("subscription_start", 0.25),
]

VARIANTS = ["control", "treatment"]
DEVICES  = ["mobile", "desktop", "tablet"]
COUNTRIES = ["DE", "ES", "PT", "GB"]
SOURCES  = ["organic", "paid_search", "social", "email", "referral"]

rows = []
for user_id in range(1, N_USERS + 1):
    variant    = random.choice(VARIANTS)
    device     = random.choices(DEVICES, weights=[60, 30, 10])[0]
    country    = random.choices(COUNTRIES, weights=[40, 25, 20, 15])[0]
    source     = random.choices(SOURCES, weights=[30, 25, 20, 15, 10])[0]
    session_id = fake.uuid4()
    ts         = START_DATE + timedelta(
                     days=random.randint(0, 180),
                     hours=random.randint(0, 23),
                     minutes=random.randint(0, 59)
                 )

    # Treatment converts 45% better at the paywall step
    conversion_boost = 1.45 if variant == "treatment" else 1.0

    reached_previous = True
    for i, (step, base_rate) in enumerate(FUNNEL_STEPS):
        if not reached_previous:
            break

        rate = base_rate * conversion_boost if step == "subscription_start" else base_rate
        # Cap rate at 1.0 to avoid impossible probabilities
        rate = min(rate, 1.0)

        if random.random() < rate:
            rows.append({
                "event_id":   fake.uuid4(),
                "user_id":    f"user_{user_id:05d}",
                "session_id": session_id,
                "event_type": step,
                "variant":    variant,
                "device":     device,
                "country":    country,
                "source":     source,
                "timestamp":  ts + timedelta(minutes=i * 2),
            })
        else:
            reached_previous = False

df = pd.DataFrame(rows)
df.to_csv("data/events.csv", index=False)
print(f"Generated {len(df):,} events for {N_USERS:,} users")

# Verify funnel shape before loading
print("\nFunnel shape:")
print(df.groupby("event_type")["user_id"].nunique().reindex(
    [s for s, _ in FUNNEL_STEPS]
).to_string())

# Load into DuckDB
con = duckdb.connect("data/events.duckdb")
con.execute("CREATE OR REPLACE TABLE raw_events AS SELECT * FROM df")
count = con.execute("SELECT COUNT(*) FROM raw_events").fetchone()[0]
print(f"\nLoaded {count:,} rows into DuckDB ✓")
con.close()