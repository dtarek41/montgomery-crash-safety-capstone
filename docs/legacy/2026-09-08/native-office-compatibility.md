# Native Office compatibility record

8 September 2026. Temporary copies of the five final editable artifacts passed normal opening, saving and reopening in installed Microsoft Excel and PowerPoint **16.0.20326.20132**. No repair mode was requested and no repair or corruption error was returned.

| Final artifact | Native checks | Result |
| --- | --- | --- |
| Montgomery presentation v4 | 16 slides, 4 charts, 10 tables; text edit/restore; save/reopen; every native slide export reviewed | Pass |
| British Airways presentation v4 | 11 slides, 4 charts, 6 tables; text edit/restore; save/reopen; every native slide export reviewed | Pass |
| Wind presentation v3 | 7 slides, 1 chart, 4 tables; text edit/restore; save/reopen; every native slide export reviewed | Pass |
| British Airways workbook | 7 sheets, 11,301 formulas, zero formula errors; native chart; value-rating change/blank/restore recalculated correctly; save/reopen | Pass, with whitespace caveat below |
| Wind workbook | 5 sheets, 277 formulas, zero formula errors; native chart; TX/CA state change/restore recalculated correctly; save/reopen | Pass |

All presentation text, native table text and embedded chart-workbook values survived the native save. Both Excel files retained sheet order, formula meaning, table ranges/headers/styles, substantive constants and chart sources. All 34 final native slide exports and five native Excel PDF ranges were visually inspected and readable. Minor native chart styling differences did not change values or interpretation.

The native Excel views were British Airways Summary A1:M42, Associations A1:M38 and Stratified A1:I29; and Wind Summary A1:L38 and Plants A1:I9. This is a bounded compatibility check; the earlier artifact review covered all 15 workbook views. The installed Windows Office build is the tested environment.

## Documented native-save normalization

Excel trimmed terminal whitespace in 426 British Airways text cells in the temporary saved copy: 425 Raw cells and one Clean cell. This removed 350 ASCII spaces and 113 line feeds, with no other character changes. There were zero substantive data or formula mismatches. Native save is therefore not byte-exact for these trailing characters. The delivered corrected workbook retains its original bytes; native-saved test copies are not delivered as replacements.

## Correction and superseded files

British Airways slide 3 now says **“40.4% of retained reviews recommend the airline”**, replacing “retained reviewers” so the headline matches the review-level grain. No analytical value changed. The revised v4 PPTX and its corresponding 11-page PDF supersede the earlier v3 presentation and PDF. The rebuilt BA project package contains the correction. All three project packages and the review bundle now include this compatibility record; the review guide and validation manifests are updated.

Montgomery v4, Wind v3 and both corrected XLSX files are unchanged. Presentation versions in the individual project ZIPs use their stable, unversioned deliverables filenames; the recorded hashes identify the tested versions.

## Isolation and evidence

No Excel or PowerPoint session was open before testing. Fresh isolated instances used temporary copies, disabled macros and no external data-link updates. Package inspection found no macros, external relationships or connection parts in the tested files. Workbooks opened with normal load and update-links disabled; PowerPoint presentations opened hidden and read-only. In-memory test edits were restored, and only scratch copies were saved. Application settings were restored and created instances were closed; no Office process remained afterward. No installation, original source-data change, public push or publication was performed.

`native-office-validation.json` records final file hashes and check scope. Earlier statements that native Office testing was not performed are superseded by this record. The previously completed analytical tests remain recorded separately; this follow-up changed a presentation headline and validation documentation only.
