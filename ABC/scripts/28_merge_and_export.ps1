$ErrorActionPreference = 'Stop'
$cenRoot = Split-Path -Parent $PSScriptRoot
$cenTemp = Join-Path $cenRoot 'validation\reference\合并文档'
$cenOutput = Join-Path $cenRoot 'reports\pku26gXr3_课程报告_含复现附件.docx'
$cenPDF = [System.IO.Path]::ChangeExtension($cenOutput, '.pdf')
$cenWord = New-Object -ComObject Word.Application
$cenWord.Visible = $false
$cenWord.DisplayAlerts = 0
try {
    $cenDoc = $cenWord.Documents.Open((Join-Path $cenTemp '正文及附件A.docx'))
    try {
        $cenRange = $cenDoc.Range($cenDoc.Content.End - 1, $cenDoc.Content.End - 1)
        $cenRange.InsertFile((Join-Path $cenTemp '附件B.docx'))
        # Word retains the reserved final paragraph after InsertFile. Its page
        # break belongs to the appendix start, not to an empty trailing page.
        $cenTail = $cenDoc.Paragraphs.Last
        if ($cenTail.Range.Text.Trim() -eq '') {
            $cenTail.Format.PageBreakBefore = 0
            $cenTail.Format.SpaceBefore = 0
            $cenTail.Format.SpaceAfter = 0
        }
        $cenDoc.Fields.Update() | Out-Null
        $cenDoc.Repaginate()
        $cenDoc.SaveAs2($cenOutput, 16)
        $cenDoc.ExportAsFixedFormat($cenPDF, 17)
        Write-Output ($cenOutput + ': ' + $cenDoc.ComputeStatistics(2) + ' pages')
    } finally { $cenDoc.Close(0) }
} finally { if ($cenWord.Documents.Count -eq 0) { $cenWord.Quit() } }
