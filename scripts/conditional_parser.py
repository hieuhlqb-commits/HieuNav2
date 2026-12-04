import re
from datetime import datetime

DAYS = {
    "Mo": 0, "Tu": 1, "We": 2,
    "Th": 3, "Fr": 4, "Sa": 5, "Su": 6,
}

TIME_RE = re.compile(
    r"(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})"
)

MEASURE_RE = re.compile(
    r"(passenger_seats|seatings|seating|weightrating|weight|height|capacity|axles|wheels)\s*(>=|<=|>|<|=)\s*(\d+(?:\.\d+)?)",
    re.IGNORECASE
)


MONTHS = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4,
    "May": 5, "Jun": 6, "Jul": 7, "Aug": 8,
    "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}

DATE_RANGE_RE = re.compile(
    r"^(?:(\d{4})\s+)?([A-Z][a-z]{2})\s+(\d{1,2})"
    r"(?:\s*-\s*(?:(\d{4})\s+)?([A-Z][a-z]{2})\s+(\d{1,2}))?$"
)

def parse_date_range(value):
    from datetime import date

    m = DATE_RANGE_RE.fullmatch(value.strip())
    if not m:
        return None

    y1, mo1, d1, y2, mo2, d2 = m.groups()

    recurring = y1 is None and y2 is None

    if (y1 is None) != (y2 is None):
        return None

    try:
        if recurring:
            # Năm 2000 chỉ dùng để xác thực ngày/tháng,
            # không phải năm áp dụng của điều kiện.
            start = date(2000, MONTHS[mo1], int(d1))
            end = (
                date(2000, MONTHS[mo2], int(d2))
                if mo2 else start
            )
        else:
            start = date(int(y1), MONTHS[mo1], int(d1))
            end = (
                date(int(y2), MONTHS[mo2], int(d2))
                if mo2 else start
            )
    except (ValueError, KeyError):
        return None

    if not recurring and end < start:
        return None

    return start, end, recurring


def recurring_date_matches(start, end, current_date):
    current = (current_date.month, current_date.day)
    first = (start.month, start.day)
    last = (end.month, end.day)

    if first <= last:
        return first <= current <= last

    # Khoảng ngày đi qua giao thừa.
    return current >= first or current <= last



DATE_TIME_RE = re.compile(
    r"^(.+?)\s+("
    r"\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}"
    r"(?:\s*,\s*\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2})*"
    r")$"
)

def parse_date_time(value):
    m = DATE_TIME_RE.fullmatch(value.strip())
    if not m:
        return None

    date_part, time_part = m.groups()
    dates = parse_date_range(date_part)
    if not dates:
        return None

    intervals = []
    for item in time_part.split(","):
        parsed = parse_time(item.strip())
        if parsed is None:
            return None

        start_minute, end_minute = parsed
        if end_minute == start_minute:
            return None

        intervals.append(parsed)

    if not intervals:
        return None

    return (
        dates[0], dates[1],
        intervals[0][0], intervals[0][1],
        intervals, dates[2]
    )

def parse_time(value):
    m = TIME_RE.fullmatch(value.strip())
    if not m:
        return None

    h1, m1, h2, m2 = map(int, m.groups())

    if m1 > 59 or m2 > 59:
        return None

    if h1 > 23 or h2 > 24:
        return None

    if h1 == 24 and m1 != 0:
        return None

    if h2 == 24 and m2 != 0:
        return None

    start = h1 * 60 + m1
    end = h2 * 60 + m2

    return start, end


def parse_days(value):
    value = value.strip()

    if not value:
        return set(range(7))

    result = set()

    for part in value.split(","):
        part = part.strip()

        if "-" in part:
            a, b = part.split("-", 1)

            if a not in DAYS or b not in DAYS:
                return None

            day = DAYS[a]
            end = DAYS[b]

            while True:
                result.add(day)
                if day == end:
                    break
                day = (day + 1) % 7
        else:
            if part not in DAYS:
                return None
            result.add(DAYS[part])

    return result


def parse_schedule_clause(clause):
    day_match = re.match(
        r"^((?:Mo|Tu|We|Th|Fr|Sa|Su)"
        r"(?:\s*-\s*(?:Mo|Tu|We|Th|Fr|Sa|Su))?"
        r"(?:\s*,\s*(?:Mo|Tu|We|Th|Fr|Sa|Su))*)"
        r"\s+(.+)$",
        clause.strip()
    )

    if day_match:
        days = parse_days(day_match.group(1))
        time_part = day_match.group(2)
    else:
        days = set(range(7))
        time_part = clause.strip()

    if days is None:
        return None

    intervals = []

    for item in time_part.split(","):
        parsed = parse_time(item)
        if parsed is None:
            return None
        intervals.append(parsed)

    return {"days": days, "intervals": intervals}


