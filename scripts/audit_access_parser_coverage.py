import json
import sys
from pathlib import Path
from collections import Counter, defaultdict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.conditional_parser import parse_conditional

data = json.load(open(
    "reports/conditional_values_audit.json",
    encoding="utf-8"
))

ACCESS_KEYS = {
    "access:conditional",
    "vehicle:conditional",
    "motor_vehicle:conditional",
    "motorcar:conditional",
    "motorcycle:conditional",
    "hgv:conditional",
    "hgv_articulated:conditional",
    "bus:conditional",
    "psv:conditional",
    "goods:conditional",
    "taxi:conditional",
    "coach:conditional",
}

stats = defaultdict(Counter)
unsupported = []

for row in data["rows"]:
    key = row["key"]
    if key not in ACCESS_KEYS:
        continue

    value = row["value"]
    count = row["count"]

    try:
        parsed = parse_conditional(value, key)
        supported = bool(parsed.get("supported"))
        status = "SUPPORTED" if supported else "UNSUPPORTED"
        reason = parsed.get("reason", parsed.get("error", ""))
    except Exception as exc:
        status = "ERROR"
        reason = repr(exc)

    stats[key][status] += count

    if status != "SUPPORTED":
        unsupported.append({
            "count": count,
            "key": key,
            "value": value,
            "status": status,
            "reason": str(reason),
        })

print("========== COVERAGE THEO KEY ==========")
for key in sorted(stats):
    total = sum(stats[key].values())
    print(f"\n{key}: {total}")
    for status, count in stats[key].most_common():
        print(f"  {status:12} {count:6} ({count/total*100:.1f}%)")

print("\n========== CÚ PHÁP CHƯA HỖ TRỢ / LỖI ==========")
for item in sorted(unsupported, key=lambda x: -x["count"]):
    print(
        f'{item["count"]:4} | {item["status"]:12} | '
        f'{item["key"]} | {item["value"]}'
    )
    if item["reason"]:
        print("     Lý do:", item["reason"])

print("\nTổng số tag thuộc nhóm quyền lưu thông:",
      sum(sum(v.values()) for v in stats.values()))
print("Tổng số tag chưa hỗ trợ/lỗi:",
      sum(x["count"] for x in unsupported))
