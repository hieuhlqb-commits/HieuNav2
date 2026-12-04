#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.review_store import ReviewStore

REPORT = ROOT / "reports" / "restriction_audit.json"

def main():
    if not REPORT.exists():
        raise SystemExit(f"Không tìm thấy báo cáo: {REPORT}")

    data = json.loads(REPORT.read_text(encoding="utf-8"))
    store = ReviewStore()

    imported = 0

    for issue in data.get("issues", []):
        relation_id = issue.get("relation_id")
        flags = issue.get("flags", [])
        tags = issue.get("tags", {})
        members = issue.get("members", [])

        if relation_id is None:
            continue

        details = {
            "flags": flags,
            "tags": tags,
            "members": members,
            "source": "restriction_audit",
            "dataset_timestamp": data.get("generated_at")
        }

        item_id = store.add_finding(
            osm_type="relation",
            osm_id=relation_id,
            rule_code="OSM_RESTRICTION_AUDIT",
            summary="; ".join(flags) or "OSM restriction cần kiểm tra",
            details=details,
            severity="warning"
        )
        imported += 1

    pending = store.list_items(status="pending", limit=10000)

    print("IMPORT COMPLETE")
    print("Issues in report:", len(data.get("issues", [])))
    print("Processed:", imported)
    print("Pending in database:", len(pending))

if __name__ == "__main__":
    main()