def clean_condition(condition):
    condition = condition.strip()

    # Bỏ các ngoặc đóng thừa ở cuối, nhưng không xóa ngoặc hợp lệ.
    while condition.endswith(")"):
        depth = 0
        for char in condition:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1

        if depth < 0:
            condition = condition[:-1].rstrip()
        else:
            break

    # Bỏ cặp ngoặc ngoài cùng nếu chúng bao toàn bộ biểu thức.
    while condition.startswith("(") and condition.endswith(")"):
        depth = 0
        wraps_all = True

        for i, char in enumerate(condition):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1

            if depth == 0 and i != len(condition) - 1:
                wraps_all = False
                break

        if wraps_all:
            condition = condition[1:-1].strip()
        else:
            break

    return condition


def extract_condition(value):
    if "@" not in value:
        return None, None

    action, condition = value.split("@", 1)

    return action.strip(), clean_condition(condition)


def _parse_single_conditional(value, tag_key="restriction:conditional"):
    action, condition = extract_condition(value)

    if action is None:
        return {
            "supported": False,
            "reason": "MISSING_AT_SEPARATOR"
        }

    vehicle = None

    access_scopes = {
        "access:conditional": None,
        "vehicle:conditional": "vehicle",
        "motor_vehicle:conditional": "motor_vehicle",
        "motorcar:conditional": "motorcar",
    }

    if tag_key in access_scopes:
        vehicle = access_scopes[tag_key]
        parts = action.split()

        if len(parts) != 1:
            return {
                "supported": False,
                "reason": "INVALID_ACCESS_ACTION"
            }

    elif tag_key.startswith("restriction:"):
        parts = tag_key.split(":")
        if len(parts) >= 3:
            vehicle = parts[1]

    # Dấu ; ở cấp điều kiện bên trong ngoặc biểu thị các nhánh OR.
    # Phải tách OR trước AND để giữ đúng thứ tự ưu tiên: (A AND B) OR C.
    inner_clauses = split_top_level_clauses(condition)
    if inner_clauses is None:
        return {
            "supported": False,
            "reason": "INVALID_INNER_CLAUSE_PARENS",
            "raw": condition,
        }

    if len(inner_clauses) > 1:
        clauses = []
        for part in inner_clauses:
            parsed = _parse_single_conditional(
                f"{action} @ ({part})",
                tag_key,
            )
            if not parsed.get("supported"):
                return {
                    "supported": False,
                    "reason": "INNER_MULTI_CLAUSE_UNSUPPORTED",
                    "raw": condition,
                    "failed_clause": part,
                    "details": parsed,
                }
            clauses.append(parsed)

        return {
            "supported": True,
            "action": action,
            "vehicle": vehicle,
            "condition_type": "multi_clause",
            "clauses": clauses,
        }

    and_parts = re.split(r"\s+AND\s+", condition, flags=re.IGNORECASE)

    if len(and_parts) > 1:
        components = []

        for part in and_parts:
            part = part.strip()
            if not part:
                return {
                    "supported": False,
                    "reason": "INVALID_AND_EXPRESSION",
                    "raw": condition,
                }

            component = _parse_single_conditional(
                f"{action} @ ({part})",
                tag_key,
            )

            if not component.get("supported"):
                return {
                    "supported": False,
                    "reason": "UNSUPPORTED_AND_COMPONENT",
                    "raw": condition,
                    "failed_component": part,
                    "details": component,
                }

            components.append(component)

        return {
            "supported": True,
            "action": action,
            "vehicle": vehicle,
            "condition_type": "all",
            "components": components,
        }

    date_time = parse_date_time(condition)
    if date_time:
        return {
            "supported": True,
            "action": action,
            "vehicle": vehicle,
            "condition_type": "date_time",
            "start_date": date_time[0],
            "end_date": date_time[1],
            "start_minute": date_time[2],
            "end_minute": date_time[3],
            "intervals": date_time[4],
            "recurring": date_time[5],
        }
    date_range = parse_date_range(condition)
    if date_range:
        return {
            "supported": True,
            "action": action,
            "vehicle": vehicle,
            "condition_type": "date_range",
            "start_date": date_range[0],
            "end_date": date_range[1],
            "recurring": date_range[2],
        }

    measure_match = MEASURE_RE.fullmatch(condition)

    if measure_match:
        dimension = measure_match.group(1).lower()

        aliases = {
            "seating": "passenger_seats",
            "seatings": "passenger_seats",
        }
        dimension = aliases.get(dimension, dimension)

        return {
            "supported": True,
            "action": action,
            "vehicle": vehicle,
            "condition_type": dimension,
            "operator": measure_match.group(2),
            "threshold": float(measure_match.group(3)),
        }

    clauses = []

    schedule_parts = re.split(
        r";\s*|,\s*(?=(?:Mo|Tu|We|Th|Fr|Sa|Su)(?:\s*-|\s+))",
        condition
    )

    for clause in schedule_parts:
        parsed = parse_schedule_clause(clause)

        if parsed is None:
            return {
                "supported": False,
                "reason": "UNSUPPORTED_SCHEDULE",
                "raw": condition
            }

        clauses.append(parsed)

    return {
        "supported": True,
        "action": action,
        "vehicle": vehicle,
        "condition_type": "schedule",
        "clauses": clauses,
    }




