$ErrorActionPreference = 'Stop'
$cacheRoot = Join-Path $PSScriptRoot 'm16_m03_审阅缓存'
New-Item -ItemType Directory -Path $cacheRoot -Force | Out-Null
$taskDocuments = @(
    @('05_M16受控循证知识库与六大功能医学通路图谱工程规格_V1.0候选版.docx','m16'),
    @('06_M03纵向患者状态模型与个人档案读投影工程规格_V1.0候选版.docx','m03')
)
foreach ($item in $taskDocuments) {
    $wordApp = $null
    $wordDocument = $null
    try {
        $wordApp = New-Object -ComObject Word.Application
        $wordApp.Visible = $false
        $wordApp.DisplayAlerts = 0
        $docPath = Join-Path $PSScriptRoot $item[0]
        $outputDirectory = Join-Path $cacheRoot $item[1]
        New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
        $outputPath = Join-Path $outputDirectory 'review.pdf'
        $wordDocument = $wordApp.Documents.Open($docPath,$false,$true)
        $wordDocument.ExportAsFixedFormat($outputPath,17)
        Write-Output $outputPath
    } finally {
        if ($null -ne $wordDocument) { try { $wordDocument.Close(0) } catch { Write-Warning $_ } }
        if ($null -ne $wordApp) { try { $wordApp.Quit() } catch { Write-Warning $_ } }
    }
}
