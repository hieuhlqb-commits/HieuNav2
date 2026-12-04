import osmium
from collections import defaultdict
import json

PBF = "map-data/central-south/central-south.osm.pbf"
TARGET_WAYS = {948991587, 827270578, 856929224}

target_nodes = set()
target_info = {}
connections = defaultdict(list)

class FirstPass(osmium.SimpleHandler):
    def way(self, w):
        if w.id not in TARGET_WAYS:
            return
        refs = [n.ref for n in w.nodes]
        target_nodes.update(refs)
        target_info[w.id] = {
            "nodes": refs,
            "highway": w.tags.get("highway"),
            "name": w.tags.get("name")
        }

print("BƯỚC 1: Lấy toàn bộ node của 3 tuyến...")
FirstPass().apply_file(PBF)

print("Tổng node cần truy vết:", len(target_nodes))

class SecondPass(osmium.SimpleHandler):
    def way(self, w):
        if w.id in TARGET_WAYS:
            return

        matched = target_nodes.intersection(n.ref for n in w.nodes)
        if not matched:
            return

        item = {
            "way_id": w.id,
            "highway": w.tags.get("highway"),
            "name": w.tags.get("name"),
            "service": w.tags.get("service"),
            "access": w.tags.get("access"),
            "motor_vehicle": w.tags.get("motor_vehicle"),
            "motorcar": w.tags.get("motorcar"),
            "oneway": w.tags.get("oneway"),
            "bridge": w.tags.get("bridge"),
            "tunnel": w.tags.get("tunnel"),
            "layer": w.tags.get("layer"),
            "matched_nodes": sorted(matched)
        }

        for node in matched:
            connections[node].append(item)

print("BƯỚC 2: Tìm các way giao với 3 tuyến...")
SecondPass().apply_file(PBF)

results = {
    "target_ways": target_info,
    "connections": {
        str(node): items for node, items in connections.items()
    }
}

with open("reports/alley_trace_connections.json", "w") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("\n=== KẾT QUẢ ===")
for wid, info in target_info.items():
    print("\nWAY", wid, info["highway"], info["name"])
    count = 0
    for node in info["nodes"]:
        for road in connections.get(node, []):
            print("NODE", node, "=>", road["way_id"],
                  road["highway"], road["name"],
                  "service=", road["service"])
            count += 1
    print("Số kết nối:", count)

print("\nĐã lưu reports/alley_trace_connections.json")
