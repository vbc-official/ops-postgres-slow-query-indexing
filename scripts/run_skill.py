#!/usr/bin/env python3
"""Python runner and input validator for ops-postgres-slow-query-indexing."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "438",
  "slug": "ops-postgres-slow-query-indexing",
  "title": "Phân tích truy vấn chậm PostgreSQL (EXPLAIN ANALYZE) và tối ưu Index",
  "description": "Hướng dẫn phát hiện các truy vấn chậm nhất trong PostgreSQL thông qua pg_stat_statements, đọc hiểu kế hoạch thực thi EXPLAIN (ANALYZE, BUFFERS), phân biệt Sequential Scan và Index Scan, đồng thời tạo Index an toàn trên Production bằng CONCURRENTLY.",
  "category": "Hạ tầng Cloud, VPS, DevOps & SecOps",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Truy vấn nghi vấn hoặc pg_stat_statements",
      "detail": "Câu lệnh SQL chậm cụ thể hoặc top 10 truy vấn tốn tổng thời gian (total_exec_time) nhất."
    },
    {
      "field": "Cấu trúc bảng & Index hiện tại",
      "detail": "Kết quả \\d+ table_name gồm kiểu dữ liệu các cột, khóa ngoại và các index đang có."
    },
    {
      "field": "Quy mô dữ liệu & Tần suất ghi",
      "detail": "Số lượng dòng hiện tại của bảng và tỷ lệ Đọc/Ghi (Read/Write ratio)."
    },
    {
      "field": "Bản sao Staging/Replica (nếu có)",
      "detail": "Môi trường an toàn để chạy thử nghiệm EXPLAIN ANALYZE với các câu lệnh ghi/sửa."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Bật pg_stat_statements và săn tìm truy vấn tốn tài nguyên nhất",
      "actions": [
        "Đảm bảo extension pg_stat_statements được kích hoạt để thống kê các truy vấn theo total_exec_time, mean_exec_time và shared_blks_read.",
        "Lọc ra top 10 truy vấn chiếm nhiều tổng thời gian CPU/I/O nhất (không chỉ nhìn câu chạy lâu nhất mà cả câu chạy 50ms nhưng lặp lại 10.000 lần/phút)."
      ]
    },
    {
      "stepTitle": "Đọc hiểu kế hoạch thực thi bằng EXPLAIN (ANALYZE, BUFFERS)",
      "actions": [
        "Chạy EXPLAIN (ANALYZE, BUFFERS) trên câu truy vấn SELECT (hoặc bọc trong BEGIN; ... ROLLBACK; trên môi trường test nếu là UPDATE/DELETE).",
        "Kiểm tra các dấu hiệu đỏ: Seq Scan trên bảng lớn, chênh lệch lớn giữa Estimated Rows và Actual Rows (do thiếu ANALYZE), Sort Method: external merge Disk, hoặc Nested Loop lặp hàng nghìn lần."
      ]
    },
    {
      "stepTitle": "Thiết kế Index tối ưu và sửa lỗi Anti-pattern trong SQL",
      "actions": [
        "Thiết kế Composite Index theo thứ tự: các cột so sánh bằng (=) đặt trước, cột phạm vi (>, <, BETWEEN) hoặc ORDER BY đặt sau; cân nhắc Partial Index (WHERE deleted_at IS NULL) cho dữ liệu xóa mềm.",
        "Sửa các lỗi khiến Postgres không dùng được Index: bọc hàm lên cột đang index (ví dụ WHERE LOWER(email) = ... hoặc DATE(created_at) = ...), hoặc dùng LIKE '%keyword%' không có pg_trgm."
      ]
    },
    {
      "stepTitle": "Tạo Index an toàn trên Production không khóa bảng",
      "actions": [
        "Luôn sử dụng CREATE INDEX CONCURRENTLY idx_name ON table_name (...); để không chặn thao tác INSERT/UPDATE/DELETE trên Production.",
        "Lưu ý CREATE INDEX CONCURRENTLY không thể chạy bên trong một transaction block; nếu thất bại cần kiểm tra index INVALID và dọn dẹp trước khi tạo lại."
      ]
    },
    {
      "stepTitle": "Xác nhận hiệu quả và dọn dẹp Index thừa",
      "actions": [
        "Chạy lại EXPLAIN (ANALYZE, BUFFERS) để xác nhận thời gian thực thi (Execution Time) và số lượng Buffers đọc từ đĩa giảm mạnh.",
        "Kiểm tra pg_stat_user_indexes để phát hiện các index có idx_scan = 0 (không bao giờ được dùng) và loại bỏ để giảm chi phí ghi."
      ]
    }
  ],
  "rules": [
    "Quy tắc Vàng Production Index: BẮT BUỘC dùng từ khóa CONCURRENTLY khi tạo hoặc xóa index trên bảng đang phục vụ lưu lượng thật.",
    "Quy tắc SARGable: Không bao giờ áp dụng hàm toán học/chuỗi lên cột bên trái phép so sánh trong WHERE; hãy viết lại điều kiện theo khoảng giá trị (ví dụ created_at >= '2026-01-01' AND created_at < '2026-01-02').",
    "Đừng tạo quá nhiều Index trên một bảng ghi nhiều: mỗi Index thêm vào làm chậm tốc độ INSERT/UPDATE."
  ],
  "pitfalls": [
    "Chạy CREATE INDEX thông thường trên bảng có vài triệu dòng vào giờ cao điểm làm treo toàn bộ ứng dụng do khóa ghi.",
    "Tạo Index đơn lẻ cho từng cột thay vì một Composite Index phù hợp với truy vấn WHERE a = ? AND b = ? ORDER BY c DESC.",
    "Chỉ nhìn vào thời gian chạy trung bình mà bỏ qua các truy vấn N+1 từ ORM chạy hàng triệu lần mỗi ngày."
  ],
  "checklist": [
    "Danh sách Top truy vấn chậm từ pg_stat_statements trước khi tối ưu.",
    "Kết quả EXPLAIN (ANALYZE, BUFFERS) so sánh trước và sau khi tối ưu.",
    "Script migration sử dụng CREATE INDEX CONCURRENTLY (tách ngoài transaction).",
    "Danh sách Index dư thừa (idx_scan = 0) đề xuất dọn dẹp."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
