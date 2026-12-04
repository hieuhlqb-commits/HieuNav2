import osmium
from collections import defaultdict, deque
import json

PBF = "map-data/central-south/central-south.osm.pbf"
START = {827270578, 856929224, 948991587}
MAX_DEPTH = 6

MAJOR = {
    "primary", "primary_link",
    "secondary", "secondary_link",
    "tertiary", "tertiary_link",
    "trunk", "trunk_link"
}

ways = {}
node_ways = defaultdict(list)

class Handler(osmium.SimpleHandler):
    def way(self, w):
        hw = w.tags.get("highway")
        if not hw:
            return

        if hw in {"footway", "path", "cycleway", "steps", "pedestrian"}:
            return

        service = w.tags.get("service")
        if service in {"driveway", "parking_aisle", "drive-through"}:
            return

        nodes = [n.ref for n in w.nodes]
        if len(nodes) < 2:
            return

        ways[w.id] = {
            "nodes": nodes,
            "highway": hw,
            "name": w.tags.get("name"),
            "service": service,
            "access": w.tags.get("access"),
            "motor_vehicle": w.tags.get("motor_vehicle"),
            "motorcar": w.tags.get("motorcar"),
            "oneway": w.tags.get("oneway")
        }

        for n in nodes:
            node_ways[n].append(w.id)

print("Đọc mạng đường...")
Handler().apply_file(PBF)

queue = deque()
visited = set()
parent = {}

for wid in START:
    if wid in ways:
        queue.append((wid, 0))
        visited.add(wid)
        parent[wid] = None

found = []

while queue:
    wid, depth = queue.popleft()
    item = ways[wid]

    if depth > 0 and item["highway"] in MAJOR:
        path = []
        cur = wid
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        path.reverse()

        found.append({
            "major_way": wid,
            "highway": item["highway"],
            "name": item["name"],
            "depth": depth,
            "path": path
        })
        continue

    if depth >= MAX_DEPTH:
        continue

    for node in item["nodes"]:
        for nxt in node_ways[node]:
            if nxt in visited:
                continue
            visited.add(nxt)
            parent[nxt] = wid
            queue.append((nxt, depth + 1))

found.sort(key=lambda x: x["depth"])

print("\n=== ĐƯỜNG LỚN TÌM ĐƯỢC ===")
print("Số way đã khảo sát:", len(visited))
print("Số đường cấp lớn tìm được:", len(found))

for x in found[:50]:
    print(x)

with open("reports/alley_multilevel.json", "w") as f:
    json.dump(found, f, ensure_ascii=False, indent=2)

print("\nĐã lưu reports/alley_multilevel.json")
