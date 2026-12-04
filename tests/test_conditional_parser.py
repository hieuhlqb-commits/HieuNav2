import unittest
from datetime import datetime

from scripts.conditional_parser import (
    parse_conditional,
    evaluate_conditional,
)


class ConditionalParserTest(unittest.TestCase):

    def test_multiple_time_ranges(self):
        p = parse_conditional(
            "no_left_turn @ (06:00-09:00,16:00-19:30)"
        )
        self.assertTrue(p["supported"])

        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 17, 0), "motorcar"
        )
        self.assertEqual(result["status"], "ACTIVE")

    def test_weekday_schedule(self):
        p = parse_conditional(
            "no_left_turn @ (Mo-Fr 06:00-09:00)"
        )

        monday = evaluate_conditional(
            p, datetime(2026, 12, 7, 8, 0), "motorcar"
        )
        saturday = evaluate_conditional(
            p, datetime(2026, 12, 5, 8, 0), "motorcar"
        )

        self.assertTrue(monday["active"])
        self.assertFalse(saturday["active"])

    def test_weekend_schedule(self):
        p = parse_conditional(
            "no_right_turn @ "
            "(Fr 19:00-23:59; Sa-Su 00:00-23:59)"
        )

        result = evaluate_conditional(
            p, datetime(2026, 12, 5, 12, 0), "motorcar"
        )
        self.assertTrue(result["active"])

    def test_overnight(self):
        p = parse_conditional("no_left_turn @ (18:00-06:00)")

        result = evaluate_conditional(
            p, datetime(2026, 12, 8, 2, 0), "motorcar"
        )
        self.assertTrue(result["active"])

    def test_weight(self):
        p = parse_conditional(
            "no_right_turn @ (weight > 7.5)"
        )

        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0),
            "hgv", weight_t=10
        )
        self.assertTrue(result["active"])

    def test_weight_missing(self):
        p = parse_conditional(
            "no_right_turn @ (weight > 7.5)"
        )

        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0), "hgv"
        )
        self.assertEqual(result["status"], "VEHICLE_DATA_REQUIRED")

    def test_motorcar_conditional(self):
        p = parse_conditional(
            "no_left_turn @ (06:00-09:00)",
            "restriction:motorcar:conditional"
        )

        car = evaluate_conditional(
            p, datetime(2026, 12, 7, 8, 0), "motorcar"
        )
        motorcycle = evaluate_conditional(
            p, datetime(2026, 12, 7, 8, 0), "motorcycle"
        )

        self.assertTrue(car["active"])
        self.assertFalse(motorcycle["active"])


    def test_comma_separated_day_groups(self):
        p = parse_conditional(
            "no_left_turn @ (Fr 18:00-23:59, Sa-Su 00:00-23:59)"
        )
        self.assertTrue(p["supported"])

        friday = evaluate_conditional(
            p, datetime(2026, 12, 4, 20, 0), "motorcar"
        )
        saturday = evaluate_conditional(
            p, datetime(2026, 12, 5, 12, 0), "motorcar"
        )
        monday = evaluate_conditional(
            p, datetime(2026, 12, 7, 12, 0), "motorcar"
        )

        self.assertTrue(friday["active"])
        self.assertTrue(saturday["active"])
        self.assertFalse(monday["active"])

    def test_unsupported_is_not_assumed_inactive(self):
        p = parse_conditional(
            "no_left_turn @ (06:00-09:00 AND mystery_dimension > 7.5)"
        )

        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 8, 0), "hgv", weight_t=10
        )
        self.assertEqual(result["status"], "CONDITION_UNSUPPORTED")
        self.assertIsNone(result["active"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

class ConditionalParserExtendedTest(unittest.TestCase):

    def test_height(self):
        p = parse_conditional("only_straight_on @ (height > 4.1)")
        self.assertTrue(p["supported"])

        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0),
            "motorcar", height_m=4.2
        )
        self.assertTrue(result["active"])

    def test_height_missing(self):
        p = parse_conditional("only_straight_on @ (height > 4)")
        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0), "motorcar"
        )
        self.assertEqual(result["status"], "VEHICLE_DATA_REQUIRED")

    def test_height_not_exceeded(self):
        p = parse_conditional("only_straight_on @ (height > 4.1)")
        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0),
            "motorcar", height_m=3.8
        )
        self.assertFalse(result["active"])

    def test_time_24(self):
        p = parse_conditional("no_right_turn @ (Sa-Su 18:00-24:00)")
        self.assertTrue(p["supported"])

        result = evaluate_conditional(
            p, datetime(2026, 12, 5, 23, 30), "motorcar"
        )
        self.assertTrue(result["active"])

    def test_full_day_24(self):
        p = parse_conditional("no_right_turn @ (00:00-24:00)")
        self.assertTrue(p["supported"])

        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 23, 59), "motorcar"
        )
        self.assertTrue(result["active"])

    def test_extra_closing_parenthesis(self):
        p = parse_conditional(
            "no_left_turn @ (06:00-08:00,16:00-20:00))"
        )
        self.assertTrue(p["supported"])

    def test_invalid_time_is_not_supported(self):
        p = parse_conditional("no_left_turn @ (06:00:08:00)")
        self.assertFalse(p["supported"])

    def test_height_greater_equal(self):
        p = parse_conditional("no_right_turn @ (height >= 4.0)")
        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0),
            "motorcar", height_m=4.0
        )
        self.assertTrue(result["active"])

class ConditionalVehicleDataTest(unittest.TestCase):

    def test_passenger_seats_exceeded(self):
        p = parse_conditional(
            "no @ (passenger_seats > 8)",
            "motor_vehicle:conditional"
        )
        self.assertTrue(p["supported"])

        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0),
            "motorcar", passenger_seats=16
        )
        self.assertTrue(result["active"])

    def test_passenger_seats_not_exceeded(self):
        p = parse_conditional(
            "no @ (passenger_seats > 8)",
            "motor_vehicle:conditional"
        )
        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0),
            "motorcar", passenger_seats=5
        )
        self.assertFalse(result["active"])

    def test_passenger_seats_missing(self):
        p = parse_conditional(
            "no @ (passenger_seats > 8)",
            "motor_vehicle:conditional"
        )
        result = evaluate_conditional(
            p, datetime(2026, 12, 7, 10, 0), "motorcar"
        )
        self.assertEqual(
            result["status"], "VEHICLE_DATA_REQUIRED"
        )
