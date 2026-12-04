#!/usr/bin/env python3
import csv
import json
import subprocess
import sys
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

import osmium

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "map-data/osm/vietnam-latest.osm.pbf"
WORK = ROOT / "map-data/osm/inventory_work"
REPORTS = ROOT / "reports"

if not SOURCE.exists():
    sys.exit(f"KHONG TIM THAY FILE: {SOURCE}")

WORK.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

print("HIEUNAV 2.0 - OSM INVENTORY")
print("Nguon:", SOURCE)
print("Bat dau:", datetime.now().isoformat(timespec="seconds"))

# Extract relevant objects using native Osmium.
def extract(name, selectors):
    output = WORK / f"{name}.osm.pbf"
    if output.exists():
        output.unlink()

    cmd = [
        "osmium", "tags-filter",
        "-o", str(output),
        str(SOURCE)
    ] + selectors

    print("\nDang trich xuat:", name)
    subprocess.run(cmd, check=True)
    return output

roads_file = extract("roads", ["w/highway"])

nodes_file = extract("traffic_nodes", [
    "n/highway=traffic_signals",
    "n/highway=stop",
    "n/highway=give_way",
    "n/traffic_sign=*"
])

relations_file = extract("restrictions", [
    "r/type=restriction"
])

# Road statistics
class RoadHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.total = 0
        self.highways = Counter()
        self.lanes = Counter()
        self.turn_lanes = Counter()
        self.oneway = Counter()
        self.maxspeed = Counter()
        self.access = Counter()
        self.vehicle_access = Counter()
        self.special = Counter()
        self.conditional = Counter()
        self.named = 0

    def way(self, w):
        t = w.tags
        highway = t.get("highway")

        if not highway:
            return

        self.total += 1
        self.highways[highway] += 1

        if t.get("name"):
            self.named += 1

        for key in (
            "lanes",
            "lanes:forward",
            "lanes:backward",
            "lanes:both_ways"
        ):
            value = t.get(key)
            if value:
                self.lanes[key] += 1

        for key in (
            "turn:lanes",
            "turn:lanes:forward",
            "turn:lanes:backward"
        ):
            value = t.get(key)
            if value:
                self.turn_lanes[key] += 1

        if t.get("oneway"):
            self.oneway[t.get("oneway")] += 1

        if t.get("maxspeed"):
            self.maxspeed[t.get("maxspeed")] += 1

        if t.get("access"):
            self.access[t.get("access")] += 1

        for key in ("motor_vehicle", "motorcar", "vehicle"):
            value = t.get(key)
            if value:
                self.vehicle_access[f"{key}={value}"] += 1

        for key in (
            "maxspeed:conditional",
            "access:conditional",
            "motor_vehicle:conditional",
            "oneway:conditional"
        ):
            if t.get(key):
                self.conditional[key] += 1

        for key in ("junction", "bridge", "tunnel"):
            if t.get(key):
                self.special[f"{key}={t.get(key)}"] += 1


print("\nDang thong ke duong...")
roads = RoadHandler()
roads.apply_file(str(roads_file))

# Traffic signals and traffic signs
class NodeHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.total = 0
        self.signals = 0
        self.stops = 0
        self.give_ways = 0
        self.signs = Counter()
        self.other = Counter()

    def node(self, n):
        t = n.tags
        self.total += 1

        highway = t.get("highway")

        if highway == "traffic_signals":
            self.signals += 1

        elif highway == "stop":
            self.stops += 1

        elif highway == "give_way":
            self.give_ways += 1

        sign = t.get("traffic_sign")
        if sign:
            self.signs[sign] += 1

        for key in (
            "traffic_signals",
            "traffic_signals:direction",
            "crossing",
            "crossing:signals"
        ):
            value = t.get(key)
            if value:
                self.other[f"{key}={value}"] += 1


print("\nDang thong ke den va bien bao...")
nodes = NodeHandler()
nodes.apply_file(str(nodes_file))

# Turn restrictions
class RestrictionHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.total = 0
        self.types = Counter()
        self.modes = Counter()
        self.conditional = 0

    def relation(self, r):
        t = r.tags

        if t.get("type") != "restriction":
            return

        self.total += 1

        for key in (
            "restriction",
            "restriction:motorcar",
            "restriction:motor_vehicle",
            "restriction:conditional"
        ):
            value = t.get(key)
            if value:
                self.types[f"{key}={value}"] += 1

        if t.get("restriction:conditional"):
            self.conditional += 1

        for key in ("except", "except:motorcar"):
            value = t.get(key)
            if value:
                self.modes[f"{key}={value}"] += 1