def split_top_level_clauses(value):
    """Tách dấu ; chỉ khi nằm ngoài ngoặc."""
    parts = []
    start = 0
    depth = 0

    for i, char in enumerate(value):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                return None
        elif char == ";" and depth == 0:
            parts.append(value[start:i].strip())
            start = i + 1

    if depth != 0:
        return None

    parts.append(value[start:].strip())

    if any(not part for part in parts):
        return None

    return parts


def parse_conditional(value, tag_key="restriction:conditional"):
    # Chuẩn hóa ngoặc trước khi kiểm tra cấu trúc mệnh đề.
    value = clean_condition(value)
    parts = split_top_level_clauses(value)

    if parts is None:
        return {
            "supported": False,
            "reason": "INVALID_CLAUSE_PARENS"
        }

    if len(parts) == 1:
        return _parse_single_conditional(value, tag_key)

    parsed_clauses = []

    for part in parts:
        parsed = _parse_single_conditional(part, tag_key)

        if not parsed.get("supported"):
            return {
                "supported": False,
                "reason": "MULTI_CLAUSE_UNSUPPORTED",
                "raw": value,
                "failed_clause": part,
                "details": parsed,
            }

        parsed_clauses.append(parsed)

    return {
        "supported": True,
        "condition_type": "multi_clause",
        "vehicle": parsed_clauses[0].get("vehicle"),
        "clauses": parsed_clauses,
    }


def schedule_matches(schedule, dt):
    weekday = dt.weekday()
    current = dt.hour * 60 + dt.minute

    for clause in schedule:
        for start, end in clause["intervals"]:

            if start < end:
                if (
                    weekday in clause["days"]
                    and start <= current < end
                ):
                    return True

            elif start > end:
                previous_day = (weekday - 1) % 7

                if (
                    weekday in clause["days"]
                    and current >= start
                ) or (
                    previous_day in clause["days"]
                    and current < end
                ):
                    return True

    return False


