#!/usr/bin/env python3
"""Graph Raw Speed and median Speed over time from a jogpacer CSV."""

import csv
import sys
from collections import deque
from datetime import datetime
import matplotlib.pyplot as plt

csv_file = sys.argv[1] if len(sys.argv) > 1 else "jog-20260510-150818.csv"

minutes = []
raw_speed = []

with open(csv_file, newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

t0 = datetime.strptime(rows[0]["Timestamp"], "%Y-%m-%d %H:%M:%S")

for row in rows:
    ts = datetime.strptime(row["Timestamp"], "%Y-%m-%d %H:%M:%S")
    minutes.append((ts - t0).total_seconds() / 60)
    raw_speed.append(float(row["Raw Speed(kph)"]))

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

smooth_speed = rolling_median(raw_speed, 20)

# Derive phase boundaries from data
phases = []
prev_phase = None
prev_start = None
for row in rows:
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
    ax.axvspan(start, end, alpha=0.4, color=PHASE_COLORS.get(name, "#eeeeee"))

ax.plot(minutes, raw_speed,    color="steelblue",  linewidth=0.8, alpha=0.5, label="Raw Speed (kph)")
ax.plot(minutes, smooth_speed, color="darkorange",  linewidth=1.5,            label="Speed — 20s median (kph)")

y_top = ax.get_ylim()[1]
for name, start, end in phases:
    ax.text((start + end) / 2, y_top, name, ha="center", va="top", fontsize=7, color="#444444")

ax.set_xlabel("Time (minutes)")
ax.set_ylabel("Speed (kph)")
ax.set_title("Speed — Raw vs 20s Median")
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("graph_speed.png", dpi=150)
print("Saved graph_speed.png")
plt.show()
