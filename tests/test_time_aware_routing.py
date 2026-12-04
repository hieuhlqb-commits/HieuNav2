import unittest
from datetime import datetime

from scripts.conditional_parser import parse_conditional
from scripts.time_aware_routing import (
    next_transition,
    compare_route_options
)


class TimeAwareRoutingTest(unittest.TestCase):

    def setUp(self):
        self.parsed = parse_conditional(
            "no_left_turn @ (Mo-Fr 16:00-18:00)"
        )
        self.arrival = datetime(2026, 12, 7, 17, 57)

    def test_next_transition(self):
        result = next_transition(
            self.parsed, self.arrival, "motorcar"
        )
        self.assertEqual(result["status"], "WILL_EXPIRE")
        self.assertEqual(result["wait_minutes"], 3)

    def test_wait_when_safe_and_faster(self):
        result = compare_route_options(
            self.parsed,
            self.arrival,
            "motorcar",
            detour_minutes=10,
            safe_wait_possible=True
        )
        self.assertEqual(result["choice"], "WAIT")

    def test_detour_when_wait_not_safe(self):
        result = compare_route_options(
            self.parsed,
            self.arrival,
            "motorcar",
            detour_minutes=10,
            safe_wait_possible=False
        )
        self.assertEqual(result["choice"], "DETOUR")

    def test_already_inactive(self):
        result = next_transition(
            self.parsed,
            datetime(2026, 12, 7, 18, 0),
            "motorcar"
        )
        self.assertEqual(result["status"], "ALREADY_INACTIVE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
