#!/usr/bin/env python3
"""Add Speed(kph) column (10-sample rolling median of Raw Speed(kph)) to a jogpacer CSV."""

import csv
import sys
from collections import deque

csv_file = sys.argv[1] if len(sys.argv) > 1 else "jog-20260510-150818.csv"

with open(csv_file, newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fieldnames = reader.fieldnames

# Insert Speed(kph) after Raw Speed(kph)
raw_idx = fieldnames.index("Raw Speed(kph)")
new_fields = fieldnames[:raw_idx + 1] + ["Speed(kph)"] + fieldnames[raw_idx + 1:]

def median(values):
    s = sorted(values)
    n = len(s)
    mid = n // 2
    return s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2

window = deque(maxlen=10)
for row in rows:
    raw = float(row["Raw Speed(kph)"])
    window.append(raw)
    row["Speed(kph)"] = f"{median(window):.2f}"

with open(csv_file, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=new_fields)
    writer.writeheader()
    writer.writerows(rows)

print(f"Done. Added Speed(kph) to {len(rows)} rows in {csv_file}")
