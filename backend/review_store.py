#!/usr/bin/env python3
import json
import sqlite3
import hashlib
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "database" / "hieunav_review.db"

STATUSES = {
    "pending", "verified", "corrected",
    "ignored", "deferred", "stale"
}

def now():
    return datetime.now(timezone.utc).isoformat()

def fingerprint(data):
    raw = json.dumps(data, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

class ReviewStore:
    def __init__(self, db_path=DB):
        self.db_path = str(db_path)

    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def add_finding(
        self, osm_type, osm_id, rule_code,
        summary, details, severity="warning",
        dataset_id=None
    ):
        if osm_type not in {"node", "way", "relation"}:
            raise ValueError("Invalid OSM type")

        # Metadata thay đổi theo lần tạo báo cáo không được
        # tham gia xác định danh tính của phát hiện.
        stable_details = dict(details)
        stable_details.pop("dataset_timestamp", None)
        fp = fingerprint(stable_details)

        details_json = json.dumps(details, ensure_ascii=False)
        timestamp = now()

        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")

            # Tìm các phát hiện cũ cùng đối tượng và quy tắc.
            candidates = conn.execute("""
                SELECT * FROM review_items
                WHERE osm_type = ? AND osm_id = ? AND rule_code = ?
            """, (osm_type, int(osm_id), rule_code)).fetchall()

            for row in candidates:
                old_details = json.loads(row["details_json"] or "{}")
                old_stable = dict(old_details)
                old_stable.pop("dataset_timestamp", None)

                if fingerprint(old_stable) == fp:
                    # Giữ ID, trạng thái và lịch sử người dùng.
                    try:
                        conn.execute("""
                            UPDATE review_items
                            SET fingerprint = ?,
                                summary = ?,
                                severity = ?,
                                details_json = ?,
                                dataset_id = COALESCE(?, dataset_id),
                                updated_at = ?
                            WHERE id = ?
                        """, (
                            fp, summary, severity, details_json,
                            dataset_id, timestamp, row["id"]
                        ))
                    except sqlite3.IntegrityError:
                        # Nếu fingerprint đã tồn tại ở bản ghi khác,
                        # giữ fingerprint cũ để tránh mất dữ liệu.
                        conn.execute("""
                            UPDATE review_items
                            SET summary = ?,
                                severity = ?,
                                details_json = ?,
                                dataset_id = COALESCE(?, dataset_id),
                                updated_at = ?
                            WHERE id = ?
                        """, (
                            summary, severity, details_json,
                            dataset_id, timestamp, row["id"]
                        ))

                    return row["id"]

            # Không có phát hiện tương ứng: tạo bản ghi mới.
            item_id = f"{osm_type}/{osm_id}/{rule_code}/{fp[:12]}"

            conn.execute("""
                INSERT OR IGNORE INTO review_items (
                    id, osm_type, osm_id, rule_code,
                    fingerprint, severity, summary,
                    details_json, dataset_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item_id, osm_type, int(osm_id), rule_code,
                fp, severity, summary, details_json, dataset_id
            ))

            return item_id

    def get_item(self, item_id):
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM review_items WHERE id = ?",
                (item_id,)
            ).fetchone()
        return dict(row) if row else None

    def list_items(self, status=None, limit=100):
        with self.connect() as conn:
            if status:
                rows = conn.execute("""
                    SELECT * FROM review_items
                    WHERE status = ?
                    ORDER BY created_at DESC LIMIT ?
                """, (status, limit)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT * FROM review_items
                    ORDER BY created_at DESC LIMIT ?
                """, (limit,)).fetchall()
        return [dict(row) for row in rows]

    def decide(self, item_id, action, note=""):
        if action not in STATUSES - {"pending", "stale"}:
            raise ValueError("Invalid decision")

        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")

            row = conn.execute(
                "SELECT * FROM review_items WHERE id = ?",
                (item_id,)
            ).fetchone()

            if not row:
                raise KeyError("Review item not found")

            before = dict(row)
            timestamp = now()

            conn.execute("""
                UPDATE review_items
                SET status = ?, updated_at = ?
                WHERE id = ?
            """, (action, timestamp, item_id))

            after = dict(conn.execute(
                "SELECT * FROM review_items WHERE id = ?",
                (item_id,)
            ).fetchone())

            conn.execute("""
                INSERT INTO review_history (
                    review_item_id, action, before_json,
                    after_json, note
                ) VALUES (?, ?, ?, ?, ?)
            """, (
                item_id, action,
                json.dumps(before, ensure_ascii=False),
                json.dumps(after, ensure_ascii=False),
                note
            ))

        return after

    def correct(
        self, item_id, field_name, new_value,
        vehicle_scope="all", condition_text=None,
        note=""
    ):
        if not field_name or new_value is None:
            raise ValueError("Field and corrected value are required")

        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")

            row = conn.execute(
                "SELECT * FROM review_items WHERE id = ?",
                (item_id,)
            ).fetchone()

            if not row:
                raise KeyError("Review item not found")

            before = dict(row)
            details = json.loads(row["details_json"])
            original = details.get(field_name)

            conn.execute("""
                INSERT INTO overrides (
                    review_item_id, osm_type, osm_id,
                    field_name, original_value, override_value,
                    vehicle_scope, condition_text, base_fingerprint
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item_id, row["osm_type"], row["osm_id"],
                field_name,
                None if original is None else str(original),
                str(new_value), vehicle_scope,
                condition_text, row["fingerprint"]
            ))

            conn.execute("""
                UPDATE review_items
                SET status = 'corrected', updated_at = ?
                WHERE id = ?
            """, (now(), item_id))

            after = dict(conn.execute(
                "SELECT * FROM review_items WHERE id = ?",
                (item_id,)
            ).fetchone())

            conn.execute("""
                INSERT INTO review_history (
                    review_item_id, action, before_json,
                    after_json, note
                ) VALUES (?, 'corrected', ?, ?, ?)
            """, (
                item_id,
                json.dumps(before, ensure_ascii=False),
                json.dumps(after, ensure_ascii=False),
                note
            ))

        return after

    def get_overrides(self, osm_type=None, osm_id=None):
        query = "SELECT * FROM overrides WHERE active = 1"
        params = []

        if osm_type:
            query += " AND osm_type = ?"
            params.append(osm_type)

        if osm_id is not None:
            query += " AND osm_id = ?"
            params.append(int(osm_id))

        query += " ORDER BY id DESC"

        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return [dict(row) for row in rows]

    def undo_override(self, override_id, note="Undo correction"):
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")

            override = conn.execute(
                "SELECT * FROM overrides WHERE id = ? AND active = 1",
                (override_id,)
            ).fetchone()

            if not override:
                raise KeyError("Active override not found")

            item_id = override["review_item_id"]

            conn.execute("""
                UPDATE overrides SET active = 0, updated_at = ?
                WHERE id = ?
            """, (now(), override_id))

            remaining = conn.execute("""
                SELECT COUNT(*) FROM overrides
                WHERE review_item_id = ? AND active = 1
            """, (item_id,)).fetchone()[0]

            new_status = "corrected" if remaining else "pending"

            conn.execute("""
                UPDATE review_items
                SET status = ?, updated_at = ?
                WHERE id = ?
            """, (new_status, now(), item_id))

            conn.execute("""
                INSERT INTO review_history (
                    review_item_id, action, before_json,
                    after_json, note
                ) VALUES (?, 'undo_override', ?, ?, ?)
            """, (
                item_id,
                json.dumps(dict(override), ensure_ascii=False),
                json.dumps({"active": False}, ensure_ascii=False),
                note
            ))

        return True

    def history(self, item_id):
        with self.connect() as conn:
            rows = conn.execute("""
                SELECT * FROM review_history
                WHERE review_item_id = ?
                ORDER BY id ASC
            """, (item_id,)).fetchall()
        return [dict(row) for row in rows]
