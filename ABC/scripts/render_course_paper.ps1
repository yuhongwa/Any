param([string]$InputDocx)
$ErrorActionPreference = 'Stop'
$abcRoot = Split-Path -Parent $PSScriptRoot
if (-not $InputDocx) { $InputDocx = Join-Path $abcRoot 'work\course_paper_final.docx' }
$abcDocPath = [IO.Path]::GetFullPath($InputDocx)
$abcWord = New-Object -ComObject Word.Application
$abcWord.Visible = $false
$abcWord.DisplayAlerts = 0
try {
    $abcDoc = $abcWord.Documents.Open($abcDocPath)
    try {
        $abcDoc.Fields.Update() | Out-Null
        foreach ($abcField in $abcDoc.Fields) {
            if ($abcField.Code.Text -match 'REF paper_ref_') {
                $abcField.Result.Font.Name = 'Times New Roman'
                $abcField.Result.Font.NameFarEast = '宋体'
                $abcField.Result.Font.Size = 9
                $abcField.Result.Font.Color = 0
                $abcField.Result.Font.Underline = 0
                $abcField.Result.Font.Superscript = 1
            }
        }
        $abcDoc.Repaginate()
        $abcDoc.Save()
        $abcDoc.ExportAsFixedFormat([IO.Path]::ChangeExtension($abcDocPath, '.pdf'), 17)
        Write-Output ('Pages: ' + $abcDoc.ComputeStatistics(2))
    } finally { $abcDoc.Close(0) }
} finally { if ($abcWord.Documents.Count -eq 0) { $abcWord.Quit() } }
