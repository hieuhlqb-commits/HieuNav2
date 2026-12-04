import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from access_v2 import classify_car_access

CASES = [
    ({"access":"no","motor_vehicle":"yes"}, "ALLOWED"),
    ({"access":"yes","motor_vehicle":"no"}, "PROHIBITED"),
    ({"motor_vehicle":"yes","motorcar":"no"}, "PROHIBITED"),
    ({"motor_vehicle":"no","motorcar":"destination"}, "DESTINATION_ONLY"),
    ({"access":"private","motor_vehicle":"no"}, "PROHIBITED"),
    ({"access":"permissive","motorcar":"no"}, "PROHIBITED"),
    ({"access":"yes"}, "ALLOWED"),
    ({"access":"private"}, "PRIVATE"),
    ({"access":"destination"}, "DESTINATION_ONLY"),
    ({}, "UNKNOWN"),
]

for tags, expected in CASES:
    result = classify_car_access(tags)
    actual = result["status"]
    assert actual == expected, (
        f"{tags}: expected {expected}, got {actual}"
    )

print(f"PASS: {len(CASES)} tests")
