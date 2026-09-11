# Current PowerPoint compatibility

The final 43-slide September 11 presentation was opened read-only in **Microsoft PowerPoint 16.0**. All 43 slides exported successfully as 1920 × 1080 PNGs, and the original PPTX SHA-256 remained unchanged. Representative native renders were reviewed for readable labels and layout.

The final PPTX retains seven native charts with embedded data workbooks, eight native tables and two editable evidence diagrams. Package, import and source checks are documented in [presentation validation](presentation_validation.json).

The downloadable PDF reproduces all 43 reviewed artifact renders exactly and adds page bookmarks and 13 source links. Native PowerPoint and the artifact renderer can differ in font metrics; the PDF preserves the reviewed reading appearance. Use the PPTX for editing and the PDF for consistent viewing.

This release's native check covers opening and rendering. It does not claim a new edit/save roundtrip, Google Slides compatibility, or identical rendering on every device. Earlier native editing checks apply only to their dated artifacts in Git history.
