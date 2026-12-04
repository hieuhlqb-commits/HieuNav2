#!/usr/bin/env python3
import ast
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.review_store import ReviewStore

REPORT = ROOT / "reports" / "restriction_connectivity.csv"

def main():
    if not REPORT.exists():
        raise SystemExit(f"Không tìm thấy: {REPORT}")

    store = ReviewStore()
    processed = 0
    skipped = 0

    with REPORT.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)

        for row in rows:
            flags_text = row.get("flags", "").strip()

            if not flags_text or flags_text == "CONNECTED":
                skipped += 1
                continue

            relation_id = int(row["relation_id"])
            flags = [
                x.strip() for x in flags_text.split(";") if x.strip()
            ]

            try:
                members = ast.literal_eval(row.get("members", "[]"))
            except (ValueError, SyntaxError):
                members = []

            details = {
                "flags": flags,
                "restriction": row.get("restriction", ""),
                "members": members,
                "source": "restriction_connectivity",
                "requires_manual_review": True
            }

            store.add_finding(
                osm_type="relation",
                osm_id=relation_id,
                rule_code="OSM_RESTRICTION_CONNECTIVITY",
                summary="; ".join(flags),
                details=details,
                severity="warning"
            )
            processed += 1

    print("CONNECTIVITY IMPORT COMPLETE")
    print("Processed:", processed)
    print("Skipped:", skipped)

    with store.connect() as conn:
        for row in conn.execute("""
            SELECT rule_code, status, COUNT(*)
            FROM review_items
            GROUP BY rule_code, status
            ORDER BY rule_code, status
        """):
            print(row)

if __name__ == "__main__":
    main()
