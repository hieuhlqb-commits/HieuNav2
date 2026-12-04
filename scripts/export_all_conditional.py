import osmium
import csv
from pathlib import Path

PBF = "map-data/osm/vietnam-latest.osm.pbf"
OUT = "reports/conditional_restrictions_full.csv"

rows = []

class Handler(osmium.SimpleHandler):
    def relation(self, r):
        tags = {t.k: t.v for t in r.tags}

        is_restriction = (
            tags.get("type") == "restriction"
            or any(k.startswith("restriction") for k in tags)
        )
        if not is_restriction:
            return

        for key, value in tags.items():
            if key.endswith(":conditional"):
                rows.append({
                    "relation_id": r.id,
                    "key": key,
                    "value": value
                })

Path("reports").mkdir(exist_ok=True)
Handler().apply_file(PBF)

with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=["relation_id", "key", "value"]
    )
    writer.writeheader()
    writer.writerows(rows)

print("FULL CONDITIONAL EXPORT")
print("Total conditional tags:", len(rows))
print("Unique relations:", len(set(r["relation_id"] for r in rows)))
print("Report:", OUT)
