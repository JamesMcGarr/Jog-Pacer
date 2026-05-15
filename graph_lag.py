#!/usr/bin/env python3
"""Cross-correlation of Speed and Step Rate against HR to find lag."""

import csv
import sys
from collections import deque
import matplotlib.pyplot as plt

csv_file = sys.argv[1] if len(sys.argv) > 1 else "jog-20260510-150818.csv"

rows = list(csv.DictReader(open(csv_file)))

STEP_WINDOW = 20
steps_raw = [int(r["Steps"]) for r in rows]
speed     = [float(r["Speed(kph)"]) for r in rows]
hr        = [int(r["HR"]) for r in rows]

step_rate = [None] * STEP_WINDOW + [
    steps_raw[i] - steps_raw[i - STEP_WINDOW]
    for i in range(STEP_WINDOW, len(steps_raw))
]

# Keep only rows where all values are valid and non-zero
aligned = [
    (sr, sp, h)
    for sr, sp, h in zip(step_rate, speed, hr)
    if sr is not None and h > 0 and sp > 0
]
sr = [x[0] for x in aligned]
sp = [x[1] for x in aligned]
h  = [x[2] for x in aligned]

def pearson(a, b):
    n = len(a)
    if n < 2:
        return 0
    ma = sum(a) / n
    mb = sum(b) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    da = sum((x - ma) ** 2 for x in a) ** 0.5
    db = sum((x - mb) ** 2 for x in b) ** 0.5
    if da == 0 or db == 0:
        return 0
    return num / (da * db)

# Cross-correlate: shift HR forward by `lag` seconds, correlate with speed/steps
MAX_LAG = 180  # seconds
lags = list(range(0, MAX_LAG + 1))
r_speed = []
r_steps = []

for lag in lags:
    # speed[i] predicts hr[i + lag]
    sp_trimmed = sp[:len(sp) - lag]
    sr_trimmed = sr[:len(sr) - lag]
    h_shifted  = h[lag:]
    r_speed.append(pearson(sp_trimmed, h_shifted))
    r_steps.append(pearson(sr_trimmed, h_shifted))

best_lag_speed = lags[r_speed.index(max(r_speed))]
best_lag_steps = lags[r_steps.index(max(r_steps))]

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(lags, r_speed, color="darkorange", linewidth=1.5, label=f"Speed vs HR  (peak at {best_lag_speed}s)")
ax.plot(lags, r_steps, color="seagreen",   linewidth=1.5, label=f"Step Rate vs HR  (peak at {best_lag_steps}s)")

ax.axvline(best_lag_speed, color="darkorange", linestyle="--", alpha=0.5)
ax.axvline(best_lag_steps, color="seagreen",   linestyle="--", alpha=0.5)

ax.set_xlabel("HR lag (seconds)")
ax.set_ylabel("Pearson r")
ax.set_title("Cross-correlation: Speed & Step Rate vs HR\n(x-axis = how many seconds HR lags behind)")
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("graph_lag.png", dpi=150)
print(f"Saved graph_lag.png  |  Speed peak lag: {best_lag_speed}s  |  Steps peak lag: {best_lag_steps}s")
plt.show()
