$ErrorActionPreference='Stop'
$workRoot=$PSScriptRoot
$files=Get-Content -LiteralPath (Join-Path $workRoot 'deliverables.json') -Raw | ConvertFrom-Json
$results=@()
  for($i=0;$i -lt $files.Count;$i++) {
    $pdf=Join-Path $workRoot ('document_'+$i+'.pdf')
    if((Test-Path -LiteralPath $pdf) -and (Get-Item -LiteralPath $pdf).LastWriteTime -ge (Get-Item -LiteralPath $files[$i]).LastWriteTime) { $results += [pscustomobject]@{source=$files[$i];pdf=$pdf}; continue }
    $word=New-Object -ComObject Word.Application
    $word.Visible=$false
    $word.DisplayAlerts=0
    try {
    $document=$word.Documents.Open([string]$files[$i],$false,$true)
    try {
      $document.ExportAsFixedFormat($pdf,17)
      $results += [pscustomobject]@{source=$files[$i];pdf=$pdf}
    } finally { try {$document.Close(0)} catch {} }
    } finally { try {$word.Quit()} catch {} }
  }
$results | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $workRoot 'render_results.json') -Encoding utf8
$results | ConvertTo-Json -Depth 4
