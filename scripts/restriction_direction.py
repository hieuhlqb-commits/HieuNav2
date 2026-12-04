def effective_oneway(tags):
    """Đọc chiều đường cơ bản từ OSM."""
    value = tags.get("oneway", "").strip().lower()

    if value in ("yes", "1", "true"):
        return "forward"

    if value in ("-1", "reverse"):
        return "backward"

    if value in ("no", "0", "false"):
        return "both"

    # Roundabout mặc định được coi là một chiều nếu
    # không có khai báo oneway rõ ràng.
    if tags.get("junction") == "roundabout":
        return "forward"

    return "both"


def can_approach(nodes, junction, tags):
    """Có thể đi từ phần đường trước tới nút giao không?"""
    direction = effective_oneway(tags)
    indexes = [i for i, n in enumerate(nodes) if n == junction]

    if not indexes:
        return False

    if direction == "both":
        return True

    if direction == "forward":
        return any(i > 0 for i in indexes)

    if direction == "backward":
        return any(i < len(nodes) - 1 for i in indexes)

    return False


def can_depart(nodes, junction, tags):
    """Có thể đi từ nút giao ra phần đường sau không?"""
    direction = effective_oneway(tags)
    indexes = [i for i, n in enumerate(nodes) if n == junction]

    if not indexes:
        return False

    if direction == "both":
        return True

    if direction == "forward":
        return any(i < len(nodes) - 1 for i in indexes)

    if direction == "backward":
        return any(i > 0 for i in indexes)

    return False


def can_traverse_way(nodes, entry, exit_node, tags):
    """Có thể đi xuyên way từ entry tới exit theo chiều được phép?"""
    direction = effective_oneway(tags)

    entries = [i for i, n in enumerate(nodes) if n == entry]
    exits = [i for i, n in enumerate(nodes) if n == exit_node]

    if not entries or not exits:
        return False

    for i in entries:
        for j in exits:
            if i == j:
                continue

            if direction == "both":
                return True

            if direction == "forward" and i < j:
                return True

            if direction == "backward" and i > j:
                return True

    return False


def find_directed_via_chain(from_way, via_ways, to_way):
    """
    Tìm chuỗi from -> via -> to theo hướng hợp lệ.
    Via ways được phép đổi thứ tự và đảo chiều khi OSM cho phép.
    """

    from_nodes = from_way["nodes"]
    from_tags = from_way["tags"]
    to_nodes = to_way["nodes"]
    to_tags = to_way["tags"]

    if not from_nodes or not to_nodes or not via_ways:
        return False

    def search(current, remaining):
        if not remaining:
            return can_depart(to_nodes, current, to_tags)

        for index, way in enumerate(remaining):
            nodes = way["nodes"]
            tags = way["tags"]

            if not nodes:
                continue

            endpoints = {nodes[0], nodes[-1]}

            for entry in endpoints:
                if entry != current:
                    continue

                for exit_node in endpoints:
                    if exit_node == entry:
                        continue

                    if can_traverse_way(nodes, entry, exit_node, tags):
                        rest = remaining[:index] + remaining[index + 1:]

                        if search(exit_node, rest):
                            return True

        return False

    for way in via_ways:
        if not way["nodes"]:
            return False

    # Điểm vào via phải nằm trên from và có thể tiếp cận
    # theo chiều của from.
    candidates = set(from_nodes)

    for via in via_ways:
        candidates &= set(from_nodes) | set(via["nodes"])

    for first in via_ways:
        for junction in {first["nodes"][0], first["nodes"][-1]}:
            if junction not in candidates:
                continue

            if not can_approach(from_nodes, junction, from_tags):
                continue

            if search(junction, via_ways):
                return True

    return False


def check_via_node_direction(from_way, via_node, to_way):
    """Kiểm tra hướng đi vào và đi ra tại via node."""
    if via_node not in from_way["nodes"]:
        return False, "VIA_NODE_NOT_IN_FROM"

    if via_node not in to_way["nodes"]:
        return False, "VIA_NODE_NOT_IN_TO"

    if not can_approach(
        from_way["nodes"], via_node, from_way["tags"]
    ):
        return False, "FROM_WRONG_DIRECTION"

    if not can_depart(
        to_way["nodes"], via_node, to_way["tags"]
    ):
        return False, "TO_WRONG_DIRECTION"

    return True, "DIRECTION_OK"
