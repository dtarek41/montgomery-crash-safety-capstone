"""Apply the declared borderless table style to a separate PPTX candidate.

The installed Artifact Tool accepts table border settings but omits them from
DrawingML. PowerPoint then supplies black default edges. This narrow export
repair writes explicit no-fill edges before the normal presentation finalizer.
It preserves all chart/workbook parts, cell text, geometry, and source bytes.

Schema reference: https://learn.microsoft.com/en-us/dotnet/api/
documentformat.openxml.drawing.tablecellproperties?view=openxml-3.0.1
"""

from pathlib import Path
import argparse
import json
import re
from zipfile import ZipFile

from lxml import etree

DRAWING = "http://schemas.openxmlformats.org/drawingml/2006/main"


def style_tables(source: Path, destination: Path, quiet_rules: bool = False) -> dict:
    if source.resolve() == destination.resolve() or destination.exists():
        raise ValueError("Use a new output path and preserve the source candidate.")
    counts = {}
    with ZipFile(source) as src, ZipFile(destination, "w") as dst:
        for info in src.infolist():
            payload = src.read(info.filename)
            if info.filename == "docProps/core.xml":
                root = etree.fromstring(payload)
                values = {
                    "{http://purl.org/dc/elements/1.1/}title": "Montgomery crash safety: Evidence for the next site review",
                    "{http://purl.org/dc/elements/1.1/}creator": "Abdulla Tarek",
                    "{http://purl.org/dc/elements/1.1/}description": "Independent portfolio analysis, revised September 2026 with substantial AI assistance. Analytical and predictive limits are stated in the slides and source documentation.",
                    "{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}lastModifiedBy": "Abdulla Tarek with AI assistance",
                }
                for tag, value in values.items():
                    node = root.find(tag)
                    if node is None:
                        node = etree.SubElement(root, tag)
                    node.text = value
                payload = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
            if re.fullmatch(r"ppt/slides/slide\d+\.xml", info.filename):
                root = etree.fromstring(payload)
                cells = root.findall(f".//{{{DRAWING}}}tcPr")
                if cells:
                    for cell in cells:
                        for index, name in enumerate(("lnL", "lnR", "lnT", "lnB")):
                            for old in cell.findall(f"{{{DRAWING}}}{name}"):
                                cell.remove(old)
                            edge = etree.Element(f"{{{DRAWING}}}{name}")
                            if quiet_rules:
                                edge.set('w', '6350')
                                fill = etree.SubElement(edge, f"{{{DRAWING}}}solidFill")
                                etree.SubElement(fill, f"{{{DRAWING}}}srgbClr", val='D5DAD7' if name in ('lnT','lnB') else 'FAF7EF')
                            else:
                                etree.SubElement(edge, f"{{{DRAWING}}}noFill")
                            cell.insert(index, edge)
                    payload = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
                    counts[info.filename] = len(cells)
            dst.writestr(info, payload)
    return {"operation": "quiet_horizontal_table_rules" if quiet_rules else "explicit_no_fill_table_edges_and_document_attribution", "cells_by_slide": counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--quiet-rules", action="store_true")
    args = parser.parse_args()
    print(json.dumps(style_tables(args.source, args.destination, args.quiet_rules)))
