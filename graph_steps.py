#!/usr/bin/env python3
"""Graph steps per 20 seconds over time from a jogpacer CSV."""

import csv
import sys
from datetime import datetime
import matplotlib.pyplot as plt

csv_file = sys.argv[1] if len(sys.argv) > 1 else "jog-20260510-150818.csv"

with open(csv_file, newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

t0 = datetime.strptime(rows[0]["Timestamp"], "%Y-%m-%d %H:%M:%S")

# Build (minutes, cumulative_steps) series
all_minutes = []
all_steps = []
for row in rows:
    ts = datetime.strptime(row["Timestamp"], "%Y-%m-%d %H:%M:%S")
    all_minutes.append((ts - t0).total_seconds() / 60)
    all_steps.append(int(row["Steps"]))

# Compute steps per 20s window: slide forward in 1s steps, diff over 20 rows
WINDOW = 20
bin_minutes = []
bin_steps = []
for i in range(WINDOW, len(all_steps)):
    bin_minutes.append(all_minutes[i])
    bin_steps.append(all_steps[i] - all_steps[i - WINDOW])

# Derive phase boundaries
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
phases.append((prev_phase, prev_start, all_minutes[-1]))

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

ax.plot(bin_minutes, bin_steps, color="seagreen", linewidth=1.2, label="Steps per 20s")

y_top = ax.get_ylim()[1]
for name, start, end in phases:
    ax.text((start + end) / 2, y_top, name, ha="center", va="top", fontsize=7, color="#444444")

ax.set_xlabel("Time (minutes)")
ax.set_ylabel("Steps per 20s")
ax.set_title("Step Rate (steps per 20 seconds)")
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("graph_steps.png", dpi=150)
print("Saved graph_steps.png")
plt.show()
