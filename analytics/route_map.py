#!/usr/bin/env python3
"""Create an interactive map view of a jog route from CSV GPS data."""

import argparse
import csv
import os
import sys

PHASE_COLORS = {
    "Warmup Jog": "blue",
    "Rest 1": "green",
    "Rest 2": "green",
    "Main Jog": "red",
    "Final Jog": "red",
}


def load_route(csv_path):
    rows = []
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                lat = float(row["Lat"])
                lon = float(row["Lon"])
            except KeyError:
                raise KeyError("CSV must contain 'Lat' and 'Lon' columns.")
            except ValueError:
                continue

            if lat == 0.0 and lon == 0.0:
                continue

            phase = row.get("Phase", "").strip()
            rows.append((lat, lon, phase))

    if not rows:
        raise ValueError("No valid Lat/Lon rows found in the CSV.")

    return rows


def derive_phase_segments(rows):
    segments = []
    current_phase = rows[0][2]
    current_coords = [(rows[0][0], rows[0][1])]

    for lat, lon, phase in rows[1:]:
        if phase != current_phase:
            segments.append((current_phase, current_coords))
            current_phase = phase
            current_coords = [(lat, lon)]
        else:
            current_coords.append((lat, lon))

    segments.append((current_phase, current_coords))
    return segments


def format_filename(value):
    return "".join(c if c.isalnum() or c in "-_ ." else "_" for c in value).strip()


def main():
    parser = argparse.ArgumentParser(description="Render a jog route onto an interactive map.")
    parser.add_argument("csv_file", help="Path to the jog CSV file")
    parser.add_argument("--output", "-o", help="Output HTML file path")
    parser.add_argument("--title", "-t", help="Map title")
    parser.add_argument(
        "--no-tiles",
        action="store_true",
        help="Do not render base map tiles; show only the route overlay.",
    )
    args = parser.parse_args()

    try:
        import folium
    except ImportError:
        print("Missing dependency: folium. Install it with 'pip install folium' and try again.")
        sys.exit(1)

    rows = load_route(args.csv_file)
    segments = derive_phase_segments(rows)

    avg_lat = sum(lat for lat, _, _ in rows) / len(rows)
    avg_lon = sum(lon for _, lon, _ in rows) / len(rows)

    if args.no_tiles:
        route_map = folium.Map(location=[avg_lat, avg_lon], zoom_start=15, tiles=None)
    else:
        route_map = folium.Map(location=[avg_lat, avg_lon], zoom_start=15)

    if args.title:
        folium.map.LayerControl().add_to(route_map)

    for phase, coords in segments:
        if len(coords) < 2:
            continue
        folium.PolyLine(
            locations=[(lat, lon) for lat, lon in coords],
            color=PHASE_COLORS.get(phase, "gray"),
            weight=5,
            opacity=0.8,
            tooltip=phase or "Route",
        ).add_to(route_map)

    start_lat, start_lon, _ = rows[0]
    end_lat, end_lon, _ = rows[-1]
    folium.Marker(
        [start_lat, start_lon],
        popup="Start",
        icon=folium.Icon(color="green", icon="play", prefix="fa"),
    ).add_to(route_map)
    folium.Marker(
        [end_lat, end_lon],
        popup="Finish",
        icon=folium.Icon(color="red", icon="stop", prefix="fa"),
    ).add_to(route_map)

    output_path = args.output
    if not output_path:
        base_name = os.path.splitext(os.path.basename(args.csv_file))[0]
        output_path = f"{base_name}_route_map.html"

    route_map.save(output_path)
    print(f"Saved interactive map to {output_path}")


if __name__ == "__main__":
    main()
