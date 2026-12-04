import unittest

from scripts.restriction_geometry import (
    via_way_chain_connected,
    restriction_value,
)


class RestrictionGeometryTest(unittest.TestCase):

    def test_reversed_member_order_and_way_direction(self):
        # Chuỗi đúng:
        # from -> 707880620 -> 1240803871
        # -> 962493740 -> 962493741 -> to
        from_nodes = [1699536660, 4828452367]

        via_ways = [
            [4828452375, 14018149358],  # 962493741
            [14018149354, 4828452375],  # 962493740
            [5716268127, 14018149354],  # 1240803871
            [4828452367, 5716268127],   # 707880620
        ]

        to_nodes = [14018149358, 4828452374]

        self.assertTrue(
            via_way_chain_connected(from_nodes, via_ways, to_nodes)
        )

    def test_motorcycle_restriction_chain(self):
        from_nodes = [10825873723, 10825873714]

        via_ways = [
            [7378973531, 1833101638],
            [1833101638, 10825873714],
        ]

        to_nodes = [7378973531, 3628303467]

        self.assertTrue(
            via_way_chain_connected(from_nodes, via_ways, to_nodes)
        )

    def test_real_disconnection(self):
        from_nodes = [1, 2]
        via_ways = [[3, 4]]
        to_nodes = [5, 6]

        self.assertFalse(
            via_way_chain_connected(from_nodes, via_ways, to_nodes)
        )

    def test_motorcycle_tag_is_detected(self):
        result = restriction_value({
            "type": "restriction",
            "restriction:motorcycle": "no_u_turn"
        })
        self.assertEqual(
            result, "restriction:motorcycle=no_u_turn"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
