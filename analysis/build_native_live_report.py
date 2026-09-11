"""Native interactive first-impact upgrade; preserves the accepted report generator."""
from __future__ import annotations
import argparse
import json
import copy
import hashlib
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
VEHICLES_PAGE = '2c4c0a8d308ca80847b5'
REGION_PATHS = {
    'front': 'M161 43Q200 33 239 43L243 91Q200 82 157 91Z',
    'front-right': 'M239 43L249 46 270 92 272 144 255 144 249 102 243 91Z',
    'right': 'M255 145H273L274 253H255Z',
    'rear-right': 'M255 254H274L274 278Q271 318 250 325H240L250 294Z',
    'rear': 'M151 294Q200 305 249 294L240 325H160Z',
    'rear-left': 'M145 254H126L126 278Q128 318 150 325H160L150 294Z',
    'left': 'M127 145H145V253H126Z',
    'front-left': 'M161 43L151 46 130 92 128 144 145 144 151 102 157 91Z',
}


def car_uri(region: str) -> str:
    svg = (ROOT/'assets/dashboard/approved-car.svg').read_text(encoding='utf-8').strip()
    svg = svg.replace('viewBox="0 0 400 385"', 'viewBox="100 0 200 385"')
    if region in REGION_PATHS:
        overlay = f'<path d="{REGION_PATHS[region]}" fill="#E5AF3D" fill-opacity="0.85" stroke="#152938" stroke-width="3"/>'
        svg = svg.replace('</svg>', overlay+'</svg>')
    return 'data:image/svg+xml,' + quote(svg, safe='')


def add_car_measure(project: Path) -> None:
    table = project/'Montgomery.SemanticModel/definition/tables/Impact Regions.tmdl'
    content = table.read_text(encoding='utf-8')
    if "measure 'Car image'" in content:
        raise ValueError('Car image already generated; regenerate the base model first.')
    cases = ',\n'.join(f'"{region}", "{car_uri(region)}"' for region in REGION_PATHS)
    dax = f'SWITCH(SELECTEDVALUE(\'Impact Regions\'[Region], "all"),\n{cases},\n"{car_uri("all")}")'
    block = '\n\t/// Selected first-impact region highlighted on the same car drawing.\n\tmeasure \'Car image\' = ```\n'
    block += '\n'.join('\t\t\t'+line for line in dax.splitlines())
    block += '\n\t\t\t```\n\t\tformatString: @\n\t\tdataCategory: ImageUrl\n\t\tdisplayFolder: First impact\n'
    index = content.index('\n\tcolumn ')
    content = content[:index] + block + content[index:]
    table.write_text(content, encoding='utf-8')


def bind_car(project: Path) -> dict:
    visual_dir = project/'Montgomery.Report/definition/pages'/VEHICLES_PAGE/'visuals'
    matches = []
    for file in visual_dir.glob('*/visual.json'):
        visual = json.loads(file.read_text(encoding='utf-8'))
        if visual.get('visual', {}).get('visualType') == 'image' and visual['position']['x'] == 270:
            matches.append((file, visual))
    if len(matches) != 1:
        raise ValueError(f'Expected one car visual, found {len(matches)}')
    file, visual = matches[0]
    visual['position']['height'] = 400
    visual['visual']['objects'] = {'image': [{'properties': {
        'sourceType': {'expr': {'Literal': {'Value': "'imageData'"}}},
        'sourceField': {'expr': {'Measure': {'Expression': {'SourceRef': {'Entity': 'Impact Regions'}}, 'Property': 'Car image'}}},
    }}]}
    file.write_text(json.dumps(visual, indent=2), encoding='utf-8')
    return {'car_visual': visual['name'], 'image_measure': 'Impact Regions[Car image]'}


