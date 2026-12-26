param([string]$In, [string]$Out)
# pdf.ps1 <docx> <pdf>: xuất PDF bằng một phiên Word ẩn riêng, chỉ đóng phiên do chính nó mở.
$w = New-Object -ComObject Word.Application
try {
  $w.Visible = $false; $w.DisplayAlerts = 0
  $doc = $w.Documents.Open($In, $false, $true)
  $doc.ExportAsFixedFormat($Out, 17)
  "trang: " + $doc.ComputeStatistics(2)
  $doc.Close([ref]0)
} finally { $w.Quit([ref]0); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($w) }

