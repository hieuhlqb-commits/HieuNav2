import osmium
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

PBF = "map-data/central-south/central-south.osm.pbf"
OUT = Path("reports")
OUT.mkdir(exist_ok=True)

counts = Counter()
samples = defaultdict(list)
way_count = 0

class ConditionalAudit(osmium.SimpleHandler):
    def way(self, w):
        global way_count
        way_count += 1

        for tag in w.tags:
            key = tag.k
            value = tag.v

            if key.endswith(":conditional"):
                pair = (key, value)
                counts[pair] += 1

                if len(samples[pair]) < 5:
                    samples[pair].append(w.id)

print("Đang quét PBF:", PBF)
handler = ConditionalAudit()
handler.apply_file(PBF)

rows = []
for (key, value), count in counts.most_common():
    rows.append({
        "key": key,
        "value": value,
        "count": count,
        "sample_way_ids": samples[(key, value)],
    })

csv_path = OUT / "conditional_values_audit.csv"
with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["key", "value", "count", "sample_way_ids"]
    )
    writer.writeheader()
    for row in rows:
        writer.writerow({
            **row,
            "sample_way_ids": ";".join(map(str, row["sample_way_ids"]))
        })

json_path = OUT / "conditional_values_audit.json"
json_path.write_text(
    json.dumps({
        "pbf": PBF,
        "ways_scanned": way_count,
        "conditional_tag_combinations": len(rows),
        "total_conditional_tags": sum(counts.values()),
        "rows": rows,
    }, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print("\n========== KẾT QUẢ ==========")
print("Ways đã quét:", f"{way_count:,}")
print("Tổng tag conditional:", f"{sum(counts.values()):,}")
print("Số tổ hợp key/value:", f"{len(rows):,}")

print("\n========== TOP 60 CÚ PHÁP ==========")
for row in rows[:60]:
    print(
        f'{row["count"]:>6,} | {row["key"]} | '
        f'{row["value"][:180]}'
    )

print("\nĐã lưu:")
print(csv_path)
print(json_path)
