import osmium
import csv
from collections import Counter, defaultdict
from pathlib import Path

PBF = Path("map-data/osm/vietnam-latest.osm.pbf")
OUT = Path("reports")
OUT.mkdir(exist_ok=True)

counts = Counter()
examples = defaultdict(list)
total = 0

class Handler(osmium.SimpleHandler):
    def relation(self, r):
        global total

        tags = {k: v for k, v in r.tags}

        if tags.get("type") != "restriction":
            return

        total += 1

        for key, value in tags.items():
            if "conditional" in key:
                counts[key] += 1

                if len(examples[key]) < 30:
                    examples[key].append({
                        "relation_id": int(r.id),
                        "key": key,
                        "value": value,
                        "restriction": tags.get("restriction", ""),
                        "except": tags.get("except", "")
                    })

Handler().apply_file(str(PBF))

csv_path = OUT / "conditional_restrictions.csv"

with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "relation_id", "key", "value",
            "restriction", "except"
        ]
    )
    writer.writeheader()

    for key in sorted(examples):
        writer.writerows(examples[key])

print("TOTAL RESTRICTIONS:", total)
print("\nCONDITIONAL TAG COUNTS:")

for key, count in counts.most_common():
    print(f"{key}: {count}")

print("\nUNIQUE CONDITIONAL KEYS:", len(counts))
print("REPORT:", csv_path)
