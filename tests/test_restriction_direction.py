import unittest

from scripts.restriction_direction import (
    effective_oneway,
    can_approach,
    can_depart,
    can_traverse_way,
    check_via_node_direction,
    find_directed_via_chain,
)


class DirectionTest(unittest.TestCase):

    def test_oneway_forward(self):
        tags = {"oneway": "yes"}
        self.assertTrue(can_approach([1, 2, 3], 3, tags))
        self.assertFalse(can_approach([1, 2, 3], 1, tags))
        self.assertTrue(can_depart([1, 2, 3], 1, tags))
        self.assertFalse(can_depart([1, 2, 3], 3, tags))

    def test_oneway_reverse(self):
        tags = {"oneway": "-1"}
        self.assertTrue(can_approach([1, 2, 3], 1, tags))
        self.assertFalse(can_approach([1, 2, 3], 3, tags))
        self.assertTrue(can_depart([1, 2, 3], 3, tags))
        self.assertFalse(can_depart([1, 2, 3], 1, tags))

    def test_two_way(self):
        tags = {"oneway": "no"}
        self.assertTrue(can_approach([1, 2, 3], 1, tags))
        self.assertTrue(can_depart([1, 2, 3], 3, tags))

    def test_roundabout_default_oneway(self):
        self.assertEqual(
            effective_oneway({"junction": "roundabout"}),
            "forward"
        )

    def test_via_way_direction(self):
        nodes = [1, 2, 3]
        self.assertTrue(
            can_traverse_way(nodes, 1, 3, {"oneway": "yes"})
        )
        self.assertFalse(
            can_traverse_way(nodes, 3, 1, {"oneway": "yes"})
        )
        self.assertTrue(
            can_traverse_way(nodes, 3, 1, {"oneway": "-1"})
        )

    def test_via_node_wrong_direction(self):
        from_way = {
            "nodes": [1, 2, 3],
            "tags": {"oneway": "yes"}
        }
        to_way = {
            "nodes": [4, 3, 5],
            "tags": {"oneway": "yes"}
        }

        ok, flag = check_via_node_direction(
            from_way, 3, to_way
        )
        self.assertTrue(ok)
        self.assertEqual(flag, "DIRECTION_OK")

    def test_via_chain(self):
        from_way = {
            "nodes": [1, 2],
            "tags": {"oneway": "yes"}
        }
        via_ways = [
            {"nodes": [3, 4], "tags": {}},
            {"nodes": [2, 3], "tags": {}},
        ]
        to_way = {
            "nodes": [4, 5],
            "tags": {"oneway": "yes"}
        }

        self.assertTrue(
            find_directed_via_chain(
                from_way, via_ways, to_way
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
