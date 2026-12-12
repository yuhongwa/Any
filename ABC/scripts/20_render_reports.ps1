$ErrorActionPreference = 'Stop'
$cenReportRoot = Join-Path (Split-Path -Parent $PSScriptRoot) 'reports'
$cenWord = New-Object -ComObject Word.Application
$cenWord.Visible = $false
$cenWord.DisplayAlerts = 0
try {
    foreach ($cenFile in Get-ChildItem -LiteralPath $cenReportRoot -Filter '*.docx' -File) {
        $cenDoc = $cenWord.Documents.Open($cenFile.FullName)
        try {
            $cenDoc.Repaginate()
            $cenPDF = [System.IO.Path]::ChangeExtension($cenFile.FullName,'.pdf')
            $cenDoc.ExportAsFixedFormat($cenPDF,17)
            Write-Output ($cenFile.Name + ': ' + $cenDoc.ComputeStatistics(2) + ' pages')
        } finally { $cenDoc.Close(0) }
    }
} finally { if ($cenWord.Documents.Count -eq 0) { $cenWord.Quit() } }
