#!/usr/bin/env python3
"""Zoom in on each rest→jog transition, overlaying HR and Speed to show lag."""

import csv
import sys
from datetime import datetime
import matplotlib.pyplot as plt

csv_file = sys.argv[1] if len(sys.argv) > 1 else "jog-20260510-150818.csv"

rows = list(csv.DictReader(open(csv_file)))

t0 = datetime.strptime(rows[0]["Timestamp"], "%Y-%m-%d %H:%M:%S")

minutes = []
speed = []
hr = []
phases = []

prev_phase = None
for row in rows:
    ts = datetime.strptime(row["Timestamp"], "%Y-%m-%d %H:%M:%S")
    t_min = (ts - t0).total_seconds() / 60
    minutes.append(t_min)
    speed.append(float(row["Speed(kph)"]))
    hr.append(int(row["HR"]))
    p = row["Phase"]
    if p != prev_phase:
        phases.append((p, t_min))
        prev_phase = p

# phases is list of (name, start_time)
transitions = [
    (phases[i+1][1], phases[i][0], phases[i+1][0])   # (transition_time, from_name, to_name)
    for i in range(len(phases) - 1)
    if "Rest" in phases[i][0] and "Rest" not in phases[i+1][0]
]

BEFORE = 1.0  # minutes before transition
AFTER  = 4.0  # minutes after transition

fig, axes = plt.subplots(1, len(transitions), figsize=(7 * len(transitions), 5), sharey=False)
if len(transitions) == 1:
    axes = [axes]

for ax, (t_trans, from_phase, to_phase) in zip(axes, transitions):
    t_start = t_trans - BEFORE
    t_end   = t_trans + AFTER

    idxs = [i for i, t in enumerate(minutes) if t_start <= t <= t_end]
    t_slice  = [minutes[i] - t_trans for i in idxs]  # relative to transition
    sp_slice = [speed[i] for i in idxs]
    hr_slice = [hr[i] for i in idxs if hr[i] > 0]
    t_hr     = [minutes[i] - t_trans for i in idxs if hr[i] > 0]

    ax2 = ax.twinx()

    ax.plot(t_slice, sp_slice, color="darkorange", linewidth=1.5, label="Speed (kph)")
    ax2.plot(t_hr,   hr_slice, color="crimson",    linewidth=1.5, label="HR (bpm)")

    ax.axvline(0, color="black", linestyle="--", linewidth=1, alpha=0.6)
    ax.text(0.02, 0.97, "← Rest | Jog →", transform=ax.transAxes,
            va="top", fontsize=8, color="#444444")

    ax.set_title(f"{from_phase} → {to_phase}", fontsize=10)
    ax.set_xlabel("Time relative to phase start (minutes)")
    ax.set_ylabel("Speed (kph)", color="darkorange")
    ax2.set_ylabel("HR (bpm)", color="crimson")
    ax.tick_params(axis="y", labelcolor="darkorange")
    ax2.tick_params(axis="y", labelcolor="crimson")

    # Combined legend
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="lower right", fontsize=8)
    ax.grid(True, alpha=0.3)

fig.suptitle("HR lag at rest→jog transitions", fontsize=13)
plt.tight_layout()
plt.savefig("graph_transitions.png", dpi=150)
print("Saved graph_transitions.png")
plt.show()
