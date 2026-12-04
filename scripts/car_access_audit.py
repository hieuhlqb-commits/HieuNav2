import osmium
import json
import csv
import re
from collections import Counter, defaultdict

PBF = "map-data/central-south/central-south.osm.pbf"
OUT = "reports"
MIN_WIDTH = 4.0

# Thứ tự ưu tiên quyền truy cập cho ô tô
ACCESS_KEYS = [
    "motorcar",
    "motor_vehicle",
    "vehicle",
    "access"
]

BLOCKED = {"no", "private"}
DESTINATION = {"destination"}
RESTRICTED = {
    "permit", "customers", "delivery",
    "agricultural", "forestry"
}
ALLOWED = {
    "yes", "permissive", "designated",
    "official", "public"
}

def parse_width(value):
    if not value:
        return None

    s = value.strip().lower().replace(",", ".")
    s = s.replace("meters", "m").replace("meter", "m")

    # Dạng feet: 12' hoặc 12 ft
    ft = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:ft|')\s*", s)
    if ft:
        return float(ft.group(1)) * 0.3048

    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(m)?\s*", s)
    if not m:
        return None

    result = float(m.group(1))

    # Loại giá trị bất thường, không tự đoán đơn vị
    if result <= 0 or result > 100:
        return None

    return result


def access_result(tags):
    for key in ACCESS_KEYS:
        value = tags.get(key)
        if not value:
            continue

        values = {x.strip().lower() for x in value.split(";")}

        if values & BLOCKED:
            return "CAM_O_TO", key, value

        if values & DESTINATION:
            return "CHI_DEN_DICH", key, value

        if values & RESTRICTED:
            return "CAN_XAC_MINH", key, value

        if values & ALLOWED:
            return "CHO_PHEP", key, value

        return "CAN_XAC_MINH", key, value

    return "CHUA_RO", "", ""


stats = Counter()
highway_stats = defaultdict(Counter)
examples = defaultdict(list)
rows = []

class Handler(osmium.SimpleHandler):
    def way(self, w):
        tags = {k: v for k, v in w.tags}
        hw = tags.get("highway")

        if not hw:
            return

        stats["total"] += 1
        highway_stats[hw]["total"] += 1

        status, access_key, access_value = access_result(tags)

        width = parse_width(tags.get("width"))
        maxwidth = parse_width(tags.get("maxwidth"))
        est_width = parse_width(tags.get("est_width"))

        if status == "CAM_O_TO":
            category = "CAM_O_TO"
        elif status == "CHI_DEN_DICH":
            category = "CHI_DEN_DICH"
        elif status == "CAN_XAC_MINH":
            category = "CAN_XAC_MINH"
        elif maxwidth is not None and maxwidth < MIN_WIDTH:
            category = "GIOI_HAN_CHIEU_RONG"
        elif width is not None and width < MIN_WIDTH:
            category = "DUOI_4M"
        elif width is None and est_width is None:
            category = "THIEU_DU_LIEU"
        else:
            category = "CHUA_XAC_NHAN"

        if tags.get("service") == "alley":
            stats["alley"] += 1
        if tags.get("service") == "driveway":
            stats["driveway"] += 1

        if width is not None:
            stats["co_width"] += 1
            if width < MIN_WIDTH:
                stats["width_duoi_4m"] += 1

        if maxwidth is not None and maxwidth < MIN_WIDTH:
            stats["maxwidth_duoi_4m"] += 1

        if status != "CHUA_RO":
            stats["co_tag_quyen"] += 1

        stats[category] += 1
        highway_stats[hw][category] += 1

        row = {
            "way_id": w.id,
            "highway": hw,
            "name": tags.get("name", ""),
            "service": tags.get("service", ""),
            "status": category,
            "access_status": status,
            "access_key": access_key,
            "access_value": access_value,
            "width": tags.get("width", ""),
            "maxwidth": tags.get("maxwidth", ""),
            "est_width": tags.get("est_width", ""),
            "lanes": tags.get("lanes", ""),
            "oneway": tags.get("oneway", ""),
            "surface": tags.get("surface", "")
        }
        rows.append(row)

        if len(examples[category]) < 20:
            examples[category].append(row)

print("Đang quét dữ liệu OSM...")
Handler().apply_file(PBF)

print("\n=== TỔNG QUAN ===")
for key, value in stats.most_common():
    print(key, ":", value)

print("\n=== THEO LOẠI ĐƯỜNG ===")
for hw, count in sorted(highway_stats.items()):
    print(hw, dict(count))

with open(f"{OUT}/car_access_audit.json", "w") as f:
    json.dump({
        "threshold_width_m": MIN_WIDTH,
        "summary": dict(stats),
        "by_highway": {
            k: dict(v) for k, v in highway_stats.items()
        },
        "examples": dict(examples)
    }, f, ensure_ascii=False, indent=2)

with open(f"{OUT}/car_access_audit.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print("\nĐã lưu:")
print("reports/car_access_audit.json")
print("reports/car_access_audit.csv")
