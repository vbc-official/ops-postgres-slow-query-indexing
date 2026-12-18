#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");

const SKILL_SPEC = {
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
};

function buildTemplate() {
  const tpl = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    tpl[item.field] = "";
  }
  return tpl;
}

function validateInput(payload) {
  const present = [];
  const missing = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const val = payload[item.field];
    if (val === undefined || val === null || String(val).trim() === "") missing.push(item.field);
    else present.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const score = total > 0 ? Math.round((present.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missing.length === 0, readinessPercent: score, presentFields: present, missingFields: missing };
}

function renderFullPlaybook(payload) {
  const val = validateInput(payload || {});
  const out = [
    `# Playbook: [${SKILL_SPEC.id}] ${SKILL_SPEC.title}`,
    `Ready: ${val.ready} (${val.readinessPercent}%)`,
    "",
    "## Steps",
  ];
  SKILL_SPEC.workflowSteps.forEach((s, i) => {
    out.push(`${i + 1}. ${s.stepTitle}`);
    s.actions.forEach((a) => out.push(`   - ${a}`));
  });
  out.push("", "## Rules");
  SKILL_SPEC.rules.forEach((r) => out.push(`- ${r}`));
  return out.join("\n");
}

function main() {
  const args = process.argv.slice(2);
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const target = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(target, JSON.stringify(buildTemplate(), null, 2) + "\n", "utf8");
    console.log("Created template:", target);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const result = validateInput(JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")));
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  if (args.includes("--checklist")) {
    SKILL_SPEC.checklist.forEach((item, i) => console.log(`${i + 1}. [ ] ${item}`));
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    requiredFields: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (require.main === module) {
  main();
}

module.exports = { SKILL_SPEC, buildTemplate, validateInput };
