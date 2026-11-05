$ErrorActionPreference='Stop'
$reviewRoot=Join-Path $PSScriptRoot 'deep_patches_审阅缓存'
$documents=@(
 @('01_项目总控与唯一架构基线裁决清单_V1.4候选版.docx','total'),
 @('02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版.docx','m02'),
 @('03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.2候选版.docx','m04')
)
foreach ($item in $documents) {
 $taskWord=$null; $taskDocument=$null
 try {
  $taskWord=New-Object -ComObject Word.Application
  $taskWord.Visible=$false; $taskWord.DisplayAlerts=0
  $directory=Join-Path $reviewRoot $item[1]
  New-Item -ItemType Directory -Force -Path $directory | Out-Null
  $taskDocument=$taskWord.Documents.Open((Join-Path $PSScriptRoot $item[0]),$false,$true)
  $taskDocument.ExportAsFixedFormat((Join-Path $directory 'review.pdf'),17)
  Write-Output ($item[1]+' PDF exported')
 } finally {
  if ($null -ne $taskDocument) {try {$taskDocument.Close(0)} catch {Write-Warning 'Word document already closed'}}
  if ($null -ne $taskWord) {try {$taskWord.Quit()} catch {Write-Warning 'Word instance already stopped'}}
 }
}
