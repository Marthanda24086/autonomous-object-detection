$ErrorActionPreference = "Stop"

$docxRoot = "D:\ML_CBP\Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.docx"
$docxOut  = "D:\ML_CBP\output\Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.docx"
$pdfRoot  = "D:\ML_CBP\Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.pdf"
$pdfOut   = "D:\ML_CBP\output\Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.pdf"

Write-Host "Launching Microsoft Word COM Object..."
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0

try {
    Write-Host "Opening document: $docxRoot"
    $doc = $word.Documents.Open($docxRoot)

    Write-Host "Updating all fields in Word..."
    $doc.Fields.Update()
    
    # Update all story ranges (including headers and footers)
    foreach ($story in $doc.StoryRanges) {
        $story.Fields.Update()
    }

    $pageCount = $doc.ComputeStatistics(2) # 2 = wdStatisticPages
    $wordCount = $doc.ComputeStatistics(0) # 0 = wdStatisticWords
    Write-Host "Word Layout Analysis:"
    Write-Host "  Total Pages: $pageCount"
    Write-Host "  Total Words: $wordCount"

    Write-Host "Saving updated document to: $docxRoot"
    $doc.Save()

    Write-Host "Exporting native PDF to: $pdfRoot"
    $doc.SaveAs([ref]$pdfRoot, [ref]17) # 17 = wdFormatPDF

    $doc.Close([ref]0)

    # Copy files to output/ directory
    Write-Host "Copying DOCX and PDF to output/ folder..."
    Copy-Item -Path $docxRoot -Destination $docxOut -Force
    Copy-Item -Path $pdfRoot -Destination $pdfOut -Force

    Write-Host "Successfully generated DOCX and PDF deliverables!"
}
catch {
    Write-Error "Failed during Word COM automation: $_"
}
finally {
    $word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
    [System.GC]::Collect()
    [System.GC]::WaitForPendingFinalizers()
}