print("\nDang thong ke quy tac cam re...")
restrictions = RestrictionHandler()
restrictions.apply_file(str(relations_file))

# Result
result = {
    "project": "HieuNav 2.0",
    "dataset": "OpenStreetMap Vietnam",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "source_file": str(SOURCE),
    "roads": {
        "total_highway_ways": roads.total,
        "named_ways": roads.named,
        "highway_types": dict(roads.highways.most_common()),
        "lane_tags": dict(roads.lanes),
        "turn_lane_tags": dict(roads.turn_lanes),
        "oneway_values": dict(roads.oneway),
        "maxspeed_values": dict(roads.maxspeed.most_common(100)),
        "access_values": dict(roads.access),
        "vehicle_access": dict(roads.vehicle_access),
        "conditional_tags": dict(roads.conditional),
        "special_features": dict(roads.special)
    },
    "traffic_nodes": {
        "extracted_nodes": nodes.total,
        "traffic_signals": nodes.signals,
        "stop_signs": nodes.stops,
        "give_way_signs": nodes.give_ways,
        "traffic_signs": dict(nodes.signs.most_common(100)),
        "other_tags": dict(nodes.other)
    },
    "turn_restrictions": {
        "total_relations": restrictions.total,
        "restriction_types": dict(restrictions.types),
        "except_modes": dict(restrictions.modes),
        "conditional_count": restrictions.conditional
    }
}

json_path = REPORTS / "osm_inventory.json"

with json_path.open("w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

# CSV export
rows = []

def flatten(prefix, data):
    if isinstance(data, dict):
        for key, value in data.items():
            flatten(f"{prefix}/{key}" if prefix else key, value)
    else:
        rows.append((prefix, str(data)))

flatten("", result)

csv_path = REPORTS / "osm_inventory.csv"

with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["metric", "value"])
    writer.writerows(rows)

# Markdown report
md_path = REPORTS / "ROAD_COVERAGE.md"

with md_path.open("w", encoding="utf-8") as f:
    f.write("# HieuNav 2.0 - Vietnam OSM Inventory\n\n")
    f.write(f"Generated: {result['generated_at']}\n\n")

    f.write("## Roads\n\n")
    f.write(f"- Total highway ways: {roads.total:,}\n")
    f.write(f"- Named ways: {roads.named:,}\n")
    f.write(f"- Ways with lane tags: {sum(roads.lanes.values()):,} tag occurrences\n\n")

    f.write("### Highway types\n\n")
    for key, value in roads.highways.most_common():
        f.write(f"- {key}: {value:,}\n")

    f.write("\n### Lane tags\n\n")
    for key, value in roads.lanes.items():
        f.write(f"- {key}: {value:,}\n")

    f.write("\n### Turn lane tags\n\n")
    for key, value in roads.turn_lanes.items():
        f.write(f"- {key}: {value:,}\n")

    f.write("\n## Traffic infrastructure\n\n")
    f.write(f"- Traffic signals: {nodes.signals:,}\n")
    f.write(f"- Stop signs: {nodes.stops:,}\n")
    f.write(f"- Give-way signs: {nodes.give_ways:,}\n")

    f.write("\n### Traffic signs\n\n")
    for key, value in nodes.signs.most_common():
        f.write(f"- {key}: {value:,}\n")

    f.write("\n## Turn restrictions\n\n")
    f.write(f"- Restriction relations: {restrictions.total:,}\n")
    f.write(f"- Conditional restrictions: {restrictions.conditional:,}\n")

    for key, value in restrictions.types.items():
        f.write(f"- {key}: {value:,}\n")

print("\n========== KET QUA ==========")
print("Road ways:", roads.total)
print("Named ways:", roads.named)
print("Ways co tag lan:", sum(roads.lanes.values()), "(tag occurrences)")
print("Traffic signals:", nodes.signals)
print("Stop signs:", nodes.stops)
print("Give way:", nodes.give_ways)
print("Traffic sign tags:", sum(nodes.signs.values()))
print("Turn restrictions:", restrictions.total)

print("\nBAO CAO DA TAO:")
print(json_path)
print(csv_path)
print(md_path)

print("\nHOAN THANH!")
