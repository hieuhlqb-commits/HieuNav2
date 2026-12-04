from datetime import timedelta

from scripts.conditional_parser import evaluate_conditional


def next_transition(parsed, arrival, vehicle, max_minutes=1440):
    """
    Tìm thời điểm restriction chuyển từ ACTIVE sang INACTIVE.
    Chỉ dự đoán với điều kiện lịch được parser hỗ trợ.
    """
    current = evaluate_conditional(parsed, arrival, vehicle)

    if not parsed.get("supported"):
        return {
            "status": "UNKNOWN",
            "transition": None
        }

    if not current.get("active"):
        return {
            "status": "ALREADY_INACTIVE",
            "transition": arrival
        }

    for minute in range(1, max_minutes + 1):
        candidate = arrival + timedelta(minutes=minute)
        result = evaluate_conditional(parsed, candidate, vehicle)

        if result.get("active") is False:
            return {
                "status": "WILL_EXPIRE",
                "transition": candidate,
                "wait_minutes": minute
            }

    return {
        "status": "NO_TRANSITION_FOUND",
        "transition": None
    }


def compare_route_options(
    parsed,
    arrival,
    vehicle,
    detour_minutes,
    safe_wait_possible=False
):
    transition = next_transition(
        parsed, arrival, vehicle
    )

    if transition["status"] == "ALREADY_INACTIVE":
        return {
            "choice": "PASS",
            "reason": "Restriction inactive at arrival"
        }

    if transition["status"] != "WILL_EXPIRE":
        return {
            "choice": "DETOUR",
            "reason": "Restriction status uncertain"
        }

    wait = transition["wait_minutes"]

    if safe_wait_possible and wait <= detour_minutes:
        return {
            "choice": "WAIT",
            "wait_minutes": wait,
            "transition": transition["transition"]
        }

    return {
        "choice": "DETOUR",
        "detour_minutes": detour_minutes,
        "wait_minutes": wait
    }
