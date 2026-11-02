param([switch]$WorkbookOnly)
$ErrorActionPreference='Stop'
$base=Split-Path $PSScriptRoot -Parent
$cache=Join-Path $base 'm17_eval_审阅缓存'
New-Item -ItemType Directory -Path $cache -Force | Out-Null
$docs=@(
 @('09_M17虚拟用户四角色隔离仿真与独立断言评测系统工程规格_V1.0候选版.docx','eval'),
 @('10_Codex开发总控手册_开发顺序与单任务执行规范_V0.2候选版.docx','manual')
)
if($WorkbookOnly){$docs=@()}
foreach($item in $docs){
 $app=$null;$doc=$null
 try{
  $app=New-Object -ComObject Word.Application;$app.Visible=$false;$app.DisplayAlerts=0
  $dir=Join-Path $cache $item[1];New-Item -ItemType Directory -Path $dir -Force | Out-Null
  $doc=$app.Documents.Open((Join-Path $base $item[0]),$false,$true)
  $doc.ExportAsFixedFormat((Join-Path $dir 'review.pdf'),17)
  Write-Output ($item[1]+' Word exported')
 }finally{
  if($null -ne $doc){try{$doc.Close(0)}catch{Write-Warning $_}}
  if($null -ne $app){try{$app.Quit()}catch{Write-Warning $_}}
 }
}
$excel=$null;$book=$null
try{
 $excel=New-Object -ComObject Excel.Application;$excel.Visible=$false;$excel.DisplayAlerts=$false
 $book=$excel.Workbooks.Open((Join-Path $base '11_Codex开发包路线图与验收台账_V0.2候选版.xlsx'),0,$true)
 $excel.CalculateFullRebuild()
 $nativeChecks=@()
 foreach($sheet in $book.Worksheets){
  $name=$sheet.Name;$dir=Join-Path $cache ('xlsx_'+$name);New-Item -ItemType Directory -Path $dir -Force | Out-Null
  # Read-only print views. No changes saved to the delivered workbook.
  $sheet.PageSetup.Orientation=2;$sheet.PageSetup.PaperSize=8
  $sheet.PageSetup.Zoom=$false;$sheet.PageSetup.FitToPagesWide=1;$sheet.PageSetup.FitToPagesTall=$false
  $sheet.PageSetup.PrintTitleRows='$1:$5';$sheet.PageSetup.PrintArea=$sheet.UsedRange.Address()
  $sheet.ExportAsFixedFormat(0,(Join-Path $dir 'review.pdf'))
  $nativeChecks+=@{sheet=$name;rows=$sheet.UsedRange.Rows.Count;columns=$sheet.UsedRange.Columns.Count}
 }
 $nativeChecks+=@{stage_gate=$book.Worksheets.Item('阶段路线').Range('F6').Text;first_effective=$book.Worksheets.Item('验收台账').Range('I6').Text;task_layers=$book.Worksheets.Item('模块开发包').Range('I6').Value2}
 $nativeChecks | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'native_excel_checks.json') -Encoding utf8
}finally{
 if($null -ne $book){try{$book.Close($false)}catch{Write-Warning $_}}
 if($null -ne $excel){try{$excel.Quit()}catch{Write-Warning $_}}
}
