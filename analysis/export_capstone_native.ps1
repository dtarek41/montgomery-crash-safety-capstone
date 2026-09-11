param(
    [Parameter(Mandatory=$true)][string]$DeckPath,
    [Parameter(Mandatory=$true)][string]$QaDirectory,
    [string]$PdfPath
)
$ErrorActionPreference='Stop'
$sourceDeck=(Resolve-Path -LiteralPath $DeckPath).Path
$qaRoot=[System.IO.Path]::GetFullPath($QaDirectory)
if(Test-Path -LiteralPath $qaRoot){throw 'Use a fresh native QA directory.'}
if($PdfPath){
    $pdfTarget=[System.IO.Path]::GetFullPath($PdfPath)
    if(Test-Path -LiteralPath $pdfTarget){throw 'Use a fresh PDF output path.'}
}
New-Item -ItemType Directory -Path $qaRoot -Force | Out-Null
$before=(Get-FileHash -LiteralPath $sourceDeck -Algorithm SHA256).Hash
$app=$null;$deck=$null;$editDeck=$null;$initialCount=0
$receipt=[ordered]@{application='Microsoft PowerPoint';source_sha256=$before.ToLower();readonly_open=$false;all_slide_export=$false;chart_edit_save_reopen=$false;table_edit_save_reopen=$false;pdf_export=$false}
try{
    $app=New-Object -ComObject PowerPoint.Application
    $initialCount=$app.Presentations.Count
    $receipt.version=$app.Version
    $deck=$app.Presentations.Open($sourceDeck,-1,0,0)
    if($deck.Slides.Count -ne 43){throw 'Expected 43 slides in native PowerPoint.'}
    $receipt.slides=$deck.Slides.Count;$receipt.readonly_open=$true
    $deck.Export((Join-Path $qaRoot 'slides'),'PNG',1920,1080)
    $receipt.all_slide_export=$true
    if($PdfPath){$deck.SaveAs($pdfTarget,32);$receipt.pdf_export=$true;$receipt.pdf_sha256=(Get-FileHash -LiteralPath $pdfTarget -Algorithm SHA256).Hash.ToLower()}
    $deck.Close();[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($deck);$deck=$null
    $testPath=Join-Path $qaRoot 'disposable-edit-test.pptx'
    if(Test-Path -LiteralPath $testPath){throw 'Use a fresh native QA directory.'}
    Copy-Item -LiteralPath $sourceDeck -Destination $testPath
    $editDeck=$app.Presentations.Open($testPath,0,0,0)
    $chartShape=$null
    for($i=1;$i -le $editDeck.Slides.Item(7).Shapes.Count;$i++){
        $candidate=$editDeck.Slides.Item(7).Shapes.Item($i)
        if($candidate.HasChart -eq -1){$chartShape=$candidate;break}
    }
    if($null -eq $chartShape){throw 'Native editable chart absent on slide 7.'}
    $originalWidth=$chartShape.Width
    $chartShape.Width=$originalWidth+12
    $chartShape.Chart.SeriesCollection(1).Name='Native QA edit persisted'
    $tableShape=$null
    for($i=1;$i -le $editDeck.Slides.Item(37).Shapes.Count;$i++){
        $candidate=$editDeck.Slides.Item(37).Shapes.Item($i)
        if($candidate.HasTable -eq -1){$tableShape=$candidate;break}
    }
    if($null -eq $tableShape){throw 'Native editable table absent on slide 37.'}
    $tableShape.Table.Cell(2,1).Shape.TextFrame.TextRange.Text='Native QA table edit'
    $editDeck.Save()
    $editDeck.Close();[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($editDeck);$editDeck=$null
    $editDeck=$app.Presentations.Open($testPath,-1,0,0)
    for($i=1;$i -le $editDeck.Slides.Item(7).Shapes.Count;$i++){
        $candidate=$editDeck.Slides.Item(7).Shapes.Item($i)
        if($candidate.HasChart -eq -1){if($candidate.Chart.SeriesCollection(1).Name -ne 'Native QA edit persisted'){throw 'Chart edit did not persist.'};if([Math]::Abs($candidate.Width-($originalWidth+12)) -gt .1){throw 'Chart resize did not persist.'};$receipt.chart_edit_save_reopen=$true;break}
    }
    for($i=1;$i -le $editDeck.Slides.Item(37).Shapes.Count;$i++){
        $candidate=$editDeck.Slides.Item(37).Shapes.Item($i)
        if($candidate.HasTable -eq -1){if($candidate.Table.Cell(2,1).Shape.TextFrame.TextRange.Text -ne 'Native QA table edit'){throw 'Table edit did not persist.'};$receipt.table_edit_save_reopen=$true;break}
    }
    $receipt.edit_tests_use_disposable_copy=$true
    $receipt.status='PASS'
}catch{
    $receipt.status='FAILED';$receipt.error=$_.Exception.Message
    throw
}finally{
    if($null -ne $deck){$deck.Close();[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($deck)}
    if($null -ne $editDeck){$editDeck.Close();[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($editDeck)}
    if($null -ne $app){if($initialCount -eq 0){$app.Quit()};[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($app)}
    $receipt.source_unchanged=((Get-FileHash -LiteralPath $sourceDeck -Algorithm SHA256).Hash -eq $before)
    $receipt | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $qaRoot 'validation.json') -Encoding utf8
    $receipt | ConvertTo-Json -Depth 5
    if(-not $receipt.source_unchanged){throw 'Native QA changed the source deck.'}
}
