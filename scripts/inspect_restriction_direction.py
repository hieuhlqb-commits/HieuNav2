import osmium

from restriction_direction import (
    find_directed_via_chain,
    check_via_node_direction,
)

PBF = "map-data/osm/vietnam-latest.osm.pbf"
TARGETS = {8046323, 19260728, 21451629}

relations = {}
needed_ways = set()


class RelationReader(osmium.SimpleHandler):
    def relation(self, r):
        if r.id not in TARGETS:
            return

        tags = {k: v for k, v in r.tags}
        members = [
            {"type": str(m.type), "ref": int(m.ref), "role": m.role}
            for m in r.members
        ]

        relations[r.id] = {"tags": tags, "members": members}

        for m in members:
            if m["type"] == "w":
                needed_ways.add(m["ref"])


RelationReader().apply_file(PBF)

ways = {}


class WayReader(osmium.SimpleHandler):
    def way(self, w):
        if w.id in needed_ways:
            ways[w.id] = {
                "nodes": [int(n.ref) for n in w.nodes],
                "tags": {k: v for k, v in w.tags}
            }


WayReader().apply_file(PBF)


print("HIEUNAV - DIRECTED RESTRICTION CHECK")

for rid, rel in relations.items():
    members = rel["members"]

    froms = [m for m in members if m["role"] == "from"]
    vias = [m for m in members if m["role"] == "via"]
    tos = [m for m in members if m["role"] == "to"]

    print("\n" + "=" * 55)
    print("RELATION:", rid)
    print("TAGS:", rel["tags"])

    if len(froms) != 1 or len(tos) != 1 or not vias:
        print("RESULT: STRUCTURALLY_INCOMPLETE")
        continue

    from_way = ways.get(froms[0]["ref"])
    to_way = ways.get(tos[0]["ref"])

    if not from_way or not to_way:
        print("RESULT: WAY_NOT_FOUND")
        continue

    if all(v["type"] == "n" for v in vias):
        results = [
            check_via_node_direction(
                from_way, v["ref"], to_way
            )
            for v in vias
        ]

        for result in results:
            print("VIA NODE RESULT:", result)

        print(
            "RESULT:",
            "DIRECTION_OK"
            if all(ok for ok, _ in results)
            else "DIRECTION_REVIEW_REQUIRED"
        )

    elif all(v["type"] == "w" for v in vias):
        via_ways = [ways.get(v["ref"]) for v in vias]

        if any(w is None for w in via_ways):
            print("RESULT: VIA_WAY_NOT_FOUND")
            continue

        ok = find_directed_via_chain(
            from_way, via_ways, to_way
        )

        print("DIRECTED CHAIN:", ok)
        print(
            "RESULT:",
            "DIRECTION_OK" if ok else "DIRECTION_REVIEW_REQUIRED"
        )

    else:
        print("RESULT: MIXED_VIA_UNSUPPORTED")

print("\nDIRECTED CHECK COMPLETE")
