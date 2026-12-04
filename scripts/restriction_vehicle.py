def get_restriction(tags, vehicle):
    """
    Lấy restriction phù hợp với phương tiện.
    vehicle: motorcar, motorcycle, hgv, bicycle...
    """
    specific = tags.get(f"restriction:{vehicle}")

    if specific:
        return specific, f"restriction:{vehicle}"

    default = tags.get("restriction")

    if default:
        except_values = {
            x.strip()
            for x in tags.get("except", "").split(";")
            if x.strip()
        }

        if vehicle in except_values:
            return None, "EXEMPT_BY_EXCEPT"

        return default, "restriction"

    return None, "NO_RESTRICTION"


def vehicle_access(tags, vehicle):
    """
    Kiểm tra quyền tiếp cận cơ bản.
    Đây chưa phải bộ giải conditional hoàn chỉnh.
    """
    keys = {
        "motorcar": ["motorcar", "motor_vehicle", "vehicle", "access"],
        "motorcycle": ["motorcycle", "motor_vehicle", "vehicle", "access"],
        "hgv": ["hgv", "motor_vehicle", "vehicle", "access"],
        "bicycle": ["bicycle", "vehicle", "access"],
        "foot": ["foot", "access"],
    }

    for key in keys.get(vehicle, ["vehicle", "access"]):
        value = tags.get(key)

        if value in ("no", "private"):
            return False, f"{key}={value}"

        if value in ("yes", "permissive", "designated"):
            return True, f"{key}={value}"

    return None, "ACCESS_NOT_EXPLICIT"


def evaluate_restriction(tags, vehicle):
    restriction, source = get_restriction(tags, vehicle)

    if restriction is None:
        return {
            "vehicle": vehicle,
            "restriction": None,
            "source": source,
            "applies": False,
        }

    return {
        "vehicle": vehicle,
        "restriction": restriction,
        "source": source,
        "applies": True,
    }
