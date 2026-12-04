import unittest
from datetime import datetime

from scripts.conditional_parser import (
    parse_conditional,
    evaluate_conditional,
)


class ConditionalAndTest(unittest.TestCase):

    def setUp(self):
        self.dt = datetime(2026, 12, 4, 10, 0)

    def parse(self, value, key="hgv:conditional"):
        parsed = parse_conditional(
            f"no @ ({value})", key
        )
        self.assertTrue(parsed["supported"], parsed)
        return parsed

    def test_time_and_weight(self):
        p = self.parse("06:00-22:00 AND weight>5")

        self.assertTrue(
            evaluate_conditional(
                p, self.dt, "hgv", weight_t=6
            )["active"]
        )
        self.assertFalse(
            evaluate_conditional(
                p, self.dt, "hgv", weight_t=4
            )["active"]
        )

    def test_missing_weight_data(self):
        p = self.parse("06:00-22:00 AND weight>5")
        result = evaluate_conditional(p, self.dt, "hgv")

        self.assertIsNone(result["active"])
        self.assertEqual(result["status"], "VEHICLE_DATA_REQUIRED")

    def test_multiple_intervals_and_weight(self):
        p = self.parse(
            "06:00-08:00,16:00-20:00 AND weight<3.5"
        )

        self.assertFalse(
            evaluate_conditional(
                p, self.dt, "hgv", weight_t=3
            )["active"]
        )
        self.assertTrue(
            evaluate_conditional(
                p, datetime(2026, 12, 4, 7),
                "hgv", weight_t=3
            )["active"]
        )

    def test_axles(self):
        p = self.parse("axles>=3")

        self.assertTrue(
            evaluate_conditional(
                p, self.dt, "hgv", axles=4
            )["active"]
        )
        self.assertFalse(
            evaluate_conditional(
                p, self.dt, "hgv", axles=2
            )["active"]
        )

    def test_seatings(self):
        p = self.parse("seatings>30", "bus:conditional")

        self.assertTrue(
            evaluate_conditional(
                p, self.dt, "bus", passenger_seats=40
            )["active"]
        )
        self.assertFalse(
            evaluate_conditional(
                p, self.dt, "bus", passenger_seats=20
            )["active"]
        )

    def test_capacity_missing(self):
        p = self.parse("capacity>=16", "bus:conditional")
        result = evaluate_conditional(p, self.dt, "bus")

        self.assertIsNone(result["active"])
        self.assertEqual(result["status"], "VEHICLE_DATA_REQUIRED")

    def test_unknown_dimension_fails_closed(self):
        p = parse_conditional(
            "no @ (06:00-09:00 AND mystery_dimension>7.5)",
            "hgv:conditional",
        )

        self.assertFalse(p["supported"])

        result = evaluate_conditional(
            p, self.dt, "hgv", weight_t=10
        )
        self.assertIsNone(result["active"])
        self.assertEqual(result["status"], "CONDITION_UNSUPPORTED")


if __name__ == "__main__":
    unittest.main()
