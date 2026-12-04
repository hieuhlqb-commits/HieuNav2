#!/usr/bin/env python3
import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.review_store import ReviewStore

store = ReviewStore()

def show_item(item):
    print("\n" + "=" * 65)
    print("ID:", item["id"])
    print("OSM:", item["osm_type"], item["osm_id"])
    print("RULE:", item["rule_code"])
    print("STATUS:", item["status"])
    print("SEVERITY:", item["severity"])
    print("SUMMARY:", item["summary"])
    print("\nCHI TIẾT:")
    print(json.dumps(
        json.loads(item["details_json"]),
        ensure_ascii=False, indent=2
    ))
    print("=" * 65)

def list_items():
    statuses = {
        "1": None,
        "2": "pending",
        "3": "verified",
        "4": "corrected",
        "5": "ignored",
        "6": "deferred",
        "7": "stale"
    }

    print("""
DANH SÁCH PHÁT HIỆN
1. Tất cả
2. Chờ xác nhận
3. Đã xác nhận
4. Đã hiệu chỉnh
5. Đã bỏ qua
6. Kiểm tra sau
7. Dữ liệu cũ cần xem lại
""")

    choice = input("Chọn trạng thái: ").strip()
    if choice not in statuses:
        print("Lựa chọn không hợp lệ.")
        return

    items = store.list_items(status=statuses[choice], limit=500)

    if not items:
        print("Không có phát hiện.")
        return

    print(f"\nCó {len(items)} phát hiện:")
    for i, item in enumerate(items, 1):
        print(
            f"{i:3}. {item['osm_type']}/{item['osm_id']} | "
            f"{item['status']} | {item['rule_code']} | "
            f"{item['summary']}"
        )

    selected = input("\nNhập số thứ tự để xem chi tiết (Enter để thoát): ").strip()
    if not selected:
        return

    try:
        item = items[int(selected) - 1]
    except (ValueError, IndexError):
        print("Số thứ tự không hợp lệ.")
        return

    show_item(item)
    manage_item(item)

def manage_item(item):
    print("""
XỬ LÝ PHÁT HIỆN
1. Xác nhận dữ liệu hiện tại đúng
2. Hiệu chỉnh một giá trị
3. Bỏ qua cảnh báo
4. Để kiểm tra sau
5. Xem lịch sử
6. Hoàn tác hiệu chỉnh
0. Quay lại
""")

    action = input("Chọn thao tác: ").strip()

    try:
        if action == "1":
            note = input("Ghi chú xác nhận: ")
            store.decide(item["id"], "verified", note)
            print("Đã lưu xác nhận.")

        elif action == "2":
            field = input("Tên trường cần sửa: ").strip()
            value = input("Giá trị mới: ").strip()
            vehicle = input("Phạm vi xe (all/motorcar/motorcycle/hgv...): ").strip() or "all"
            condition = input("Điều kiện thời gian (nếu có): ").strip() or None
            note = input("Lý do hiệu chỉnh: ")

            store.correct(
                item["id"], field, value,
                vehicle_scope=vehicle,
                condition_text=condition,
                note=note
            )
            print("Đã lưu hiệu chỉnh riêng. Chưa áp dụng vào định tuyến.")

        elif action == "3":
            note = input("Lý do bỏ qua: ")
            store.decide(item["id"], "ignored", note)
            print("Đã lưu trạng thái bỏ qua.")

        elif action == "4":
            note = input("Ghi chú: ")
            store.decide(item["id"], "deferred", note)
            print("Đã chuyển sang kiểm tra sau.")

        elif action == "5":
            history = store.history(item["id"])
            for entry in history:
                print(
                    entry["id"], entry["action"],
                    entry["created_at"], entry["note"]
                )

        elif action == "6":
            overrides = store.get_overrides(
                item["osm_type"], item["osm_id"]
            )
            if not overrides:
                print("Không có hiệu chỉnh đang hoạt động.")
                return

            for override in overrides:
                if override["review_item_id"] == item["id"]:
                    print(
                        override["id"],
                        override["field_name"],
                        "=", override["override_value"],
                        "Xe:", override["vehicle_scope"]
                    )

            oid = input("Nhập ID hiệu chỉnh cần hoàn tác: ").strip()
            if oid:
                store.undo_override(int(oid))
                print("Đã hoàn tác.")

        elif action == "0":
            return
        else:
            print("Lựa chọn không hợp lệ.")

    except Exception as exc:
        print("LỖI:", exc)

def main():
    while True:
        print("""
========================================
       HIEUNAV 2.0 - REVIEW CENTER
========================================
1. Xem và xử lý phát hiện
2. Thống kê
0. Thoát
""")
        choice = input("Lựa chọn: ").strip()

        if choice == "1":
            list_items()

        elif choice == "2":
            with store.connect() as conn:
                for row in conn.execute("""
                    SELECT rule_code, status, COUNT(*) AS total
                    FROM review_items
                    GROUP BY rule_code, status
                    ORDER BY rule_code, status
                """):
                    print(tuple(row))

        elif choice == "0":
            break

        else:
            print("Lựa chọn không hợp lệ.")

if __name__ == "__main__":
    main()
