import os
import sys
import csv
import json
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import osmium
from access_v2 import classify_car_access

PBF = "map-data/central-south/central-south.osm.pbf"
OUT = "reports"
os.makedirs(OUT, exist_ok=True)

SUMMARY = Counter()
HIGHWAYS = Counter()
EXAMPLES = []
CSV_PATH = os.path.join(OUT, "car_access_audit_v2.csv")
JSON_PATH = os.path.join(OUT, "car_access_audit_v2.json")

class Handler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.rows = 0

    def way(self, w):
        highway = w.tags.get("highway")
        if not highway:
            return

        tags = dict(w.tags)
        result = classify_car_access(tags)
        status = result["status"]

        SUMMARY[status] += 1
        HIGHWAYS[(highway, status)] += 1
        self.rows += 1

        access_tags = {
            k: v for k, v in tags.items()
            if k in {
                "access", "vehicle", "motor_vehicle", "motorcar",
                "access:conditional", "vehicle:conditional",
                "motor_vehicle:conditional", "motorcar:conditional"
            }
        }

        if status != "ALLOWED":
            row = {
                "way_id": w.id,
                "highway": highway,
                "name": w.tags.get("name", ""),
                "service": w.tags.get("service", ""),
                "status": status,
                "source": result["source"] or "",
                "value": result["value"] or "",
                "tags": json.dumps(access_tags, ensure_ascii=False)
            }
            writer.writerow(row)

            if len(EXAMPLES) < 100:
                EXAMPLES.append(row)

        if self.rows % 200000 == 0:
            print("Đã quét:", self.rows)

fields = [
    "way_id", "highway", "name", "service",
    "status", "source", "value", "tags"
]

with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    h = Handler()
    print("Bắt đầu quét:", PBF)
    h.apply_file(PBF)

report = {
    "pbf": PBF,
    "total_highway_ways": sum(SUMMARY.values()),
    "status_counts": dict(SUMMARY),
    "highway_status_counts": {
        f"{k[0]}|{k[1]}": v
        for k, v in HIGHWAYS.items()
    },
    "examples": EXAMPLES
}

with open(JSON_PATH, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print("\n=== KẾT QUẢ ACCESS V2 ===")
print("Tổng ways:", sum(SUMMARY.values()))
for k, v in SUMMARY.most_common():
    print(k, v)

print("\nCSV:", CSV_PATH)
print("JSON:", JSON_PATH)
