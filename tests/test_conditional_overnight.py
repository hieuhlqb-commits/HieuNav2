import unittest
from datetime import datetime

from scripts.conditional_parser import (
    parse_conditional,
    evaluate_conditional,
)


class ConditionalOvernightTest(unittest.TestCase):

    def test_date_time_overnight(self):
        value = "2026 Oct 08-2027 Aug 31 22:00-02:00"
        parsed = parse_conditional(
            "no @ (" + value + ")",
            "access:conditional",
        )

        self.assertTrue(parsed["supported"])
        self.assertEqual(parsed["condition_type"], "date_time")

        cases = [
            (datetime(2026, 10, 8, 23, 0), True),
            (datetime(2026, 10, 9, 1, 0), True),
            (datetime(2026, 10, 9, 2, 0), False),
            (datetime(2027, 8, 31, 23, 0), True),
            (datetime(2027, 9, 1, 1, 0), True),
            (datetime(2027, 9, 1, 2, 0), False),
            (datetime(2026, 10, 8, 1, 0), False),
        ]

        for dt, expected in cases:
            with self.subTest(dt=dt):
                result = evaluate_conditional(
                    parsed, dt, "motorcar"
                )
                self.assertEqual(result["active"], expected)

    def test_date_time_multiple_intervals(self):
        value = (
            "2026 Oct 08-2027 Aug 31 "
            "05:00-07:00,22:00-02:00"
        )
        parsed = parse_conditional(
            "no @ (" + value + ")",
            "access:conditional",
        )

        self.assertTrue(parsed["supported"])
        self.assertEqual(len(parsed["intervals"]), 2)

        cases = [
            (datetime(2026, 10, 8, 6, 0), True),
            (datetime(2026, 10, 8, 12, 0), False),
            (datetime(2026, 10, 8, 23, 0), True),
            (datetime(2026, 10, 9, 1, 0), True),
            (datetime(2026, 10, 9, 3, 0), False),
            (datetime(2026, 10, 7, 23, 0), False),
        ]

        for dt, expected in cases:
            with self.subTest(dt=dt):
                result = evaluate_conditional(
                    parsed, dt, "motorcar"
                )
                self.assertEqual(result["active"], expected)

    def test_weekday_overnight(self):
        parsed = parse_conditional(
            "no @ (Mo-Fr 22:00-02:00)",
            "access:conditional",
        )

        self.assertTrue(parsed["supported"])

        cases = [
            (datetime(2026, 12, 7, 23, 0), True),
            (datetime(2026, 12, 8, 1, 0), True),
            (datetime(2026, 12, 8, 3, 0), False),
        ]

        for dt, expected in cases:
            with self.subTest(dt=dt):
                result = evaluate_conditional(
                    parsed, dt, "motorcar"
                )
                self.assertEqual(result["active"], expected)


if __name__ == "__main__":
    unittest.main()
