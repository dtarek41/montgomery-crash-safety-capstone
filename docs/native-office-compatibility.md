# Current PowerPoint compatibility

The approved 43-slide September 11 presentation was opened read-only in **Microsoft PowerPoint 16.0**. All slides exported as 1920 × 1080 PNGs; every final slide was visually reviewed, and the original PPTX bytes remained unchanged.

The PPTX retains eight native charts with eight embedded data workbooks, ten native tables and two editable evidence diagrams. On a disposable copy, a chart series-name change and resize on slide 7 and a table-cell edit on slide 37 persisted after save/reopen. This is a bounded editing check, not an exhaustive test of every object or application. Package, geometry, font, import and source checks are recorded in [presentation validation](presentation_validation.json).

The published PDF retains PowerPoint-native text/vector content. Thirteen source links and 43 title bookmarks were added alongside 43 generic native bookmarks (86 bookmarks total) without changing any page content stream or extracted text. Every PDF page was visually reviewed; the link restoration left all 43 page renders unchanged. Use the PPTX for editing and the PDF for consistent viewing.

Before publication, the portable repository builder was run in a fresh private directory. All 43 artifact-tool renders and all 43 native PowerPoint renders matched the approved deck exactly. The rebuilt native editing checks also passed. The published binaries remain the exact approved files, independently hash-verified after copying.

This evidence covers PowerPoint 16.0 on the tested Windows system with Segoe UI installed. It does not establish Google Slides compatibility or identical rendering on every device.
