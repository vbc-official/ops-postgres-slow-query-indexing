# Phân tích truy vấn chậm PostgreSQL (EXPLAIN ANALYZE) và tối ưu Index

> **Nhóm chuyên môn:** Hạ tầng Cloud, VPS, DevOps & SecOps | **Kho độc lập:** `vbc-official/ops-postgres-slow-query-indexing` | **Giấy phép:** MIT

Hướng dẫn phát hiện các truy vấn chậm nhất trong PostgreSQL thông qua pg_stat_statements, đọc hiểu kế hoạch thực thi EXPLAIN (ANALYZE, BUFFERS), phân biệt Sequential Scan và Index Scan, đồng thời tạo Index an toàn trên Production bằng CONCURRENTLY.

---

## 1. Chức năng cốt lõi của Skill

Skill này giúp AI Agent và người dùng thực hiện trọn vẹn nghiệp vụ **Phân tích truy vấn chậm PostgreSQL (EXPLAIN ANALYZE) và tối ưu Index** theo quy trình chuẩn hóa:
1. **Kiểm tra & thu thập đủ đầu vào bắt buộc:** Tự động rà soát 4 trường dữ liệu đầu vào trước khi xử lý.
2. **Thực thi theo quy trình 5 bước chuẩn:** Dẫn dắt từng bước từ phân tích điều kiện, áp dụng căn cứ pháp lý đến hoàn thiện hồ sơ/kết quả đầu ra.
3. **Kiểm soát rủi ro & nghiệm thu:** Áp dụng các quy tắc kiểm soát bắt buộc, cảnh báo lỗi thường gặp và xuất checklist nghiệm thu 4 điểm.

## 2. Khi nào kích hoạt & Câu lệnh gọi mẫu

- API trả về chậm hàng giây, CPU của máy chủ PostgreSQL tăng cao dù lượng người dùng không quá lớn.
- Bảng dữ liệu phát triển lên hàng trăm nghìn hoặc hàng triệu dòng và các truy vấn lọc/sắp xếp bắt đầu nghẽn.
- Cần rà soát và tối ưu chỉ mục (Index) trước các đợt tăng trưởng lưu lượng lớn.

**Ví dụ câu lệnh gọi AI Agent (Prompt mẫu):**
- *"Áp dụng skill `ops-postgres-slow-query-indexing` để thực hiện: Phân tích truy vấn chậm PostgreSQL (EXPLAIN ANALYZE) và tối ưu Index."*
- *"Kiểm tra dữ liệu đầu vào và lập checklist nghiệm thu cho nghiệp vụ Phân tích truy vấn chậm PostgreSQL (EXPLAIN ANALYZE) và tối ưu Index."*
- *"Hướng dẫn chi tiết từng bước và cảnh báo lỗi thường gặp khi làm Phân tích truy vấn chậm PostgreSQL (EXPLAIN ANALYZE) và tối ưu Index."*

## 3. Căn cứ pháp lý & Chuẩn nghiệp vụ

- PostgreSQL Official Documentation về Using EXPLAIN, pg_stat_statements và Concurrent Index Builds.
- Quy tắc thiết kế Composite Index (Equality trước, Range/Sort sau) và Covering Index (INCLUDE).
- Nguyên tắc Vận hành DB Production: không tạo/xóa index gây khóa ghi bảng (Table Lock) trong giờ cao điểm.

## 4. Dữ liệu đầu vào cần chuẩn bị

| Trường dữ liệu | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Truy vấn nghi vấn hoặc pg_stat_statements** | Câu lệnh SQL chậm cụ thể hoặc top 10 truy vấn tốn tổng thời gian (total_exec_time) nhất. |
| **Cấu trúc bảng & Index hiện tại** | Kết quả \d+ table_name gồm kiểu dữ liệu các cột, khóa ngoại và các index đang có. |
| **Quy mô dữ liệu & Tần suất ghi** | Số lượng dòng hiện tại của bảng và tỷ lệ Đọc/Ghi (Read/Write ratio). |
| **Bản sao Staging/Replica (nếu có)** | Môi trường an toàn để chạy thử nghiệm EXPLAIN ANALYZE với các câu lệnh ghi/sửa. |

**Mẫu JSON đầu vào (`input.json`):**
```json
{
  "Truy vấn nghi vấn hoặc pg_stat_statements": "<Câu lệnh SQL chậm cụ thể hoặc top 10 truy vấn tố>",
  "Cấu trúc bảng & Index hiện tại": "<Kết quả \\d+ table_name gồm kiểu dữ liệu các cột,>",
  "Quy mô dữ liệu & Tần suất ghi": "<Số lượng dòng hiện tại của bảng và tỷ lệ Đọc/Ghi>",
  "Bản sao Staging/Replica (nếu có)": "<Môi trường an toàn để chạy thử nghiệm EXPLAIN AN>"
}
```

## 5. Quy trình thực hiện chi tiết từng bước

### Bước 1: Bật pg_stat_statements và săn tìm truy vấn tốn tài nguyên nhất
  - Đảm bảo extension pg_stat_statements được kích hoạt để thống kê các truy vấn theo total_exec_time, mean_exec_time và shared_blks_read.
  - Lọc ra top 10 truy vấn chiếm nhiều tổng thời gian CPU/I/O nhất (không chỉ nhìn câu chạy lâu nhất mà cả câu chạy 50ms nhưng lặp lại 10.000 lần/phút).

