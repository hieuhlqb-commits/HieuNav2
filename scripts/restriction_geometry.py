def via_way_chain_connected(from_nodes, via_ways, to_nodes):
    """
    Kiểm tra chuỗi from -> các via ways -> to.
    Không phụ thuộc thứ tự thành viên hoặc chiều way trong OSM.
    Mỗi via way phải được đi từ một đầu mút sang đầu mút còn lại.
    """
    if not from_nodes or not to_nodes or not via_ways:
        return False

    start_nodes = {from_nodes[0], from_nodes[-1]}
    target_nodes = {to_nodes[0], to_nodes[-1]}

    ways = []
    for nodes in via_ways:
        if not nodes:
            return False
        ways.append((nodes[0], nodes[-1]))

    def search(current_node, used):
        if len(used) == len(ways):
            return current_node in target_nodes

        for index, (a, b) in enumerate(ways):
            if index in used:
                continue

            if current_node == a:
                if search(b, used | {index}):
                    return True

            if current_node == b:
                if search(a, used | {index}):
                    return True

        return False

    for start in start_nodes:
        if search(start, set()):
            return True

    return False


def restriction_value(tags):
    """Đọc cả restriction, restriction:motorcycle, restriction:hgv..."""
    values = [
        f"{key}={value}"
        for key, value in tags.items()
        if key == "restriction" or key.startswith("restriction:")
    ]
    return ";".join(sorted(values)) if values else ""
