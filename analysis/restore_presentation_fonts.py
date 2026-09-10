"""Preserve native embedded-font packaging from the original presentation.

The artifact exporter retains font bytes but renames PowerPoint .fntdata parts
to .dat. Preserve the source package conventions and correct the generic XML
content type. This does not prove font availability or install device fonts.
"""
from __future__ import annotations

import argparse
import copy
import posixpath
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
ET.register_namespace("p", P)
ET.register_namespace("r", R)
ET.register_namespace("", CT)


def restore(source: Path, candidate: Path) -> int:
    if source.resolve() == candidate.resolve():
        raise ValueError("Source and candidate must differ")
    with ZipFile(source) as z:
        original = {n: z.read(n) for n in z.namelist()}
    with ZipFile(candidate) as z:
        result = {n: z.read(n) for n in z.namelist()}
    presentation = "ppt/presentation.xml"
    relations = "ppt/_rels/presentation.xml.rels"
    src, dst = ET.fromstring(original[presentation]), ET.fromstring(result[presentation])
    sr, dr = ET.fromstring(original[relations]), ET.fromstring(result[relations])
    sr_ids = {e.attrib["Id"]: e for e in sr}
    dr_ids = {e.attrib["Id"]: e for e in dr}
    src_fonts = {e.find(f"{{{P}}}font").attrib["typeface"]: e
                 for e in src.find(f"{{{P}}}embeddedFontLst")}
    count = 0
    for font in dst.find(f"{{{P}}}embeddedFontLst"):
        meta = font.find(f"{{{P}}}font")
        source_font = src_fonts[meta.attrib["typeface"]]
        meta.attrib.clear()
        meta.attrib.update(source_font.find(f"{{{P}}}font").attrib)
        for style in font:
            rid = style.get(f"{{{R}}}id")
            if rid is None:
                continue
            source_style = source_font.find(style.tag)
            source_relation = sr_ids[source_style.attrib[f"{{{R}}}id"]]
            target = source_relation.attrib["Target"]
            source_part = posixpath.normpath(posixpath.join("ppt", target))
            current = dr_ids[rid].attrib["Target"]
            current_part = current.lstrip("/") if current.startswith("/") else posixpath.normpath(posixpath.join("ppt", current))
            if result[current_part] != original[source_part]:
                raise ValueError(f"Embedded font bytes changed: {meta.attrib['typeface']}")
            dr_ids[rid].set("Target", target)
            payload = result.pop(current_part)
            result[source_part] = payload
            count += 1
    types = ET.fromstring(result["[Content_Types].xml"])
    original_types = ET.fromstring(original["[Content_Types].xml"])
    existing_extensions = {e.get("Extension") for e in types}
    for item in original_types:
        if item.get("Extension") == "fntdata" and "fntdata" not in existing_extensions:
            types.append(copy.deepcopy(item))
    for item in types:
        if item.get("Extension") == "xml":
            item.set("ContentType", "application/xml")
    if not any(e.get("PartName") == "/docProps/core.xml" for e in types):
        ET.SubElement(types, f"{{{CT}}}Override", {
            "PartName": "/docProps/core.xml",
            "ContentType": "application/vnd.openxmlformats-package.core-properties+xml"})
    for key in ("embedTrueTypeFonts", "saveSubsetFonts"):
        if key in src.attrib:
            dst.set(key, src.attrib[key])
    for name, tree in ((presentation, dst), (relations, dr), ("[Content_Types].xml", types)):
        result[name] = ET.tostring(tree, encoding="utf-8", xml_declaration=True)
    temporary = candidate.with_suffix(".fonts.tmp")
    try:
        with ZipFile(temporary, "w", ZIP_DEFLATED) as z:
            for name, data in result.items():
                z.writestr(name, data)
        temporary.replace(candidate)
    finally:
        temporary.unlink(missing_ok=True)
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(f"Restored {restore(args.source, args.candidate)} original embedded font parts.")
