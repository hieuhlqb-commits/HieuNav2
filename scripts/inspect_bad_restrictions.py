import osmium

PBF = "map-data/osm/vietnam-latest.osm.pbf"

TARGETS = {8046323, 19260728, 21451629}
relations = {}
needed_ways = set()
way_nodes = {}

class RelationReader(osmium.SimpleHandler):
    def relation(self, r):
        if int(r.id) not in TARGETS:
            return

        members = [
            {"type": str(m.type), "ref": int(m.ref), "role": m.role}
            for m in r.members
        ]

        relations[int(r.id)] = {
            "tags": {k: v for k, v in r.tags},
            "members": members
        }

        for m in members:
            if m["type"] == "w":
                needed_ways.add(m["ref"])

class WayReader(osmium.SimpleHandler):
    def way(self, w):
        if int(w.id) in needed_ways:
            way_nodes[int(w.id)] = [int(n.ref) for n in w.nodes]

print("Reading target relations...")
RelationReader().apply_file(PBF)

print("Reading referenced ways...")
WayReader().apply_file(PBF)

for rid, rel in relations.items():
    print("\n" + "=" * 60)
    print("RELATION:", rid)
    print("TAGS:", rel["tags"])

    members = rel["members"]

    for i, m in enumerate(members):
        print(f"\nMember {i}: {m}")

        if m["type"] == "w":
            nodes = way_nodes.get(m["ref"])
            if nodes is None:
                print("  WAY NOT FOUND")
            else:
                print("  NODE COUNT:", len(nodes))
                print("  FIRST NODE:", nodes[0] if nodes else None)
                print("  LAST NODE:", nodes[-1] if nodes else None)

    print("\nWAY INTERSECTIONS IN MEMBER ORDER:")
    for i, a in enumerate(members):
        if a["type"] != "w":
            continue
        na = set(way_nodes.get(a["ref"], []))

        for b in members[i+1:]:
            if b["type"] != "w":
                continue
            nb = set(way_nodes.get(b["ref"], []))
            common = na & nb
            print(
                f"  {a['role']} {a['ref']} <-> "
                f"{b['role']} {b['ref']}: "
                f"{len(common)} common nodes "
                f"{sorted(common)[:10]}"
            )

print("\nINSPECTION COMPLETE")
