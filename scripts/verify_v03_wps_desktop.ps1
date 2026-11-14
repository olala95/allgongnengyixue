[CmdletBinding()]
param(
    [string]$WorkbookPath = "",
    [string]$ReportPath = ""
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($WorkbookPath)) {
    $WorkbookPath = Join-Path $repoRoot "04_方案编写工作区\20261104_七大方向国际研究对标\11_Codex开发包路线图与验收台账_V0.3候选版.xlsx"
}
$WorkbookPath = (Resolve-Path -LiteralPath $WorkbookPath).Path
$workbookDirectory = Split-Path -Parent $WorkbookPath
if ([string]::IsNullOrWhiteSpace($ReportPath)) {
    $ReportPath = Join-Path $workbookDirectory "V0.3_wps_desktop_roundtrip.json"
}
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$roundtripCopy = Join-Path (Split-Path -Parent $ReportPath) "V0.3_wps_roundtrip_$timestamp.xlsx"

function Get-FileSha256([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Test-WorkbookContract($Book, [string]$Phase) {
    $expectedSheets = @("阶段路线", "模块开发包", "验收台账", "用例映射", "独立断言", "单任务DoD")
    $actualSheets = @()
    for ($i = 1; $i -le $Book.Worksheets.Count; $i++) {
        $actualSheets += [string]$Book.Worksheets.Item($i).Name
    }
    if (($actualSheets -join "|") -ne ($expectedSheets -join "|")) {
        throw "$Phase sheet names/order mismatch: $($actualSheets -join ', ')"
    }

    $taskSheet = $Book.Worksheets.Item("模块开发包")
    if ([string]$taskSheet.Cells.Item(2,1).Value2 -ne '43个原子任务与文件范围') {
        throw "$Phase task title in A2 must describe the 43 current candidate tasks."
    }
    if (-not [string]::IsNullOrWhiteSpace([string]$taskSheet.Cells.Item(1,1).Value2)) {
        throw "$Phase unexpected duplicate task title/content in A1."
    }
    $tableCount = [int]$taskSheet.ListObjects.Count
    if ($tableCount -lt 1) {
        throw "$Phase WPS cannot see the required T_1 table on 模块开发包; ListObjects.Count=$tableCount, expected T_1 at A5:X48. A diagnostic-copy table creation does not repair the source workbook."
    }
    $table = $taskSheet.ListObjects.Item("T_1")
    $tableRange = $table.Range.Address($false, $false)
    if ($tableRange -ne "A5:X48") {
        throw "$Phase T_1 range mismatch: $tableRange"
    }

    $expectedHeaders = @(
        "AccountableOwnerCandidate",
        "AccountableOwnerConfirmed",
        "ContributingOwners",
        "Reviewers",
        "IndependentEvaluatorCandidate",
        "IndependentEvaluatorConfirmed",
        "OwnerDecisionStatus",
        "OwnerDecisionRef",
        "RequiredCR",
        "CRStatus",
        "ApprovalStatus",
        "ApprovalReceiptRef"
    )
    for ($i = 0; $i -lt $expectedHeaders.Count; $i++) {
        $actual = [string]$taskSheet.Cells.Item(5, 13 + $i).Value2
        if ($actual -ne $expectedHeaders[$i]) {
            throw "$Phase RACI header mismatch at column $($i + 13): $actual"
        }
    }

    $taskIds = @()
    for ($r = 6; $r -le 48; $r++) {
        $id = [string]$taskSheet.Cells.Item($r, 1).Value2
        if ($id -match "^P\d{2}-\d{2}$") { $taskIds += $id }
        foreach ($blankCol in @(14, 18, 20, 24)) {
            $blankValue = [string]$taskSheet.Cells.Item($r, $blankCol).Value2
            if (-not [string]::IsNullOrWhiteSpace($blankValue)) {
                throw "$Phase confirmation/reference field at column $blankCol must remain blank before real signoff (row $r)"
            }
        }
        if ([string]$taskSheet.Cells.Item($r, 19).Value2 -ne "PENDING") {
            throw "$Phase OwnerDecisionStatus must remain PENDING (row $r)"
        }
        if ([string]$taskSheet.Cells.Item($r, 21).Value2 -ne "PENDING_OWNER_DECISION") {
            throw "$Phase RequiredCR must remain PENDING_OWNER_DECISION (row $r)"
        }
        if ([string]$taskSheet.Cells.Item($r, 22).Value2 -ne "NOT_ASSESSED") {
            throw "$Phase CRStatus must remain NOT_ASSESSED (row $r)"
        }
        if ([string]$taskSheet.Cells.Item($r, 23).Value2 -ne "NOT_APPROVED") {
            throw "$Phase ApprovalStatus must remain NOT_APPROVED (row $r)"
        }
    }
    if ($taskIds.Count -ne 43 -or (@($taskIds | Sort-Object -Unique).Count -ne 43)) {
        throw "$Phase task ID count/uniqueness failure: $($taskIds.Count)"
    }

    $stageSheet = $Book.Worksheets.Item("阶段路线")
    $evSheet = $Book.Worksheets.Item("验收台账")
    $stageFormulaCount = 0
    for ($r = 6; $r -le 16; $r++) {
        for ($col = 4; $col -le 6; $col++) {
            if ($stageSheet.Cells.Item($r, $col).HasFormula) { $stageFormulaCount++ }
        }
    }
    $taskFormulaCount = 0
    for ($r = 6; $r -le 48; $r++) {
        foreach ($col in @(9, 12)) {
            if ($taskSheet.Cells.Item($r, $col).HasFormula) { $taskFormulaCount++ }
        }
    }
    $evFormulaCount = 0
    for ($r = 6; $r -le 134; $r++) {
        if ($evSheet.Cells.Item($r, 9).HasFormula) { $evFormulaCount++ }
    }
    if ($stageFormulaCount -ne 33) { throw "$Phase stage formula count mismatch: $stageFormulaCount" }
    if ($taskFormulaCount -ne 86) { throw "$Phase task formula count mismatch: $taskFormulaCount" }
    if ($evFormulaCount -ne 129) { throw "$Phase EV formula count mismatch: $evFormulaCount" }

    $errorCells = @()
    foreach ($sheetName in $expectedSheets) {
        $ws = $Book.Worksheets.Item($sheetName)
        $used = $ws.UsedRange
        for ($r = 1; $r -le $used.Rows.Count; $r++) {
            for ($col = 1; $col -le $used.Columns.Count; $col++) {
                $cell = $used.Cells.Item($r, $col)
                $display = [string]$cell.Text
                if ($display -match "^#(REF!|NAME\?|VALUE!|DIV/0!|N/A|NUM!|NULL!)$") {
                    $errorCells += "$sheetName!$($cell.Address($false,$false))=$display"
                }
            }
        }
    }
    if ($errorCells.Count -gt 0) {
        throw "$Phase formula error values: $($errorCells -join '; ')"
    }

    return [ordered]@{
        phase = $Phase
        sheet_names = $actualSheets
        task_table_range = $tableRange
        task_count = $taskIds.Count
        task_title_cell = 'A2'
        task_title = [string]$taskSheet.Cells.Item(2,1).Value2
        task_ids_unique = $true
        raci_headers = $expectedHeaders
        stage_formula_count = $stageFormulaCount
        task_formula_count = $taskFormulaCount
        ev_formula_count = $evFormulaCount
        formula_error_cells = $errorCells
        calculation_mode = [string]$Book.Application.Calculation
        calculation_state = [string]$Book.Application.CalculationState
    }
}

$wps = $null
$sourceBook = $null
$roundtripBook = $null
$sourceHashBefore = Get-FileSha256 $WorkbookPath
$result = [ordered]@{
    status = "NOT_RUN"
    source_path = $WorkbookPath
    source_sha256_before = $sourceHashBefore
    source_sha256_after = $null
    wps_version = $null
    application_name = $null
    application_caption = $null
    application_path = $null
    application_vendor = $null
    application_processes = @()
    source_worksheet_table_counts = $null
    roundtrip_copy_path = $roundtripCopy
    roundtrip_copy_sha256 = $null
    checks = @()
    error = $null
    original_workbook_modified = $false
    generated_at = (Get-Date).ToString("o")
}

try {
    $wps = New-Object -ComObject Excel.Application
    $wps.Visible = $false
    $wps.DisplayAlerts = $false
    $wps.AskToUpdateLinks = $false
    $wps.AutomationSecurity = 3
    $wps.Calculation = -4105
    $result.application_name = [string]$wps.Name
    $result.application_caption = [string]$wps.Caption
    $result.application_path = [string]$wps.Path
    $result.application_vendor = if (($result.application_path -match "(?i)Kingsoft|WPS") -or ($result.application_caption -match "(?i)WPS")) { "WPS" } else { "OTHER" }
    $result.wps_version = [string]$wps.Version
    $result.application_processes = @(Get-Process -Name et,wps -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProcessName -Unique)
    if ($result.application_vendor -ne "WPS") { throw "Expected WPS Office COM server; detected vendor=$($result.application_vendor), path=$($result.application_path), caption=$($result.application_caption)" }

    $sourceBook = $wps.Workbooks.Open($WorkbookPath, 0, $true)
    $sourceTableCounts = [ordered]@{}
    foreach ($sheetName in @("阶段路线", "模块开发包", "验收台账", "用例映射", "独立断言", "单任务DoD")) {
        $sourceTableCounts[$sheetName] = [int]$sourceBook.Worksheets.Item($sheetName).ListObjects.Count
    }
    $result.source_worksheet_table_counts = $sourceTableCounts
    $wps.CalculateFullRebuild()
    $result.checks += Test-WorkbookContract $sourceBook "SOURCE_OPEN"

    $sourceBook.SaveCopyAs($roundtripCopy)
    $sourceBook.Close($false)
    $sourceBook = $null

    $roundtripBook = $wps.Workbooks.Open($roundtripCopy, 0, $true)
    $wps.CalculateFullRebuild()
    $result.checks += Test-WorkbookContract $roundtripBook "ROUNDTRIP_REOPEN"
    $roundtripBook.Close($false)
    $roundtripBook = $null

    $result.source_sha256_after = Get-FileSha256 $WorkbookPath
    $result.roundtrip_copy_sha256 = Get-FileSha256 $roundtripCopy
    $result.original_workbook_modified = ($result.source_sha256_before -ne $result.source_sha256_after)
    if ($result.original_workbook_modified) {
        throw "Source workbook was modified; expected read-only verification."
    }
    $result.status = "PASS"
}
catch {
    $result.status = "FAIL"
    $result.error = $_.Exception.Message
    try { if ($sourceBook -ne $null) { $sourceBook.Close($false) } } catch {}
    try { if ($roundtripBook -ne $null) { $roundtripBook.Close($false) } } catch {}
}
finally {
    try { if ($wps -ne $null) { $wps.Quit() } } catch {}
    if ($roundtripBook -ne $null) { try { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($roundtripBook) } catch {} }
    if ($sourceBook -ne $null) { try { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($sourceBook) } catch {} }
    if ($wps -ne $null) { try { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($wps) } catch {} }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}

$result.source_sha256_after = Get-FileSha256 $WorkbookPath
$result.original_workbook_modified = ($result.source_sha256_before -ne $result.source_sha256_after)
$result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $ReportPath -Encoding UTF8
$result | ConvertTo-Json -Depth 10
Write-Output "Report: $ReportPath"
if ($result.status -ne "PASS") { exit 1 }
exit 0
