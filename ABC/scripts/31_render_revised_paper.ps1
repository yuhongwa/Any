$ErrorActionPreference = 'Stop'
$cenRoot = Split-Path -Parent $PSScriptRoot
$cenOutput = Join-Path $cenRoot 'reports\pku26gXr3_课程论文_修订版_含附录.docx'
$cenWord = New-Object -ComObject Word.Application
$cenWord.Visible = $false
$cenWord.DisplayAlerts = 0
try {
    $cenDoc = $cenWord.Documents.Open($cenOutput)
    try {
        $cenDoc.Fields.Update() | Out-Null
        $cenDoc.Repaginate()
        $cenDoc.Save()
        $cenDoc.ExportAsFixedFormat([IO.Path]::ChangeExtension($cenOutput, '.pdf'), 17)
        Write-Output ('Pages: ' + $cenDoc.ComputeStatistics(2))
    } finally { $cenDoc.Close(0) }
} finally { if ($cenWord.Documents.Count -eq 0) { $cenWord.Quit() } }
