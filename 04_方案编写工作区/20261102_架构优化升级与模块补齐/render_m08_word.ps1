$ErrorActionPreference = 'Stop'
$taskBase = $PSScriptRoot
$docPath = Join-Path $taskBase '04_M08确定性医疗安全规则与DSSI相互作用引擎工程规格_V1.0候选版.docx'
$cachePath = Join-Path $taskBase 'm08_审阅缓存'
New-Item -ItemType Directory -Path $cachePath -Force | Out-Null
$pdfPath = Join-Path $cachePath 'm08_review.pdf'
$wordApp = $null
$wordDocument = $null
try {
    $wordApp = New-Object -ComObject Word.Application
    $wordApp.Visible = $false
    $wordApp.DisplayAlerts = 0
    $wordDocument = $wordApp.Documents.Open($docPath, $false, $true)
    $wordDocument.ExportAsFixedFormat($pdfPath, 17)
    Write-Output $pdfPath
} finally {
    if ($null -ne $wordDocument) { $wordDocument.Close(0) }
    if ($null -ne $wordApp) { $wordApp.Quit() }
}
