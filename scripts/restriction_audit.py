#!/usr/bin/env python3
import osmium
import csv
import json
import re
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
PBF = ROOT / "map-data/osm/vietnam-latest.osm.pbf"
OUT = ROOT / "reports"

OUT.mkdir(exist_ok=True)

if not PBF.exists():
    raise SystemExit(f"Missing PBF: {PBF}")

stats = Counter()
issues = []
restrictions = []
conditional_ways = []

EXPECTED_ROLES = {"from", "to", "via"}

def check_condition(value):
    """
    Heuristic validation of OSM conditional expressions.
    Does not attempt to fully parse the OSM opening-hours grammar.
    """
    flags = []

    if not value or not value.strip():
        return ["EMPTY_CONDITION"]

    if "@" not in value:
        flags.append("MISSING_AT_SEPARATOR")

    if value.count("(") != value.count(")"):
        flags.append("UNBALANCED_PARENTHESES")

    if re.search(r"\d{1,2}:\d{2}:\d{2}", value):
        flags.append("UNUSUAL_TIME_FORMAT")

    if re.search(r"@\s*\)", value):
        flags.append("EMPTY_EXPRESSION")

    # Validate actual HH:MM time values.
    # Supports multiple ranges, commas, semicolons and whitespace.
    time_pattern = re.compile(
        r"(?<!\d)(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})(?!\d)"
    )

    for match in time_pattern.finditer(value):
        h1, m1, h2, m2 = map(int, match.groups())

        if m1 > 59 or m2 > 59:
            flags.append("MINUTE_OUT_OF_RANGE")

        if h1 > 23 or h2 > 24:
            flags.append("HOUR_OUT_OF_RANGE")

        # 24:00 is only accepted as an interval endpoint.
        if h1 == 24 or (h2 == 24 and m2 != 0):
            flags.append("HOUR_OUT_OF_RANGE")

    return sorted(set(flags))

class Audit(osmium.SimpleHandler):
    def relation(self, r):
        tags = {k: v for k, v in r.tags}
        if tags.get("type") != "restriction":
            return

        stats["total_relations"] += 1

        members = list(r.members)
        role_counts = Counter(m.role for m in members)

        from_count = role_counts["from"]
        to_count = role_counts["to"]
        via_count = role_counts["via"]

        member_info = [
            {
                "type": str(m.type),
                "ref": int(m.ref),
                "role": m.role
            }
            for m in members
        ]

        flags = []

        if from_count == 0:
            flags.append("MISSING_FROM")
        elif from_count > 1:
            flags.append("MULTIPLE_FROM")

        if to_count == 0:
            flags.append("MISSING_TO")
        elif to_count > 1:
            flags.append("MULTIPLE_TO")

        if via_count == 0:
            flags.append("MISSING_VIA")

        if any(m.role not in EXPECTED_ROLES for m in members):
            flags.append("UNEXPECTED_MEMBER_ROLE")

        # Only report wrong member type when the role exists.
        # Missing roles are already reported separately.
        if from_count and not any(
            m.role == "from" and str(m.type) == "w"
            for m in members
        ):
            flags.append("FROM_NOT_WAY")

        if to_count and not any(
            m.role == "to" and str(m.type) == "w"
            for m in members
        ):
            flags.append("TO_NOT_WAY")

        if via_count:
            via_types = [
                str(m.type) for m in members if m.role == "via"
            ]
            if any(t not in ("n", "w") for t in via_types):
                flags.append("UNEXPECTED_VIA_TYPE")

        restriction_keys = [
            "restriction",
            "restriction:motorcar",
            "restriction:motor_vehicle",
            "restriction:bus",
            "restriction:hgv",
            "restriction:conditional",
            "restriction:motorcar:conditional",
            "restriction:motor_vehicle:conditional"
        ]

        values = {
            k: tags[k] for k in restriction_keys if k in tags
        }

        for key, value in values.items():
            if "conditional" in key:
                condition_flags = check_condition(value)
                for flag in condition_flags:
                    flags.append(f"{key}:{flag}")

        if not any(k.startswith("restriction") for k in tags):
            flags.append("MISSING_RESTRICTION_VALUE")

        for flag in flags:
            stats[flag] += 1

        if flags:
            stats["relations_with_flags"] += 1
            issues.append({
                "relation_id": int(r.id),
                "flags": sorted(set(flags)),
                "tags": tags,
                "members": member_info
            })

        for key in values:
            stats[f"tag:{key}"] += 1

        restrictions.append({
            "relation_id": int(r.id),
            "restriction_tags": values,
            "member_count": len(members),
            "from_count": from_count,
            "via_count": via_count,
            "to_count": to_count,
            "flags": sorted(set(flags))
        })


