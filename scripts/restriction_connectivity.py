#!/usr/bin/env python3
import osmium
from restriction_geometry import via_way_chain_connected, restriction_value
import csv
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
PBF = ROOT / "map-data/osm/vietnam-latest.osm.pbf"
OUT = ROOT / "reports"
OUT.mkdir(exist_ok=True)

if not PBF.exists():
    raise SystemExit(f"Missing PBF: {PBF}")

relations = []
needed_ways = set()


class RelationReader(osmium.SimpleHandler):
    def relation(self, r):
        tags = {k: v for k, v in r.tags}
        if tags.get("type") != "restriction":
            return

        members = [
            {"type": str(m.type), "ref": int(m.ref), "role": m.role}
            for m in r.members
        ]

        relations.append({
            "relation_id": int(r.id),
            "tags": tags,
            "members": members
        })

        for m in members:
            if m["type"] == "w" and m["role"] in ("from", "via", "to"):
                needed_ways.add(m["ref"])


print("HIEUNAV 2.0 - RESTRICTION CONNECTIVITY AUDIT")
print("[1/2] Reading restriction relations...")
RelationReader().apply_file(str(PBF))

print("Restrictions:", len(relations))
print("Referenced ways:", len(needed_ways))


way_nodes = {}


class WayReader(osmium.SimpleHandler):
    def way(self, w):
        wid = int(w.id)
        if wid in needed_ways:
            way_nodes[wid] = [int(n.ref) for n in w.nodes]


print("[2/2] Reading referenced ways and their nodes...")
WayReader().apply_file(str(PBF))

print("Ways found:", len(way_nodes))


def inspect_relation(rel):
    members = rel["members"]

    froms = [m for m in members if m["role"] == "from"]
    vias = [m for m in members if m["role"] == "via"]
    tos = [m for m in members if m["role"] == "to"]

    if len(froms) != 1 or len(tos) != 1 or not vias:
        return ["STRUCTURALLY_INCOMPLETE"]

    if froms[0]["type"] != "w" or tos[0]["type"] != "w":
        return ["INVALID_FROM_TO_TYPE"]

    if any(v["type"] not in ("n", "w") for v in vias):
        return ["INVALID_VIA_TYPE"]

    from_id = froms[0]["ref"]
    to_id = tos[0]["ref"]

    if from_id not in way_nodes:
        return ["FROM_WAY_NOT_FOUND"]

    if to_id not in way_nodes:
        return ["TO_WAY_NOT_FOUND"]

    for v in vias:
        if v["type"] == "w" and v["ref"] not in way_nodes:
            return ["VIA_WAY_NOT_FOUND"]

    # Một via node: phải thuộc cả from và to.
    if all(v["type"] == "n" for v in vias):
        flags = []
        from_set = set(way_nodes[from_id])
        to_set = set(way_nodes[to_id])

        for v in vias:
            node = v["ref"]
            if node not in from_set:
                flags.append("VIA_NODE_NOT_IN_FROM")
            if node not in to_set:
                flags.append("VIA_NODE_NOT_IN_TO")

        return flags or ["CONNECTED"]

    # Chỉ có via ways: tìm chuỗi hình học không phụ thuộc
    # thứ tự thành viên và cho phép đảo chiều từng way.
    if all(v["type"] == "w" for v in vias):
        via_nodes = [way_nodes[v["ref"]] for v in vias]

        connected = via_way_chain_connected(
            way_nodes[from_id],
            via_nodes,
            way_nodes[to_id]
        )

        return ["CONNECTED"] if connected else [
            "DISCONNECTED_VIA_WAY_CHAIN"
        ]

    # Cấu trúc kết hợp via node và via way chưa xử lý.
    return ["MIXED_VIA_UNSUPPORTED"]


results = []
counts = Counter()

for rel in relations:
    flags = inspect_relation(rel)

    for flag in flags:
        counts[flag] += 1

    results.append({
        "relation_id": rel["relation_id"],
        "restriction": restriction_value(rel["tags"]),
        "flags": ";".join(flags),
        "members": str(rel["members"])
    })

csv_path = OUT / "restriction_connectivity.csv"

with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["relation_id", "restriction", "flags", "members"]
    )
    writer.writeheader()
    writer.writerows(results)

connected = counts["CONNECTED"]
incomplete = counts["STRUCTURALLY_INCOMPLETE"]
not_connected = sum(
    count for flag, count in counts.items()
    if flag.startswith("DISCONNECTED")
    or flag.startswith("VIA_NODE_NOT")
)
unsupported = counts["MIXED_VIA_UNSUPPORTED"]

md_path = OUT / "RESTRICTION_CONNECTIVITY.md"

with md_path.open("w", encoding="utf-8") as f:
    f.write("# HieuNav 2.0 - Restriction Connectivity Audit\n\n")
    f.write(f"Generated: {datetime.now(timezone.utc).isoformat()}\n\n")
    f.write(f"- Total relations: {len(relations)}\n")
    f.write(f"- Referenced ways found: {len(way_nodes)}/{len(needed_ways)}\n")
    f.write(f"- Connected: {connected}\n")
    f.write(f"- Structurally incomplete: {incomplete}\n")
    f.write(f"- Geometry disconnections: {not_connected}\n")
    f.write(f"- Unsupported mixed via: {unsupported}\n\n")
    f.write("## Detailed flags\n\n")

    for flag, count in sorted(counts.items()):
        f.write(f"- {flag}: {count}\n")

print("\n========== CONNECTIVITY RESULTS ==========")
print("Total relations:", len(relations))
print("Referenced ways found:", len(way_nodes), "/", len(needed_ways))

for flag, count in sorted(counts.items()):
    print(f"{flag}: {count}")

print("\nReports created:")
print(csv_path)
print(md_path)
print("CONNECTIVITY AUDIT COMPLETE")
