import csv
from collections import Counter
from conditional_parser import parse_conditional

INPUT = "reports/conditional_restrictions_full.csv"
OUTPUT = "reports/conditional_parser_audit.csv"

counts = Counter()
results = []

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        parsed = parse_conditional(row["value"], row["key"])
        status = "SUPPORTED" if parsed["supported"] else parsed["reason"]
        counts[status] += 1

        results.append({
            "relation_id": row["relation_id"],
            "tag": row["key"],
            "value": row["value"],
            "status": status,
            "action": parsed.get("action", ""),
            "vehicle": parsed.get("vehicle", ""),
            "condition_type": parsed.get("condition_type", "")
        })

with open(OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("CONDITIONAL PARSER AUDIT")
print("Total samples:", len(results))
for key, value in counts.items():
    print(key, ":", value)

print("\nUnsupported samples:")
for r in results:
    if r["status"] != "SUPPORTED":
        print(r["relation_id"], "|", r["tag"], "|", r["value"], "|", r["status"])

print("\nReport:", OUTPUT)