def evaluate_conditional(
    parsed,
    dt,
    vehicle,
    weight_t=None,
    height_m=None,
    passenger_seats=None,
    seating=None,
    seatings=None,
    capacity=None,
    axles=None,
    wheels=None,
    weightrating_t=None
):
    if not parsed.get("supported"):
        return {
            "status": "CONDITION_UNSUPPORTED",
            "active": None,
            "reason": parsed.get("reason")
        }

    scope = parsed.get("vehicle")

    scope_map = {
        "vehicle": {
            "motorcar", "motor_vehicle", "motorcycle",
            "moped", "bicycle", "hgv", "bus"
        },
        "motor_vehicle": {
            "motorcar", "motor_vehicle", "motorcycle",
            "moped", "hgv", "bus"
        },
        "motorcar": {"motorcar"},
    }

    if scope and vehicle not in scope_map.get(scope, {scope}):
        return {
            "status": "NOT_APPLICABLE",
            "active": False
        }

    condition_type = parsed["condition_type"]

    if condition_type == "multi_clause":
        results = [
            evaluate_conditional(
                clause,
                dt,
                vehicle,
                weight_t=weight_t,
                height_m=height_m,
                passenger_seats=passenger_seats,
                seating=seating,
                seatings=seatings,
                capacity=capacity,
                axles=axles,
                wheels=wheels,
                weightrating_t=weightrating_t,
            )
            for clause in parsed["clauses"]
        ]

        active_results = [
            result for result in results
            if result.get("active") is True
        ]

        if active_results:
            return {
                "status": "ACTIVE",
                "active": True,
                "actions": [
                    result.get("action")
                    for result in active_results
                ],
                "results": results,
                "vehicle": vehicle,
            }

        if any(result.get("active") is None for result in results):
            return {
                "status": "VEHICLE_DATA_REQUIRED",
                "active": None,
                "results": results,
            }

        return {
            "status": "INACTIVE",
            "active": False,
            "results": results,
            "vehicle": vehicle,
        }

    if condition_type == "all":
        results = []

        for component in parsed["components"]:
            result = evaluate_conditional(
                component,
                dt,
                vehicle,
                weight_t=weight_t,
                height_m=height_m,
                passenger_seats=passenger_seats,
                seating=seating,
                seatings=seatings,
                capacity=capacity,
                axles=axles,
                wheels=wheels,
                weightrating_t=weightrating_t,
            )
            results.append(result)

        # AND: chỉ cần một điều kiện sai là toàn biểu thức sai.
        if any(r.get("active") is False for r in results):
            active = False
        elif any(r.get("active") is None for r in results):
            return {
                "status": "VEHICLE_DATA_REQUIRED",
                "active": None,
                "results": results,
            }
        else:
            active = True

    elif condition_type == "date_time":
        current_date = dt.date()
        current_minute = dt.hour * 60 + dt.minute
        start_date = parsed["start_date"]
        end_date = parsed["end_date"]
        recurring = parsed.get("recurring", False)
        date_matches = (
            recurring_date_matches(start_date, end_date, current_date)
            if recurring
            else start_date <= current_date <= end_date
        )
        intervals = parsed.get(
            "intervals",
            [(parsed["start_minute"], parsed["end_minute"])]
        )

        active = False

        for start, end in intervals:
            if start < end:
                # Khoảng giờ trong cùng một ngày
                if (
                    date_matches
                    and start <= current_minute < end
                ):
                    active = True
                    break

            elif start > end:
                # Khoảng giờ qua nửa đêm:
                # Phần trước nửa đêm thuộc ngày bắt đầu.
                # Phần sau nửa đêm thuộc ngày tiếp theo.
                previous_date = current_date.fromordinal(
                    current_date.toordinal() - 1
                )

                if (
                    date_matches
                    and current_minute >= start
                ) or (
                    (
                        recurring_date_matches(start_date, end_date, previous_date)
                        if recurring
                        else start_date <= previous_date <= end_date
                    )
                    and current_minute < end
                ):
                    active = True
                    break
    elif condition_type == "date_range":
        current_date = dt.date()
        if parsed.get("recurring", False):
            active = recurring_date_matches(
                parsed["start_date"],
                parsed["end_date"],
                current_date,
            )
        else:
            active = (
                parsed["start_date"]
                <= current_date
                <= parsed["end_date"]
            )

    elif condition_type == "schedule":
        active = schedule_matches(parsed["clauses"], dt)

    elif condition_type in (
        "weight", "height", "passenger_seats",
        "capacity", "axles", "wheels", "weightrating"
    ):
        actual_values = {
            "weight": weight_t,
            "height": height_m,
            "passenger_seats": (
                passenger_seats
                if passenger_seats is not None
                else seating if seating is not None
                else seatings
            ),
            "capacity": capacity,
            "axles": axles,
            "wheels": wheels,
            "weightrating": weightrating_t,
        }
        actual = actual_values[condition_type]

        if actual is None:
            return {
                "status": "VEHICLE_DATA_REQUIRED",
                "active": None,
                "required": condition_type
            }

        op = parsed["operator"]
        limit = parsed["threshold"]

        active = {
            ">": actual > limit,
            ">=": actual >= limit,
            "<": actual < limit,
            "<=": actual <= limit,
            "=": actual == limit,
        }[op]

    else:
        return {
            "status": "CONDITION_UNSUPPORTED",
            "active": None
        }

    return {
        "status": "ACTIVE" if active else "INACTIVE",
        "active": active,
        "action": parsed["action"],
        "vehicle": scope or vehicle
    }
