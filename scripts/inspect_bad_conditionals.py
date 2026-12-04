import osmium

TARGETS = {16054024, 16640094}

class Handler(osmium.SimpleHandler):
    def relation(self, r):
        if r.id not in TARGETS:
            return

        print("\n" + "=" * 60)
        print("RELATION:", r.id)

        for t in r.tags:
            print("TAG:", t.k, "=", t.v)

        print("MEMBERS:")
        for m in r.members:
            print(m.type, m.ref, "role=", m.role)

Handler().apply_file("map-data/osm/vietnam-latest.osm.pbf")
