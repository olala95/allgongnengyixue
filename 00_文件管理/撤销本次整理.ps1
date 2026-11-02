param([switch]$Apply)
$ErrorActionPreference = 'Stop'
$workspaceRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path.TrimEnd('\')
$workspacePrefix = $workspaceRoot + '\'
$plan = Get-Content -LiteralPath (Join-Path $PSScriptRoot '整理前清单与移动计划.json') -Raw | ConvertFrom-Json
$moves = @(Get-Content -LiteralPath (Join-Path $PSScriptRoot '已完成移动记录.json') -Raw | ConvertFrom-Json)
function Assert-InWorkspace([string]$Path) {
    $absolute = [IO.Path]::GetFullPath($Path)
    if (-not $absolute.StartsWith($workspacePrefix, [StringComparison]::OrdinalIgnoreCase)) { throw "目标不在预期工作区内：$absolute" }
    return $absolute
}
# Validate all targets and all original files before any move.
foreach ($move in $moves) {
    $current = Assert-InWorkspace $move.destination
    $original = Assert-InWorkspace $move.source
    if (-not (Test-Path -LiteralPath $current)) { throw "当前位置已变化：$current" }
    if (Test-Path -LiteralPath $original) { throw "原位置已有内容，拒绝覆盖：$original" }
    if ($original.StartsWith($current + '\', [StringComparison]::OrdinalIgnoreCase)) { throw '拒绝将目录移入自身' }
}
foreach ($file in $plan.files) {
    $current = Assert-InWorkspace $file.new_path
    if (-not (Test-Path -LiteralPath $current -PathType Leaf)) { throw "缺少原文件：$current" }
    $item = Get-Item -LiteralPath $current -Force
    $hash = (Get-FileHash -LiteralPath $current -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($item.Length -ne $file.size_bytes -or $hash -ne $file.sha256) { throw "文件内容已变更，请先处理后续编辑：$current" }
}
if (-not $Apply) {
    [pscustomobject]@{ mode = 'CHECK_ONLY'; checked_files = $plan.file_count; moves_to_restore = $moves.Count; conflicts = 0 } | ConvertTo-Json
    exit 0
}
for ($i = $moves.Count - 1; $i -ge 0; $i--) {
    $move = $moves[$i]
    $current = Assert-InWorkspace $move.destination
    $original = Assert-InWorkspace $move.source
    if (Test-Path -LiteralPath $original) { throw "恢复前发现冲突：$original" }
    $parent = Split-Path -Parent $original
    [void](New-Item -ItemType Directory -Path $parent -Force)
    Move-Item -LiteralPath $current -Destination $original -ErrorAction Stop
}
Write-Output '已恢复原文件位置；本次新增的导航、记录及空目录保留。'
