import sys
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.review_store import ReviewStore

class ReviewStoreTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ReviewStore(
            Path(self.temp.name) / "test.db"
        )

        import sqlite3
        with sqlite3.connect(self.store.db_path) as conn:
            conn.executescript(
                (ROOT / "database/schema.sql").read_text(
                    encoding="utf-8"
                )
            )

        self.item = self.store.add_finding(
            "relation", 8046323,
            "VIA_NODE_NOT_IN_TO",
            "Nút via không khớp điểm nối",
            {"via": 3438971776, "actual_node": 11297973815}
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_decision_and_history(self):
        result = self.store.decide(
            self.item, "deferred", "Kiểm tra sau"
        )
        self.assertEqual(result["status"], "deferred")
        self.assertEqual(len(self.store.history(self.item)), 1)

    def test_correction_and_undo(self):
        self.store.correct(
            self.item, "via", "11297973815",
            note="Đã xác nhận vị trí nút"
        )
        overrides = self.store.get_overrides(
            "relation", 8046323
        )
        self.assertEqual(len(overrides), 1)

        self.store.undo_override(overrides[0]["id"])
        self.assertEqual(
            self.store.get_overrides("relation", 8046323), []
        )
        self.assertEqual(
            self.store.get_item(self.item)["status"], "pending"
        )


    def test_reimport_keeps_id_status_and_history(self):
        details = {
            "via": 3438971776,
            "actual_node": 11297973815
        }

        # Người dùng đã quyết định kiểm tra sau.
        self.store.decide(
            self.item, "deferred", "Chờ xác minh thực địa"
        )

        # Nhập lại cùng phát hiện nhưng timestamp thay đổi.
        second_id = self.store.add_finding(
            "relation",
            8046323,
            "VIA_NODE_NOT_IN_TO",
            "Nút via không khớp điểm nối",
            {
                **details,
                "dataset_timestamp": "2026-12-03T10:00:00Z"
            }
        )

        self.assertEqual(second_id, self.item)
        self.assertEqual(
            self.store.get_item(self.item)["status"],
            "deferred"
        )
        self.assertEqual(len(self.store.history(self.item)), 1)

        with self.store.connect() as conn:
            count = conn.execute("""
                SELECT COUNT(*) FROM review_items
                WHERE osm_type = 'relation'
                  AND osm_id = 8046323
                  AND rule_code = 'VIA_NODE_NOT_IN_TO'
            """).fetchone()[0]

        self.assertEqual(count, 1)

if __name__ == "__main__":
    unittest.main(verbosity=2)
