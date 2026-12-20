"""Static PBIR checks for the dated Montgomery report. Run with Python 3.10+.

Run python analysis/verify_powerbi_report.py from the repository root.
These checks inspect definitions. They do not render maps or exercise Desktop.
"""

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "powerbi-redesign"
DEFAULTS = {
    "Release": "Latest source 2020–2026 · 2026 partial",
    "Period": "All release years",
    "Road User": "All groups",
}
MAP_FIELDS = {"Y": "Latitude", "X": "Longitude", "PathID": "Path Key", "PointOrder": "Vertex Order"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def columns_and_measures(root):
    # The project's generated TMDL quotes all three types of name.
    fields = set()
    for path in (root / "Montgomery.SemanticModel/definition/tables").glob("*.tmdl"):
        text = path.read_text(encoding="utf-8-sig")
        table = re.search(r"^table '([^']+)'$", text, re.M).group(1)
        for kind, name in re.findall(r"^\t(column|measure) '([^']+)'", text, re.M):
            fields.add((kind.title(), table, name))
    return fields


def bindings(obj, aliases=None):
    """Include nested measures, filters using local From aliases and bookmark state."""
    if isinstance(obj, list):
        for item in obj:
            yield from bindings(item, aliases)
    elif isinstance(obj, dict):
        if "From" in obj:
            aliases = {x["Name"]: x["Entity"] for x in obj["From"]}
        for key, value in obj.items():
            if key in ("Column", "Measure"):
                source = value["Expression"]["SourceRef"]
                table = source["Entity"] if "Entity" in source else aliases[source["Source"]]
                yield key, table, value["Property"]
            yield from bindings(value, aliases)


def selection(objects):
    query = objects["general"][0]["properties"]["filter"]["filter"]
    condition = query["Where"][0]["Condition"]["In"]
    values = condition["Values"]
    check(len(values) == 1 and len(values[0]) == 1, "Expected one selected value")
    return values[0][0]["Literal"]["Value"].strip("'")


def verify_site_rows(root, visuals):
    # Compare literal text in the three rows with the current complete-year export.
    rows = defaultdict(list)
    for obj in visuals.values():
        if obj["visual"]["visualType"] == "textbox":
            general = obj["visual"]["objects"]["general"][0]["properties"]
            text = "".join(run["value"] for p in general["paragraphs"] for run in p["textRuns"])
            rows[obj["position"]["y"]].append((obj["position"]["x"], text))
    labels = [[text for _, text in sorted(row)] for row in rows.values()]
    with (root.parent / "data/capstone-2026-09-11/review_cases.csv").open(encoding="utf-8-sig", newline="") as f:
        cases = [row for row in csv.DictReader(f) if row["population"] == "Complete 2020-2025"]
    check(len(cases) == 3, "Expected three complete-year case records")
    for case in cases:
        expected = [case["road_name"], case["reports"], case["recorded_ksi"]]
        check(sum(row[:3] == expected for row in labels) == 1, f"Site row for {case['road_name']}")


def verify(root=ROOT):
    definition = root / "Montgomery.Report/definition"
    pages = definition / "pages"
    order = read(pages / "pages.json")["pageOrder"]
    audit = {row["id"]: row for row in read(root / "layout-audit.json")}
    check(len(order) == 8 and order == list(audit), "Page list or order changed")
    fields = columns_and_measures(root)
    references = Counter()
    kinds = Counter()
    actions = {}
    interactions = 0
    maps = set()
    for page_id in order:
        folder = pages / page_id
        page = read(folder / "page.json")
        name = page["displayName"]
        check(page["name"] == page_id and audit[page_id]["page"] == name, name)
        visuals = {p.parent.name: read(p) for p in (folder / "visuals").glob("*/visual.json")}
        check(len(visuals) == audit[page_id]["visuals"], f"{name} visual count")
        for link in page["visualInteractions"]:
            check({link["source"], link["target"]} <= visuals.keys(), f"{name} interaction")
            interactions += 1
        synced = {}
        for key, obj in visuals.items():
            location = f"{name} / {key}"
            check(obj["name"] == key, location)
            box = obj["position"]
            for axis, length in (("x", "width"), ("y", "height")):
                check(0 <= box[axis] < box[axis] + box[length] <= page[length], f"{location} bounds")
            references.update(bindings(obj))
            visual = obj["visual"]
            kind = visual["visualType"]
            kinds[kind] += 1
            state = visual.get("query", {}).get("queryState", {})
            if "syncGroup" in visual:
                group = visual["syncGroup"]
                field = state["Values"]["projections"][0]["queryRef"]
                check(group["fieldChanges"] and group["filterChanges"], location)
                check(field == "Selections." + group["groupName"].removeprefix("Approved "), location)
                synced[field.removeprefix("Selections.")] = selection(visual["objects"])
            if kind == "azureMap":
                maps.add(name)
                for role, field in MAP_FIELDS.items():
                    refs = [x["queryRef"] for x in state[role]["projections"]]
                    check(refs == ["Network Vertices." + field], f"{location} map {role}")
            if kind == "actionButton":
                link = visual["visualContainerObjects"]["visualLink"][0]["properties"]
                target = link["bookmark"]["expr"]["Literal"]["Value"].strip("'")
                check(target not in actions, f"{location} duplicate hotspot")
                actions[target] = page_id
        check(synced == DEFAULTS, f"{name} synchronization or defaults")
        if name == "Network & site review":
            verify_site_rows(root, visuals)
    check(maps == {"Overview", "Network & site review"} and kinds["azureMap"] == 2, "Map pages")
    bookmarks = definition / "bookmarks"
    ids = [item["name"] for item in read(bookmarks / "bookmarks.json")["items"]]
    check(len(ids) == len(actions) == 8 and set(ids) == set(actions), "Impact bookmarks")
    regions = set()
    for key, page_id in actions.items():
        item = read(bookmarks / f"{key}.bookmark.json")
        references.update(bindings(item))
        check(item["name"] == key and item["options"]["applyOnlyToTargetVisuals"], key)
        target, = item["options"]["targetVisualNames"]
        slicer = read(pages / page_id / "visuals" / target / "visual.json")["visual"]
        check(("Column", "Impact Regions", "Region Label") in bindings(slicer), key)
        saved = item["explorationState"]["sections"][page_id]["visualContainers"][target]
        region = selection(saved["singleVisual"]["objects"]["merge"])
        check(item["displayName"] == f"First impact: {region}", key)
        regions.add(region)
    with (root / "data/Impact_Regions.csv").open(encoding="utf-8-sig", newline="") as f:
        expected = {r["Region Label"] for r in csv.DictReader(f) if r["Region"] not in ("all", "unknown")}
    check(len(regions) == 8 and regions == expected, "Region selection")
    check(not references.keys() - fields, f"Unresolved fields: {references.keys() - fields}")
    check(not any(t == "Review Cases" for _, t, _ in references), "Historical audit table in report")
    return {"pages": len(order), "visuals": sum(kinds.values()), "interactions": interactions,
            "references": sum(references.values()), "distinct_fields": len(references),
            "maps": len(maps), "bookmarks": len(actions), "site_rows": 3}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
