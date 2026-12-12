# Native Microsoft Word export; only the requested document is opened/closed.
$ErrorActionPreference = 'Stop'
$abcRoot = Split-Path -Parent $PSScriptRoot
$abcPath = Join-Path $abcRoot 'reports\ABC_课程论文_扩展版.docx'
$abcWord = New-Object -ComObject Word.Application
$abcWord.Visible = $false
$abcWord.DisplayAlerts = 0
try {
    $abcDoc = $abcWord.Documents.Open($abcPath)
    try {
        $abcDoc.Fields.Update() | Out-Null
        $abcDoc.Repaginate()
        $abcDoc.Save()
        $abcDoc.ExportAsFixedFormat([IO.Path]::ChangeExtension($abcPath, '.pdf'), 17)
        Write-Output ('Pages: ' + $abcDoc.ComputeStatistics(2))
    } finally { $abcDoc.Close(0) }
} finally { if ($abcWord.Documents.Count -eq 0) { $abcWord.Quit() } }
