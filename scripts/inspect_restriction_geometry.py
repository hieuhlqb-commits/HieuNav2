import osmium

PBF = "map-data/osm/vietnam-latest.osm.pbf"

TARGET_RELATIONS = {8046323, 19260728, 21451629}

relations = {}
needed_ways = set()
needed_nodes = set()

class RelationReader(osmium.SimpleHandler):
    def relation(self, r):
        if r.id not in TARGET_RELATIONS:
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
            elif m["type"] == "n":
                needed_nodes.add(m["ref"])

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

print("HIEUNAV - GEOMETRY DIAGNOSTIC")

for rid, rel in relations.items():
    print("\n" + "=" * 55)
    print("RELATION:", rid)
    print("TAGS:", rel["tags"])

    for m in rel["members"]:
        if m["type"] == "n":
            print("VIA NODE:", m["ref"])
            continue

        wid = m["ref"]
        way = ways.get(wid)

        if not way:
            print("WAY NOT FOUND:", wid)
            continue

        nodes = way["nodes"]
        print("\nWAY:", wid, "| ROLE:", m["role"])
        print("NODE COUNT:", len(nodes))
        print("FIRST/LAST:", nodes[0], nodes[-1])
        print("TAGS:", way["tags"])

        if m["role"] == "via":
            print("ALL NODES:", nodes)

        if m["role"] in ("from", "to"):
            print("NODE SEQUENCE:", nodes)

    print("\nSHARED ENDPOINTS:")
    froms = [m for m in rel["members"] if m["role"] == "from"]
    tos = [m for m in rel["members"] if m["role"] == "to"]

    if froms and tos:
        a = ways.get(froms[0]["ref"], {}).get("nodes", [])
        b = ways.get(tos[0]["ref"], {}).get("nodes", [])
        print("FROM/TO:", sorted(set(a) & set(b)))

    for m in rel["members"]:
        if m["type"] == "n" and m["role"] == "via":
            node = m["ref"]
            a = ways.get(froms[0]["ref"], {}).get("nodes", []) if froms else []
            b = ways.get(tos[0]["ref"], {}).get("nodes", []) if tos else []
            print(
                "VIA NODE MEMBERSHIP:",
                node,
                "| in FROM:", node in a,
                "| in TO:", node in b
            )
