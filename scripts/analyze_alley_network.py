import osmium
from collections import defaultdict, Counter
import json
import os

PBF = "map-data/central-south/central-south.osm.pbf"

# Các loại đường có khả năng phục vụ ô tô
ROAD_CLASSES = {
    "motorway", "motorway_link",
    "trunk", "trunk_link",
    "primary", "primary_link",
    "secondary", "secondary_link",
    "tertiary", "tertiary_link",
    "unclassified", "residential",
    "living_street", "road", "service"
}

BLOCKED = {"no", "private", "agricultural", "forestry"}
DESTINATION = {"destination", "customers"}
UNKNOWN = {"permit", "delivery", "restricted"}

ways = {}
node_to_ways = defaultdict(list)
alley_node_layers = defaultdict(set)
road_nodes = defaultdict(list)

def layer_value(tags):
    try:
        return int(tags.get("layer", "0"))
    except (ValueError, TypeError):
        return 0

def access_status(tags):
    # Ưu tiên tag cụ thể hơn tag tổng quát
    for key in ("motorcar", "motor_vehicle", "vehicle", "access"):
        value = tags.get(key)
        if not value:
            continue
        value = value.lower().strip()

        if value in BLOCKED:
            return "CAM_HOAC_HAN_CHE"
        if value in DESTINATION:
            return "CHI_DEN_DICH"
        if value in UNKNOWN:
            return "CAN_XAC_MINH"
        if value in {"yes", "permissive", "designated"}:
            return "CHO_PHEP"

    return "CHUA_RO"

class Handler(osmium.SimpleHandler):
    def way(self, w):
        hw = w.tags.get("highway")
        if not hw:
            return

        nodes = [n.ref for n in w.nodes]
        if len(nodes) < 2:
            return

        tags = w.tags
        layer = layer_value(tags)

        if tags.get("service") == "alley":
            ways[w.id] = {
                "nodes": nodes,
                "name": tags.get("name"),
                "highway": hw,
                "layer": layer,
                "access": access_status(tags),
                "width": tags.get("width"),
                "maxwidth": tags.get("maxwidth"),
                "oneway": tags.get("oneway")
            }

            for n in nodes:
                node_to_ways[n].append(w.id)
                alley_node_layers[n].add(layer)

        elif hw in ROAD_CLASSES:
            record = {
                "way_id": w.id,
                "name": tags.get("name"),
                "highway": hw,
                "service": tags.get("service"),
                "access": access_status(tags),
                "oneway": tags.get("oneway", "no"),
                "layer": layer,
                "bridge": tags.get("bridge"),
                "tunnel": tags.get("tunnel")
            }

            for n in nodes:
                road_nodes[n].append(record)

print("Đọc dữ liệu OSM...")
Handler().apply_file(PBF)

print("Số đoạn hẻm:", len(ways))
print("Số node đường có khả năng phục vụ ô tô:", len(road_nodes))

# Gom các đoạn hẻm chung node thành mạng
parent = {wid: wid for wid in ways}

def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

for node, ids in node_to_ways.items():
    for wid in ids[1:]:
        union(ids[0], wid)

groups = defaultdict(list)
for wid in ways:
    groups[find(wid)].append(wid)

results = []
summary = Counter()

for root, ids in groups.items():
    nodes = set()
    names = set()
    exits = {}

    for wid in ids:
        item = ways[wid]
        nodes.update(item["nodes"])

        if item["name"]:
            names.add(item["name"])

    for node in nodes:
        connected_roads = road_nodes.get(node, [])
        if not connected_roads:
            continue

        alley_layers = alley_node_layers[node]
        valid_roads = []

        for road in connected_roads:
            # Không tính kết nối nếu hai đường có layer khác nhau
            if road["layer"] not in alley_layers:
                continue

            valid_roads.append(road)

        if valid_roads:
            exits[node] = valid_roads

    exit_details = []
    blocked = []
    destination_only = []
    uncertain = []

    for node, roads in exits.items():
        for road in roads:
            detail = {
                "node_id": node,
                "way_id": road["way_id"],
                "name": road["name"],
                "highway": road["highway"],
                "service": road["service"],
                "access": road["access"],
                "oneway": road["oneway"],
                "layer": road["layer"]
            }

            exit_details.append(detail)

            if road["access"] == "CAM_HOAC_HAN_CHE":
                blocked.append(detail)
            elif road["access"] == "CHI_DEN_DICH":
                destination_only.append(detail)
            elif road["access"] == "CAN_XAC_MINH":
                uncertain.append(detail)

    if len(exits) >= 2:
        status = "CO_TU_2_DIEM_NOI"
    elif len(exits) == 1:
        status = "CO_1_DIEM_NOI"
    else:
        status = "CHUA_TIM_THAY_DIEM_NOI"

    summary[status] += 1

    results.append({
        "status": status,
        "way_count": len(ids),
        "node_count": len(nodes),
        "exit_count": len(exits),
        "road_connection_count": len(exit_details),
        "blocked_connections": len(blocked),
        "destination_connections": len(destination_only),
        "uncertain_connections": len(uncertain),
        "names": sorted(names)[:20],
        "exit_roads": exit_details[:100],
        "blocked_exits": blocked[:50],
        "destination_exits": destination_only[:50],
        "unknown_exits": uncertain[:50],
        "sample_way_ids": ids[:20]
    })

results.sort(
    key=lambda x: (-x["way_count"], x["status"])
)

os.makedirs("reports", exist_ok=True)

with open("reports/alley_network_v2.json", "w") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("\n=== KẾT QUẢ MẠNG HẺM V2 ===")
for key, value in summary.items():
    print(key, ":", value)

print("\nĐã lưu reports/alley_network_v2.json")

print("\n=== 20 MẠNG HẺM LỚN NHẤT ===")
for item in results[:20]:
    print({
        "status": item["status"],
        "ways": item["way_count"],
        "nodes": item["node_count"],
        "exits": item["exit_count"],
        "blocked": item["blocked_connections"],
        "unknown": item["uncertain_connections"],
        "names": item["names"][:5]
    })
