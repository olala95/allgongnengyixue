[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$WorkbookPath,
    [Parameter(Mandatory=$true)][string]$OutputPath,
    [Parameter(Mandatory=$true)][string]$ReportPath
)
$ErrorActionPreference='Stop'
$WorkbookPath=(Resolve-Path -LiteralPath $WorkbookPath).Path
$OutputPath=[IO.Path]::GetFullPath($OutputPath)
if($WorkbookPath -eq $OutputPath){throw 'Repair must first write a separate verification copy.'}
if(Test-Path -LiteralPath $OutputPath){throw 'Repair output already exists.'}
$before=(Get-FileHash -LiteralPath $WorkbookPath -Algorithm SHA256).Hash
$repairApp=$null
$repairBook=$null
try {
    $repairApp=New-Object -ComObject Excel.Application
    $repairApp.Visible=$false
    $repairApp.DisplayAlerts=$false
    $repairApp.AskToUpdateLinks=$false
    $repairApp.AutomationSecurity=3
    if(([string]$repairApp.Path -notmatch '(?i)Kingsoft|WPS') -and ([string]$repairApp.Caption -notmatch '(?i)WPS')){throw 'WPS Office COM server required.'}
    $repairBook=$repairApp.Workbooks.Open($WorkbookPath,0,$true)
    $sheet=$repairBook.Worksheets.Item('模块开发包')
    if([int]$sheet.ListObjects.Count -ne 0){throw 'Expected the specific missing T_1 compatibility defect.'}
    $table=$sheet.ListObjects.Add(1,$sheet.Range('A5:X48'),$null,1)
    $table.Name='T_1'
    $table.TableStyle='TableStyleMedium2'
    $sheet.Cells.Item(2,1).Value2='43个原子任务与文件范围'
    $repairApp.CalculateFullRebuild()
    $repairBook.SaveAs($OutputPath,51)
    $repairBook.Close($false)
    $repairBook=$null
} finally {
    if($repairBook){$repairBook.Close($false)}
    if($repairApp){$repairApp.Quit()}
    if($repairApp){[void][Runtime.InteropServices.Marshal]::ReleaseComObject($repairApp)}
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
if((Get-FileHash -LiteralPath $WorkbookPath -Algorithm SHA256).Hash -ne $before){throw 'Source workbook changed during copy repair.'}
& (Join-Path $PSScriptRoot 'verify_v03_wps_desktop.ps1') -WorkbookPath $OutputPath -ReportPath $ReportPath
$verification=Get-Content -LiteralPath $ReportPath -Raw | ConvertFrom-Json
if($verification.status -ne 'PASS' -or $verification.source_sha256_after -ne (Get-FileHash -LiteralPath $OutputPath -Algorithm SHA256).Hash.ToLowerInvariant()){
    throw 'Repaired workbook failed WPS save/reopen acceptance.'
}
