param([string]$InputDocx)
$ErrorActionPreference='Stop'
$abcRoot=Split-Path -Parent $PSScriptRoot
if (-not $InputDocx) { $InputDocx=Join-Path $abcRoot 'work\course_paper_final.docx' }
$abcApp=New-Object -ComObject Word.Application
$abcApp.Visible=$false
$abcApp.DisplayAlerts=0
$abcChecked=0
try {
    $abcDoc=$abcApp.Documents.Open([IO.Path]::GetFullPath($InputDocx),$false,$true)
    try {
        foreach ($abcField in $abcDoc.Fields) {
            if ($abcField.Code.Text -match 'REF (paper_ref_\d+)') {
                $abcName=$Matches[1]
                if (-not $abcDoc.Bookmarks.Exists($abcName)) { throw "Missing bookmark: $abcName" }
                if ($abcField.Result.Text -ne $abcDoc.Bookmarks.Item($abcName).Range.Text) { throw "Stale reference: $abcName" }
                if ($abcField.Result.Font.Superscript -eq 0 -or $abcField.Result.Font.Color -ne 0) { throw "Incorrect citation format: $abcName" }
                $abcChecked++
            }
        }
        if ($abcChecked -ne 30) { throw "Expected 30 citations, got $abcChecked" }
        Write-Output ("Verified {0} live Word reference fields; black superscripts and bookmark targets agree." -f $abcChecked)
    } finally { $abcDoc.Close(0) }
} finally { if ($abcApp.Documents.Count -eq 0) { $abcApp.Quit() } }