class WayAudit(osmium.SimpleHandler):
    def way(self, w):
        tags = {k: v for k, v in w.tags}

        keys = [
            "access:conditional",
            "vehicle:conditional",
            "motor_vehicle:conditional",
            "motorcar:conditional",
            "hgv:conditional",
            "bus:conditional",
            "oneway:conditional",
            "maxspeed:conditional"
        ]

        found = {}

        for key in keys:
            if key not in tags:
                continue

            value = tags[key]
            found[key] = value
            stats[f"way_tag:{key}"] += 1

            for flag in check_condition(value):
                stats[f"way:{key}:{flag}"] += 1

        if found:
            conditional_ways.append({
                "way_id": int(w.id),
                "highway": tags.get("highway", ""),
                "name": tags.get("name", ""),
                "conditions": found
            })


print("HIEUNAV 2.0 - RESTRICTION QUALITY AUDIT")
print("Reading:", PBF)
print("Start:", datetime.now().isoformat())

print("\n[1/2] Auditing restriction relations...")
Audit().apply_file(str(PBF))

print("[2/2] Auditing conditional road tags...")
WayAudit().apply_file(str(PBF))

result = {
    "project": "HieuNav 2.0",
    "dataset": "OpenStreetMap Vietnam",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "total_restriction_relations": stats["total_relations"],
    "relations_with_flags": stats["relations_with_flags"],
    "conditional_ways": len(conditional_ways),
    "statistics": dict(stats),
    "issues": issues,
    "restrictions": restrictions,
    "conditional_ways": conditional_ways
}

json_path = OUT / "restriction_audit.json"

with json_path.open("w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

csv_path = OUT / "restriction_issues.csv"

with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow([
        "relation_id", "flags", "restriction_tags", "members"
    ])

    for item in issues:
        writer.writerow([
            item["relation_id"],
            ";".join(item["flags"]),
            json.dumps(item["tags"], ensure_ascii=False),
            json.dumps(item["members"], ensure_ascii=False)
        ])

ways_path = OUT / "conditional_ways.csv"

with ways_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["way_id", "highway", "name", "conditions"])

    for item in conditional_ways:
        writer.writerow([
            item["way_id"],
            item["highway"],
            item["name"],
            json.dumps(item["conditions"], ensure_ascii=False)
        ])

summary_path = OUT / "RESTRICTION_AUDIT.md"

with summary_path.open("w", encoding="utf-8") as f:
    f.write("# HieuNav 2.0 - Restriction Quality Audit\n\n")
    f.write(f"Generated: {result['generated_at']}\n\n")
    f.write(f"- Total restriction relations: {stats['total_relations']}\n")
    f.write(f"- Relations with flags: {stats['relations_with_flags']}\n")
    f.write(f"- Ways with conditional tags: {len(conditional_ways)}\n\n")
    f.write("## Quality flags\n\n")

    for key, value in sorted(stats.items()):
        if key.startswith("tag:") or key.startswith("way_tag:"):
            continue
        f.write(f"- {key}: {value}\n")

print("\n========== AUDIT RESULTS ==========")
print("Restriction relations:", stats["total_relations"])
print("Relations with flags:", stats["relations_with_flags"])
print("Conditional ways:", len(conditional_ways))

print("\nQuality flags:")
for key, value in sorted(stats.items()):
    if key.startswith("MISSING_") or key.startswith("MULTIPLE_") \
       or key.startswith("UNEXPECTED_") or key.startswith("way:"):
        print(f"  {key}: {value}")

print("\nReports created:")
print(json_path)
print(csv_path)
print(ways_path)
print(summary_path)
print("\nAUDIT COMPLETE")
