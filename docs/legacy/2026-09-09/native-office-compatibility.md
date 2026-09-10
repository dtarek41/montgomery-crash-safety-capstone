# Native PowerPoint compatibility

9 September 2026. The current [18-slide Montgomery presentation](../outputs/montgomery-safety-evidence-2026-09-09-release.pptx) opened in installed Microsoft PowerPoint **16.0**. PowerPoint recognized six native charts and 11 native tables and exported all slides and the corresponding 18-page PDF. No repair or corruption error was returned.

A separate temporary copy underwent value edits and resizing on representative charts on slides 3 and 14, plus a table-cell edit on slide 2. Changes survived save and reopen. Original values and dimensions were then restored, saved and reopened successfully. The delivered PPTX remained byte-for-byte unchanged.

All final native slide renders were reviewed, with exact PNG comparison used to confirm that unchanged pages retained the reviewed appearance. Every latest PDF page was rendered with Poppler and inspected individually. Chart labels, metric units, source notes, page numbers and semantic green/rust cues remain legible. Native PNG and PDF rendering is not pixel-identical because the renderers rasterize text and lines differently.

The six embedded chart workbooks are self-contained data snapshots. Package checks reconcile chart cache values with their worksheet references. These are not live links to the Python analysis or an original spreadsheet. The tested file contains no macros or external data relationships.

This is a bounded PowerPoint check. It does not establish Google Slides behavior or acceptance of the separately authored Power BI maps. See [the exact artifact receipt](presentation_validation.json) and [native test summary](native-office-validation.json).

The earlier [8 September multi-project record](legacy/2026-09-08/native-office-compatibility.md) applies to the old 16-slide Montgomery version and the separately reviewed BA/wind files. It is preserved as historical evidence.
