import unittest
from datetime import datetime

from scripts.conditional_parser import (
    parse_conditional,
    evaluate_conditional,
    split_top_level_clauses,
)


class AnnualDateTest(unittest.TestCase):

    def check_dates(self, value, cases):
        parsed = parse_conditional(
            f"no @ ({value})",
            "access:conditional",
        )
        self.assertTrue(parsed["supported"], parsed)

        for dt, expected in cases:
            with self.subTest(value=value, dt=dt):
                result = evaluate_conditional(
                    parsed, dt, "motorcar"
                )
                self.assertEqual(result["active"], expected)

    def test_single_recurring_date(self):
        self.check_dates("Sep 02", [
            (datetime(2026, 9, 2, 12), True),
            (datetime(2027, 9, 2, 12), True),
            (datetime(2027, 9, 3, 12), False),
        ])

    def test_recurring_date_range(self):
        self.check_dates("May 30-Jun 30", [
            (datetime(2026, 5, 29, 12), False),
            (datetime(2026, 5, 30, 12), True),
            (datetime(2027, 6, 30, 12), True),
            (datetime(2027, 7, 1, 12), False),
        ])

    def test_recurring_range_crosses_new_year(self):
        self.check_dates("Dec 19-Jan 05", [
            (datetime(2026, 12, 18, 12), False),
            (datetime(2026, 12, 19, 12), True),
            (datetime(2027, 1, 5, 12), True),
            (datetime(2027, 1, 6, 12), False),
        ])

    def test_recurring_date_time(self):
        self.check_dates("Sep 02 19:15-23:59", [
            (datetime(2026, 9, 2, 20), True),
            (datetime(2027, 9, 2, 20), True),
            (datetime(2027, 9, 3, 20), False),
        ])


class MultiClauseTest(unittest.TestCase):

    def test_two_recurring_date_time_clauses(self):
        value = (
            "no @ (Sep 02 19:15-23:59); "
            "no @ (Sep 03 00:00-00:30)"
        )

        parsed = parse_conditional(
            value, "motor_vehicle:conditional"
        )

        self.assertTrue(parsed["supported"], parsed)
        self.assertEqual(parsed["condition_type"], "multi_clause")
        self.assertEqual(len(parsed["clauses"]), 2)

        cases = [
            (datetime(2026, 9, 2, 20), True),
            (datetime(2026, 9, 3, 0, 15), True),
            (datetime(2026, 9, 3, 1), False),
        ]

        for dt, expected in cases:
            with self.subTest(dt=dt):
                result = evaluate_conditional(
                    parsed, dt, "motorcar"
                )
                self.assertEqual(result["active"], expected)

    def test_semicolon_inside_parentheses_is_not_split(self):
        value = (
            "no @ "
            "(Apr 29 23:00-23:59; Apr 30 00:00-14:00)"
        )

        parts = split_top_level_clauses(value)

        self.assertIsNotNone(parts)
        self.assertEqual(len(parts), 1)


if __name__ == "__main__":
    unittest.main()
