PRIORITY = ["motorcar", "motor_vehicle", "vehicle", "access"]

ALLOWED = {"yes", "permissive", "designated", "official"}
BLOCKED = {"no"}
PRIVATE = {"private"}
DESTINATION = {"destination"}
RESTRICTED = {
    "permit", "customers", "delivery",
    "agricultural", "forestry"
}

def classify_car_access(tags):
    tags = {
        str(k): str(v).strip().lower()
        for k, v in tags.items() if v is not None
    }

    conditional_keys = [
        f"{key}:conditional" for key in PRIORITY
    ]

    active = [k for k in conditional_keys if tags.get(k)]

    if active:
        return {
            "status": "CONDITIONAL",
            "source": active[0],
            "value": tags[active[0]],
            "reason": "Can danh gia dieu kien"
        }

    source = next(
        (key for key in PRIORITY if tags.get(key)),
        None
    )

    if source is None:
        return {
            "status": "UNKNOWN",
            "source": None,
            "value": None,
            "reason": "Thieu tag"
        }

    value = tags[source]

    if value in BLOCKED:
        status = "PROHIBITED"
    elif value in PRIVATE:
        status = "PRIVATE"
    elif value in DESTINATION:
        status = "DESTINATION_ONLY"
    elif value in ALLOWED:
        status = "ALLOWED"
    elif value in RESTRICTED:
        status = "UNKNOWN"
    else:
        status = "CONFLICT"

    return {
        "status": status,
        "source": source,
        "value": value,
        "reason": "Phan loai theo tag uu tien"
    }
