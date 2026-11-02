$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$paths=@((Join-Path $root '05_新资料收件箱\功能医学健康管理Agent_核心自主运行架构_决策与验收追溯矩阵_V1.0.1.xlsx'),(Join-Path $root '04_方案编写工作区\20261102_架构整合修订\功能医学健康管理Agent_核心自主运行架构_决策与验收追溯矩阵_V1.0.2.xlsx'))
for($i=0;$i -lt $paths.Count;$i++) {
  $excel=New-Object -ComObject Excel.Application
  $excel.Visible=$false
  $excel.DisplayAlerts=$false
  try {
    $book=$excel.Workbooks.Open($paths[$i],0,$true)
    foreach($name in @('01_总览','20_CORE补充测试68项','21_权属裁决台账')) {
      $pdfPath=Join-Path $PSScriptRoot ('matrix_'+$i+'_'+$name.Substring(0,2)+'.pdf')
      if(Test-Path -LiteralPath $pdfPath) {continue}
      $sheet=$book.Worksheets.Item($name)
      $sheet.PageSetup.PrintArea= $(if($name.StartsWith('20_')){'A16:G20'}elseif($name.StartsWith('01_')){'A1:C11'}else{'A1:D4'})
      $sheet.PageSetup.Orientation=2
      $sheet.PageSetup.Zoom=$false
      $sheet.PageSetup.FitToPagesWide=1
      $sheet.PageSetup.FitToPagesTall=1
      $sheet.ExportAsFixedFormat(0,$pdfPath)
    }
    $book.Close($false)
  } finally {try{$excel.Quit()}catch{}}
}
