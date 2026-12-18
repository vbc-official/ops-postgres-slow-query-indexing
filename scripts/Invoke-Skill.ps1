<#
.SYNOPSIS
PowerShell runner for standalone skill repository ops-postgres-slow-query-indexing.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/ops-postgres-slow-query-indexing'
)

$ErrorActionPreference = 'Stop'
$SkillId = '438'
$SkillSlug = 'ops-postgres-slow-query-indexing'
$RepoUrl = 'https://github.com/vbc-official/ops-postgres-slow-query-indexing.git'

$RequiredInputs = @(
    @{ Field = 'Truy vấn nghi vấn hoặc pg_stat_statements'; Detail = 'Câu lệnh SQL chậm cụ thể hoặc top 10 truy vấn tốn tổng thời gian (total_exec_time) nhất.' },
    @{ Field = 'Cấu trúc bảng & Index hiện tại'; Detail = 'Kết quả \d+ table_name gồm kiểu dữ liệu các cột, khóa ngoại và các index đang có.' },
    @{ Field = 'Quy mô dữ liệu & Tần suất ghi'; Detail = 'Số lượng dòng hiện tại của bảng và tỷ lệ Đọc/Ghi (Read/Write ratio).' },
    @{ Field = 'Bản sao Staging/Replica (nếu có)'; Detail = 'Môi trường an toàn để chạy thử nghiệm EXPLAIN ANALYZE với các câu lệnh ghi/sửa.' }
)
$Checklist = @(
    'Danh sách Top truy vấn chậm từ pg_stat_statements trước khi tối ưu.',
    'Kết quả EXPLAIN (ANALYZE, BUFFERS) so sánh trước và sau khi tối ưu.',
    'Script migration sử dụng CREATE INDEX CONCURRENTLY (tách ngoài transaction).',
    'Danh sách Index dư thừa (idx_scan = 0) đề xuất dọn dẹp.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Phân tích truy vấn chậm PostgreSQL (EXPLAIN ANALYZE) và tối ưu Index'
            Category = 'Hạ tầng Cloud, VPS, DevOps & SecOps'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
