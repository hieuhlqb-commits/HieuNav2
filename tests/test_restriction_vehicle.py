import unittest

from scripts.restriction_vehicle import (
    get_restriction,
    vehicle_access,
    evaluate_restriction,
)


class VehicleRestrictionTest(unittest.TestCase):

    def test_motorcycle_specific(self):
        tags = {"restriction:motorcycle": "no_u_turn"}

        self.assertEqual(
            get_restriction(tags, "motorcycle")[0],
            "no_u_turn"
        )
        self.assertIsNone(
            get_restriction(tags, "motorcar")[0]
        )

    def test_except_motorcycle(self):
        tags = {
            "restriction": "no_u_turn",
            "except": "bicycle;motorcycle;moped"
        }

        self.assertEqual(
            get_restriction(tags, "motorcar")[0],
            "no_u_turn"
        )
        self.assertIsNone(
            get_restriction(tags, "motorcycle")[0]
        )

    def test_default_restriction(self):
        tags = {"restriction": "no_left_turn"}

        self.assertEqual(
            get_restriction(tags, "motorcar")[0],
            "no_left_turn"
        )

    def test_vehicle_access_denied(self):
        result = vehicle_access(
            {"motorcar": "no"}, "motorcar"
        )
        self.assertFalse(result[0])

    def test_vehicle_access_unknown(self):
        result = vehicle_access({}, "motorcar")
        self.assertIsNone(result[0])

    def test_evaluate_motorcycle_relation(self):
        result = evaluate_restriction(
            {"restriction:motorcycle": "no_u_turn"},
            "motorcycle"
        )
        self.assertTrue(result["applies"])
        self.assertEqual(result["restriction"], "no_u_turn")


if __name__ == "__main__":
    unittest.main(verbosity=2)
