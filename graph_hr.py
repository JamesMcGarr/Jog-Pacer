#!/usr/bin/env python3
"""Graph raw HR and 30s median HR over time from a jogpacer CSV."""

import csv
import sys
from collections import deque
from datetime import datetime
import matplotlib.pyplot as plt

csv_file = sys.argv[1] if len(sys.argv) > 1 else "jog-20260510-150818.csv"

minutes = []
hr_values = []

with open(csv_file, newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

t0 = datetime.strptime(rows[0]["Timestamp"], "%Y-%m-%d %H:%M:%S")

for row in rows:
    hr = int(row["HR"])
    if hr <= 0:
        continue
    ts = datetime.strptime(row["Timestamp"], "%Y-%m-%d %H:%M:%S")
    minutes.append((ts - t0).total_seconds() / 60)
    hr_values.append(hr)

def rolling_median(data, window):
    result = []
    buf = deque(maxlen=window)
    for v in data:
        buf.append(v)
        s = sorted(buf)
        n = len(s)
        mid = n // 2
        result.append(s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2)
    return result

smooth_hr = rolling_median(hr_values, 30)

# Derive phase boundaries from data
phases = []
prev_phase = None
prev_start = None
for row in rows:
    hr = int(row["HR"])
    if hr <= 0:
        continue
    p = row["Phase"]
    ts = datetime.strptime(row["Timestamp"], "%Y-%m-%d %H:%M:%S")
    t_min = (ts - t0).total_seconds() / 60
    if p != prev_phase:
        if prev_phase is not None:
            phases.append((prev_phase, prev_start, t_min))
        prev_phase = p
        prev_start = t_min
phases.append((prev_phase, prev_start, minutes[-1]))

PHASE_COLORS = {
    "Warmup Jog": "#fff3cd",
    "Rest 1":     "#d1ecf1",
    "Rest 2":     "#d1ecf1",
    "Main Jog":   "#fde8e8",
    "Final Jog":  "#fde8e8",
}

fig, ax = plt.subplots(figsize=(14, 5))

for name, start, end in phases:
    color = PHASE_COLORS.get(name, "#eeeeee")
    ax.axvspan(start, end, alpha=0.4, color=color)

ax.plot(minutes, hr_values, color="crimson",    linewidth=0.8, alpha=0.5, label="Raw HR (bpm)")
ax.plot(minutes, smooth_hr, color="darkred",    linewidth=1.5,            label="HR — 30s median (bpm)")

# Add phase labels at top of chart after y limits are set by data
y_top = ax.get_ylim()[1]
for name, start, end in phases:
    ax.text((start + end) / 2, y_top, name, ha="center", va="top", fontsize=7, color="#444444")

ax.set_xlabel("Time (minutes)")
ax.set_ylabel("Heart Rate (bpm)")
ax.set_title("Heart Rate — Raw vs 30s Median")
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("graph_hr.png", dpi=150)
print("Saved graph_hr.png")
plt.show()
