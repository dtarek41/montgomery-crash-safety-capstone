"""Offline checks for the generated Montgomery PBIP snapshot, using Python's stdlib.

Run python analysis/verify_powerbi_snapshot.py from the repository root.
These checks do not run Power Query, evaluate DAX or render visuals in Desktop.
"""

import base64
import csv
import gzip
import hashlib
import io
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "powerbi-redesign"
PAGES = [
    "Overview", "Trends & seasonality", "People & road users", "Circumstances",
    "Vehicles & first impact", "Road & environment", "Network & site review",
    "Methods & freshness",
]
MEASURES = {
    "Reports": "Report Count",
    "Recorded KSI": "KSI Count",
    "Driver records": "Driver Count",
    "Unknown driver injuries": "Unknown Count",
    "Assigned KSI": "Assigned KSI Count",
    "Screen pieces": "Screen Piece Count",
    "Screen captured KSI": "Screen KSI Count",
    "Screen mileage": "Screen Miles",
    "Shortest tied mileage": "Tie Minimum Miles",
    "Longest tied mileage": "Tie Maximum Miles",
}
COUNTS = ("Report Count", "KSI Count")
M_TYPES = {"String": "type text", "Int64": "Int64.Type", "Double": "type number"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def project_model(root):
    artifacts = read_json(root / "Montgomery.pbip")["artifacts"]
    check([a["report"]["path"] for a in artifacts] == ["Montgomery.Report"], "Report path")
    report = root / "Montgomery.Report"
    link = read_json(report / "definition.pbir")["datasetReference"]
    check(link == {"byPath": {"path": "../Montgomery.SemanticModel"}}, "Model path")
    model = root / "Montgomery.SemanticModel"
    read_json(model / "definition.pbism")
    read_json(report / "definition/report.json")
    pages = report / "definition/pages"
    meta = read_json(pages / "pages.json")
    order = meta["pageOrder"]
    check(len(order) == len(PAGES) and meta["activePageName"] == order[0], "Page metadata")
    check(set(order) == {p.parent.name for p in pages.glob("*/page.json")}, "Page folders")
    for key, title in zip(order, PAGES):
        page = read_json(pages / key / "page.json")
        check((page["name"], page["displayName"]) == (key, title), f"Page {title}")
    return model / "definition"


def check_import(model, name, spec, payload, measures):
    """Match this project's generated TMDL format without requiring a Tabular server."""
    text = (model / "tables" / f"{name}.tmdl").read_text(encoding="utf-8-sig")
    check(f"table '{name}'\n" in text and f"partition '{name}' = m\n\t\tmode: import" in text,
          f"{name} import partition")
    digest = hashlib.sha256(payload).hexdigest()
    check(spec["sha256"] == digest and f"annotation SourceAggregateSHA256 = {digest}" in text,
          f"{name} SHA-256 differs from contract or annotation")
    encoded = re.findall(
        r'Csv\.Document\(Binary\.Decompress\(Binary\.FromText\("([A-Za-z0-9+/=]+)", '
        r'BinaryEncoding\.Base64\), Compression\.GZip\), '
        r'\[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle\.Csv\]\)', text)
    check(len(encoded) == 1, f"{name} embedded source")
    check(gzip.decompress(base64.b64decode(encoded[0], validate=True)) == payload,
          f"{name} embedded bytes differ from CSV")
    columns = [(c["name"], c["kind"]) for c in spec["columns"]]
    declared = re.findall(r"^\tcolumn '([^']+)'\n\t\tdataType: (\w+)", text, re.M)
    check(declared == [(col, kind.lower()) for col, kind in columns], f"{name} TMDL schema")
    sources = re.findall(r"^\t\tsourceColumn: (.+)$", text, re.M)
    check(sources == [col for col, _ in columns], f"{name} source columns")
    typed = re.findall(r'\{"([^"]+)", (Int64.Type|type text|type number)\}', text)
    check(typed == [(col, M_TYPES[kind]) for col, kind in columns], f"{name} M schema")
    for label, dax in re.findall(r"^\tmeasure '([^']+)' = ```\n(.*?)\n\s*```", text, re.M | re.S):
        check(label not in measures and dax.strip(), f"{name} duplicate or empty measure {label}")
        measures[label] = dax.strip()


def relationship_keys(model, contract):
    text = (model / "relationships.tmdl").read_text(encoding="utf-8-sig")
    found = re.findall(
        r"^relationship '[^']+'\n\tcrossFilteringBehavior: oneDirection\n"
        r"\tfromColumn: '([^']+)'\.'([^']+)'\n\ttoColumn: '([^']+)'\.'([^']+)'"
        r"(?=\n\n|\s*\Z)", text, re.M)
    expected = [(r["fromTable"], r["fromColumn"], r["toTable"], r["toColumn"])
                for r in contract["relationships"]]
    check(len(set(found)) == len(found) == text.count("relationship '") == 22
          and sorted(found) == sorted(expected), "One-way relationships differ from contract")
    return found


def add_totals(totals, name, r):
    # Never add overlapping impact regions or mix counts across context dimensions.
    if r.get("Region", "all") != "all":
        return
    key = r["Scope Key"]
    counts = totals[r.get("Dimension", name)][key]
    if name == "Screen Pieces":
        counts["Screen Piece Count"] += 1
        counts["Screen KSI Count"] += int(r["KSI Count"])
        counts["Screen Miles"] += float(r["Length Miles"])
    else:
        for col in (*COUNTS, "Driver Count", "Unknown Count", "Vehicle Count"):
            if col in r:
                counts["Driver Count" if col == "Vehicle Count" else col] += int(r[col])


def check_scopes(scopes, totals, dimensions):
    labels = {(r["Release ID"], r["Period"], r["Road User"]) for r in scopes.values()}
    detail = {key for key, row in scopes.items() if row["Has Detail"] == "1"}
    check(len(labels) == len(scopes) == 225 and len(detail) == 145, "Scope coverage")
    comparisons = {
        "Time Patterns": COUNTS,
        "Year Groups": COUNTS,
        "Year Coverage": ("Driver Count", "Unknown Count"),
        "Screen Pieces": ("Screen Piece Count", "Screen KSI Count", "Screen Miles"),
        "Vehicle Impact": (*COUNTS, "Driver Count"),
        "Vehicle Damage": ("Driver Count",),
        **{dimension: COUNTS for dimension in dimensions},
    }
    for table, fields in comparisons.items():
        keys = detail if table in dimensions or table.startswith("Vehicle ") else scopes.keys()
        check(totals[table].keys() == keys, f"{table} scope coverage")
        for key in keys:
            for field in fields:
                actual, expected = totals[table][key][field], float(scopes[key][field])
                check(math.isclose(actual, expected, rel_tol=0, abs_tol=1e-8),
                      f"{table} scope {key} {field} expected {expected}, got {actual}")
    for key, row in scopes.items():
        check(0 <= int(row["Screen KSI Count"]) <= int(row["Assigned KSI Count"])
              <= int(row["KSI Count"]) <= int(row["Report Count"]), f"Scope {key} KSI bounds")
        check(float(row["Tie Minimum Miles"]) - 1e-8 <= float(row["Screen Miles"])
              <= float(row["Tie Maximum Miles"]) + 1e-8, f"Scope {key} mileage bounds")
    # Freeze headline counts to the reviewed September release, independent of the CSV hashes.
    for period, expected in [("2020–2025", (59195, 1351, 103093)),
                             ("All release years", (65961, 1518, 114752))]:
        matches = [tuple(int(row[k]) for k in (*COUNTS, "Driver Count"))
                   for row in scopes.values() if row["Release ID"] == "official-2020-2026-20260911T080834"
                   and row["Period"] == period and row["Road User"] == "All groups"]
        check(matches == [expected], f"September release totals for {period}: {matches}")
        print(f"{period}: {expected[0]:,} reports, {expected[1]:,} KSI, {expected[2]:,} driver records")


def verify(root=ROOT):
    model = project_model(root)
    contract = read_json(root / "data/model_contract.json")
    tables = contract["tables"]
    refs = re.findall(r"^ref table '([^']+)'", (model / "model.tmdl").read_text(encoding="utf-8-sig"), re.M)
    check(len(tables) == 25 and sorted(refs) == sorted(tables)
          and {p.stem for p in (model / "tables").glob("*.tmdl")} == set(tables), "Model tables")
    relations = relationship_keys(model, contract)
    columns = defaultdict(set)
    for source, fk, target, pk in relations:
        columns[source].add(fk)
        columns[target].add(pk)
    keys = defaultdict(set)
    measures, scopes = {}, {}
    totals = defaultdict(lambda: defaultdict(Counter))
    nrows = 0
    for name, spec in tables.items():
        payload = (root / "data" / spec["file"]).read_bytes()
        check_import(model, name, spec, payload, measures)
        reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
        check(reader.fieldnames == [c["name"] for c in spec["columns"]], f"{name} header")
        rows = 0
        for rows, row in enumerate(reader, 1):
            check(None not in row and None not in row.values(), f"{name} malformed row {rows}")
            for col in columns[name]:
                keys[name, col].add(row[col])
            if name == "Selections":
                scopes[row["Scope Key"]] = row
            elif "Scope Key" in row:
                add_totals(totals, name, row)
        check(rows == spec["rows"], f"{name} row count {rows}")
        nrows += rows
    for source, fk, target, pk in relations:
        parent = keys[target, pk]
        check("" not in parent and len(parent) == tables[target]["rows"], f"{target}.{pk} key")
        check(keys[source, fk] <= parent, f"{source}.{fk} references missing {target}.{pk}")
    check(len(measures) == 65, f"Found {len(measures)} measures")
    for label, col in MEASURES.items():
        expected = f"IF(HASONEVALUE('Selections'[Scope Key]),SELECTEDVALUE('Selections'[{col}]))"
        check(measures[label] == expected, f"{label} scope expression")
    check_scopes(scopes, totals, keys["Context Dimensions", "Dimension"])
    print(f"PASS: {len(PAGES)} pages, {len(tables)} imports, {nrows:,} rows, "
          f"{len(relations)} relationships, {len(measures)} measures, {len(scopes)} scopes.")
    print("Static checks only. Open and refresh the project in Power BI Desktop for runtime checks.")


if __name__ == "__main__":
    try:
        verify()
    except (OSError, ValueError, KeyError, csv.Error, EOFError) as error:
        sys.exit(f"FAIL: {error}")
