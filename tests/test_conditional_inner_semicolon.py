import unittest
from datetime import datetime

from scripts.conditional_parser import (
    parse_conditional,
    evaluate_conditional,
)


class InnerSemicolonTest(unittest.TestCase):

    def test_weekend_schedule(self):
        parsed = parse_conditional(
            "no_right_turn @ "
            "(Fr 19:00-23:59; Sa-Su 00:00-23:59)"
        )
        self.assertTrue(parsed["supported"], parsed)
        self.assertEqual(parsed["condition_type"], "multi_clause")

        cases = [
            (datetime(2026, 12, 4, 20, 0), True),  # Friday
            (datetime(2026, 12, 5, 12, 0), True),  # Saturday
            (datetime(2026, 12, 6, 12, 0), True),  # Sunday
            (datetime(2026, 12, 7, 12, 0), False), # Monday
        ]

        for dt, expected in cases:
            with self.subTest(dt=dt):
                result = evaluate_conditional(parsed, dt, "motorcar")
                self.assertEqual(result["active"], expected)

    def test_annual_date_time_inner_semicolon(self):
        parsed = parse_conditional(
            "no @ (Apr 29 23:00-23:59; Apr 30 00:00-14:00)",
            "access:conditional",
        )
        self.assertTrue(parsed["supported"], parsed)
        self.assertEqual(parsed["condition_type"], "multi_clause")

        cases = [
            (datetime(2026, 4, 29, 23, 30), True),
            (datetime(2026, 4, 30, 10, 0), True),
            (datetime(2026, 4, 30, 15, 0), False),
        ]

        for dt, expected in cases:
            with self.subTest(dt=dt):
                result = evaluate_conditional(parsed, dt, "motorcar")
                self.assertEqual(result["active"], expected)

    def test_unsupported_branch_fails_closed(self):
        parsed = parse_conditional(
            "no @ (Fr 19:00-23:59; invalid_condition)"
        )
        self.assertFalse(parsed["supported"], parsed)


if __name__ == "__main__":
    unittest.main()
