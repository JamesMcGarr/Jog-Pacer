#!/usr/bin/env python3
"""Graph any numeric CSV column over time with phase-area highlighting.

This script reads a CSV file with a `Timestamp` column and a `Phase` column,
then plots a chosen numeric column on the y-axis using the timestamp values on
the x-axis. It highlights the phase ranges for Warmup Jog, Rest 1, Main Jog,
Rest 2, and Final Jog.
"""

import argparse
import csv
from datetime import datetime
import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

DEFAULT_PHASE_COLORS = {
    "Warmup Jog": "#fff3cd",
    "Rest 1": "#d1ecf1",
    "Rest 2": "#d1ecf1",
    "Main Jog": "#fde8e8",
    "Final Jog": "#fde8e8",
}

TIMESTAMP_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f"]


def parse_timestamp(value):
    for fmt in TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported timestamp format: {value}")


def load_csv(csv_path, y_column, timestamp_column="Timestamp", phase_column="Phase"):
    rows = []
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if timestamp_column not in row:
                raise KeyError(f"CSV is missing required column '{timestamp_column}'")
            if y_column not in row:
                raise KeyError(f"CSV is missing required column '{y_column}'")
            if phase_column not in row:
                raise KeyError(f"CSV is missing required column '{phase_column}'")

            timestamp = parse_timestamp(row[timestamp_column].strip())
            y_value_raw = row[y_column].strip()
            if y_value_raw == "":
                continue

            try:
                y_value = float(y_value_raw)
            except ValueError:
                continue

            rows.append({
                "timestamp": timestamp,
                "phase": row[phase_column].strip(),
                "value": y_value,
            })

    if not rows:
        raise ValueError("No valid data rows found in CSV.")

    rows.sort(key=lambda row: row["timestamp"])
    return rows


def derive_phase_spans(rows):
    spans = []
    prev_phase = rows[0]["phase"]
    prev_start = rows[0]["timestamp"]

    for row in rows[1:]:
        phase = row["phase"]
        if phase != prev_phase:
            spans.append((prev_phase, prev_start, row["timestamp"]))
            prev_phase = phase
            prev_start = row["timestamp"]

    spans.append((prev_phase, prev_start, rows[-1]["timestamp"]))
    return spans


def plot_time_series(rows, y_column, output_path, title=None):
    timestamps = [row["timestamp"] for row in rows]
    values = [row["value"] for row in rows]
    phases = derive_phase_spans(rows)

    fig, ax = plt.subplots(figsize=(14, 5))

    for phase_name, start, end in phases:
        color = DEFAULT_PHASE_COLORS.get(phase_name, "#eeeeee")
        ax.axvspan(start, end, alpha=0.35, color=color)

    ax.plot(timestamps, values, color="steelblue", linewidth=1.2, label=y_column)

    y_top = ax.get_ylim()[1]
    for phase_name, start, end in phases:
        ax.text(
            start + (end - start) / 2,
            y_top,
            phase_name,
            ha="center",
            va="top",
            fontsize=8,
            color="#444444",
            rotation=0,
            clip_on=True,
        )

    ax.set_xlabel("Timestamp")
    ax.set_ylabel(y_column)
    ax.set_title(title or f"{y_column} vs Timestamp")
    ax.legend()
    ax.grid(True, alpha=0.3)

    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
    fig.autofmt_xdate(rotation=25)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    print(f"Saved {output_path}")
    plt.show()


def sanitize_filename(value):
    return "".join(c if c.isalnum() or c in "-_ ." else "_" for c in value).strip()


def main():
    parser = argparse.ArgumentParser(description="Graph a CSV column over time with phase highlights.")
    parser.add_argument("csv_file", help="Path to the CSV file")
    parser.add_argument("y_column", help="The CSV column to plot on the y-axis")
    parser.add_argument("--output", "-o", help="Output image path")
    parser.add_argument("--title", "-t", help="Chart title")
    args = parser.parse_args()

    rows = load_csv(args.csv_file, args.y_column)
    output_path = args.output
    if not output_path:
        base_name = os.path.splitext(os.path.basename(args.csv_file))[0]
        safe_column = sanitize_filename(args.y_column.replace(" ", "_"))
        output_path = f"{base_name}_{safe_column}.png"

    plot_time_series(rows, args.y_column, output_path, title=args.title)


if __name__ == "__main__":
    main()
