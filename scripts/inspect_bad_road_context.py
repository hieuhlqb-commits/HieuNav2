import osmium

PBF = "map-data/osm/vietnam-latest.osm.pbf"
TARGET_RELATIONS = {16054024, 16640094}

TARGET_WAYS = set()
TARGET_NODES = set()

class RelationCollector(osmium.SimpleHandler):
    def relation(self, r):
        if r.id not in TARGET_RELATIONS:
            return

        for m in r.members:
            if m.type == "w":
                TARGET_WAYS.add(m.ref)
            elif m.type == "n":
                TARGET_NODES.add(m.ref)

class ContextCollector(osmium.SimpleHandler):
    def way(self, w):
        if w.id not in TARGET_WAYS:
            return

        print("\nWAY:", w.id)
        for t in w.tags:
            print(" ", t.k, "=", t.v)
        print(" NODES:", [n.ref for n in w.nodes])

    def node(self, n):
        if n.id not in TARGET_NODES:
            return

        print("\nVIA NODE:", n.id)
        if n.location.valid():
            print(" COORD:", n.location.lat, n.location.lon)

        for t in n.tags:
            print(" ", t.k, "=", t.v)

print("PASS 1: Collect relation members")
RelationCollector().apply_file(PBF)

print("TARGET WAYS:", sorted(TARGET_WAYS))
print("TARGET NODES:", sorted(TARGET_NODES))

print("\nPASS 2: Read way and node details")
ContextCollector().apply_file(PBF, locations=True)

print("\nDONE")
