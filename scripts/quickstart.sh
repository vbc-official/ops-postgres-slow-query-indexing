#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="438"
SKILL_SLUG="ops-postgres-slow-query-indexing"
REPO_URL="https://github.com/vbc-official/ops-postgres-slow-query-indexing.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Truy vấn nghi vấn hoặc pg_stat_statements" "Câu lệnh SQL chậm cụ thể hoặc top 10 truy vấn tốn tổng thời gian (total_exec_time) nhất."
  printf '  - %s: %s\n' "Cấu trúc bảng & Index hiện tại" "Kết quả \d+ table_name gồm kiểu dữ liệu các cột, khóa ngoại và các index đang có."
  printf '  - %s: %s\n' "Quy mô dữ liệu & Tần suất ghi" "Số lượng dòng hiện tại của bảng và tỷ lệ Đọc/Ghi (Read/Write ratio)."
  printf '  - %s: %s\n' "Bản sao Staging/Replica (nếu có)" "Môi trường an toàn để chạy thử nghiệm EXPLAIN ANALYZE với các câu lệnh ghi/sửa."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Danh sách Top truy vấn chậm từ pg_stat_statements trước khi tối ưu."
  printf '%s\n' "2. [ ] Kết quả EXPLAIN (ANALYZE, BUFFERS) so sánh trước và sau khi tối ưu."
  printf '%s\n' "3. [ ] Script migration sử dụng CREATE INDEX CONCURRENTLY (tách ngoài transaction)."
  printf '%s\n' "4. [ ] Danh sách Index dư thừa (idx_scan = 0) đề xuất dọn dẹp."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