### Bước 2: Đọc hiểu kế hoạch thực thi bằng EXPLAIN (ANALYZE, BUFFERS)
  - Chạy EXPLAIN (ANALYZE, BUFFERS) trên câu truy vấn SELECT (hoặc bọc trong BEGIN; ... ROLLBACK; trên môi trường test nếu là UPDATE/DELETE).
  - Kiểm tra các dấu hiệu đỏ: Seq Scan trên bảng lớn, chênh lệch lớn giữa Estimated Rows và Actual Rows (do thiếu ANALYZE), Sort Method: external merge Disk, hoặc Nested Loop lặp hàng nghìn lần.

### Bước 3: Thiết kế Index tối ưu và sửa lỗi Anti-pattern trong SQL
  - Thiết kế Composite Index theo thứ tự: các cột so sánh bằng (=) đặt trước, cột phạm vi (>, <, BETWEEN) hoặc ORDER BY đặt sau; cân nhắc Partial Index (WHERE deleted_at IS NULL) cho dữ liệu xóa mềm.
  - Sửa các lỗi khiến Postgres không dùng được Index: bọc hàm lên cột đang index (ví dụ WHERE LOWER(email) = ... hoặc DATE(created_at) = ...), hoặc dùng LIKE '%keyword%' không có pg_trgm.

### Bước 4: Tạo Index an toàn trên Production không khóa bảng
  - Luôn sử dụng CREATE INDEX CONCURRENTLY idx_name ON table_name (...); để không chặn thao tác INSERT/UPDATE/DELETE trên Production.
  - Lưu ý CREATE INDEX CONCURRENTLY không thể chạy bên trong một transaction block; nếu thất bại cần kiểm tra index INVALID và dọn dẹp trước khi tạo lại.

### Bước 5: Xác nhận hiệu quả và dọn dẹp Index thừa
  - Chạy lại EXPLAIN (ANALYZE, BUFFERS) để xác nhận thời gian thực thi (Execution Time) và số lượng Buffers đọc từ đĩa giảm mạnh.
  - Kiểm tra pg_stat_user_indexes để phát hiện các index có idx_scan = 0 (không bao giờ được dùng) và loại bỏ để giảm chi phí ghi.

## 6. Công thức, Định mức & Quy tắc kiểm soát

- Quy tắc Vàng Production Index: BẮT BUỘC dùng từ khóa CONCURRENTLY khi tạo hoặc xóa index trên bảng đang phục vụ lưu lượng thật.
- Quy tắc SARGable: Không bao giờ áp dụng hàm toán học/chuỗi lên cột bên trái phép so sánh trong WHERE; hãy viết lại điều kiện theo khoảng giá trị (ví dụ created_at >= '2026-01-01' AND created_at < '2026-01-02').
- Đừng tạo quá nhiều Index trên một bảng ghi nhiều: mỗi Index thêm vào làm chậm tốc độ INSERT/UPDATE.

## 7. Lỗi thường gặp & Checklist nghiệm thu

### Lỗi thực tế cần tránh
- [!] Chạy CREATE INDEX thông thường trên bảng có vài triệu dòng vào giờ cao điểm làm treo toàn bộ ứng dụng do khóa ghi.
- [!] Tạo Index đơn lẻ cho từng cột thay vì một Composite Index phù hợp với truy vấn WHERE a = ? AND b = ? ORDER BY c DESC.
- [!] Chỉ nhìn vào thời gian chạy trung bình mà bỏ qua các truy vấn N+1 từ ORM chạy hàng triệu lần mỗi ngày.

### Checklist đầu ra bắt buộc
- [ ] Danh sách Top truy vấn chậm từ pg_stat_statements trước khi tối ưu.
- [ ] Kết quả EXPLAIN (ANALYZE, BUFFERS) so sánh trước và sau khi tối ưu.
- [ ] Script migration sử dụng CREATE INDEX CONCURRENTLY (tách ngoài transaction).
- [ ] Danh sách Index dư thừa (idx_scan = 0) đề xuất dọn dẹp.

## 8. Hướng dẫn Cài đặt & Cấu trúc Kho

### Cài đặt trực tiếp vào dự án / công cụ AI
```bash
git clone https://github.com/vbc-official/ops-postgres-slow-query-indexing.git
```

- **Antigravity Plugin:** chép thư mục này vào `%USERPROFILE%\.gemini\config\plugins\ops-postgres-slow-query-indexing` (Windows) hoặc `~/.gemini/config/plugins/ops-postgres-slow-query-indexing` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** chép `skills/ops-postgres-slow-query-indexing/` vào `.agents/skills/ops-postgres-slow-query-indexing` hoặc `.claude/skills/ops-postgres-slow-query-indexing`.

### Cấu trúc tệp trong Repository
```text
ops-postgres-slow-query-indexing/
├── SKILL.md                              # Hướng dẫn chuẩn cho AI Agent (YAML + 6 mục)
├── skills/ops-postgres-slow-query-indexing/SKILL.md         # Bản tương thích Plugin/Agents
├── plugin.json                           # Metadata Antigravity Plugin
├── README.md                             # Tài liệu hướng dẫn đầy đủ
└── assets/icon.svg
```

## Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
