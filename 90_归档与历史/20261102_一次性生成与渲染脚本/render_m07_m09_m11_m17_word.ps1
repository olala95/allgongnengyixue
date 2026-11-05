$ErrorActionPreference = 'Stop'
$cacheRoot = Join-Path $PSScriptRoot 'm07_m09_m11_m17_审阅缓存'
$taskDocuments = @(
 @('07_M07确定性营养计算与M09多目标配餐运筹求解器工程规格_V1.0候选版.docx','m07_m09'),
 @('08_M11正式健康计划版本与M17专业审核双侧闭环工程规格_V1.0候选版.docx','m11_m17')
)
foreach ($item in $taskDocuments) {
 $wordApp=$null; $wordDocument=$null
 try {
  $wordApp=New-Object -ComObject Word.Application
  $wordApp.Visible=$false
  $wordApp.DisplayAlerts=0
  $outputDirectory=Join-Path $cacheRoot $item[1]
  New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
  $wordDocument=$wordApp.Documents.Open((Join-Path $PSScriptRoot $item[0]),$false,$true)
  $outputPath=Join-Path $outputDirectory 'review.pdf'
  $wordDocument.ExportAsFixedFormat($outputPath,17)
  Write-Output $outputPath
 } finally {
  if ($null -ne $wordDocument) { try {$wordDocument.Close(0)} catch {Write-Warning $_} }
  if ($null -ne $wordApp) { try {$wordApp.Quit()} catch {Write-Warning $_} }
 }
}