def add_hotspots(project: Path) -> dict:
    from .build_powerbi_report import literal as lit
    definition = project/'Montgomery.Report/definition'
    directory = definition/'pages'/VEHICLES_PAGE/'visuals'
    template = json.loads((ROOT/'assets/dashboard/native-impact-bookmark.template.json').read_text())
    selector = template['options']['targetVisualNames'][0]
    # Rectangular built-in button hit areas follow the eight body regions.
    # All overlaps are intentional: the image is beneath these transparent controls.
    bounds = {'front': (160,42,80,61), 'front-right': (240,46,35,99),
              'right': (240,145,35,108), 'rear-right': (240,253,35,72),
              'rear': (160,294,80,31), 'rear-left': (125,253,35,72),
              'left': (125,145,35,108), 'front-left': (125,46,35,99)}
    bookmark_dir = definition/'bookmarks'
    bookmark_dir.mkdir(exist_ok=True)
    names = []
    for region, box in bounds.items():
        label = region.replace('-', ' ').title()
        name = hashlib.sha256(('native-impact-'+region).encode()).hexdigest()[:20]
        bookmark = copy.deepcopy(template)
        bookmark.update(name=name, displayName='First impact: '+label)
        filter = bookmark['explorationState']['sections'][VEHICLES_PAGE]['visualContainers'][selector]['singleVisual']['objects']['merge']['general'][0]['properties']['filter']['filter']
        filter['Where'][0]['Condition']['In']['Values'] = [[{'Literal': {'Value': "'"+label+"'"}}]]
        (bookmark_dir/(name+'.bookmark.json')).write_text(json.dumps(bookmark,indent=2),encoding='utf-8')
        names.append({'name':name})
        x,y,w,h=box; scale=400/385; offset=(280-200*scale)/2
        visual_name = hashlib.sha256(('native-hotspot-'+region).encode()).hexdigest()[:20]
        v={'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json',
           'name':visual_name,'position':{'x':270+offset+(x-100)*scale,'y':508+y*scale,'width':w*scale,'height':h*scale,'z':20000+len(names),'tabOrder':200+len(names)},
           'visual':{'visualType':'actionButton','objects':{
               'fill':[{'properties':{'show':lit(True),'fillColor':{'solid':{'color':lit('#C5A36A')}},'transparency':lit(100 if state!='hover' else 65)},'selector':{'id':state}} for state in ['default','hover','selected','disabled']],
               'text':[{'properties':{'show':lit(False)},'selector':{'id':'default'}}],
               'outline':[{'properties':{'show':lit(False)},'selector':{'id':state}} for state in ['default','hover','selected','disabled']]},
               'visualContainerObjects':{'visualLink':[{'properties':{'show':lit(True),'type':lit('Bookmark'),'bookmark':lit(name),'tooltip':lit('Filter first impact: '+label+' (Ctrl+click in Desktop edit mode)')}}],
                   'title':[{'properties':{'show':lit(False)}}], 'background':[{'properties':{'show':lit(False)}}],
                   'general':[{'properties':{'altText':lit('First impact: '+label)}}]}}}
        target=directory/visual_name;target.mkdir(exist_ok=True)
        (target/'visual.json').write_text(json.dumps(v,indent=2),encoding='utf-8')
    (bookmark_dir/'bookmarks.json').write_text(json.dumps({'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/bookmarksMetadata/1.0.0/schema.json','items':names},indent=2),encoding='utf-8')
    return {'hotspots':len(bounds),'bookmark_scope':[selector]}


def refresh_labels(project: Path) -> None:
    """Update dated-snapshot copy and stable filters only in the connected report."""
    from . import build_redesign_report as design
    pages=project/'Montgomery.Report/definition/pages'
    for folder in pages.iterdir():
        if not folder.is_dir():continue
        meta=json.loads((folder/'page.json').read_text())
        page=design.Page(meta['displayName'])
        replacements=[page.text('native_note',('Refresh Status','Freshness summary'),26,852,176,104,14,fill=design.WHITE),
            page.text('footer_source','Official source records • KSI counts reports, unless labelled people • Latest year may be partial',856,1042,1018,25,13,fill=design.WHITE)]
        if meta['name']==VEHICLES_PAGE:
            replacements.append(page.text('car_instruction','Ctrl+click a car region, or choose its label.',254,464,584,30,16,fill=design.MUTED))
        if meta['displayName']=='Methods & freshness':
            replacements.append(page.text('snapshot',('Refresh Status','Refresh audit'),1082,685,774,133,17))
        for visual in replacements:
            file=folder/'visuals'/visual['name']/'visual.json'
            prior=json.loads(file.read_text())
            visual['position']['z']=prior['position']['z'];visual['position']['tabOrder']=prior['position']['tabOrder']
            file.write_text(json.dumps(visual,indent=2),encoding='utf-8')
        for file in folder.rglob('*.json'):
            text=file.read_text(encoding='utf-8')
            # Stable values survive a new calendar year; full date coverage stays visible.
            text=text.replace('Latest source 2020–2026 · 2026 partial','Latest official source')
            text=text.replace('Latest source 2020\\u20132026 \\u00b7 2026 partial','Latest official source')
            file.write_text(text,encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    args = parser.parse_args()
    add_car_measure(args.project)
    print(json.dumps(bind_car(args.project)))
    print(json.dumps(add_hotspots(args.project)))
