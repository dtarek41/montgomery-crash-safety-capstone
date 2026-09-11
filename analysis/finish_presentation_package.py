"""Repair documented native image crop metadata dropped by this exporter.

The original map bytes remain unchanged. Cropping removes blank gutters only;
both map panels use equal crop width, display width and height.
"""
import argparse
import json
import zipfile
from pathlib import Path
from lxml import etree

parser = argparse.ArgumentParser()
parser.add_argument('source', type=Path)
parser.add_argument('destination', type=Path)
parser.add_argument('--map-slide', type=int, required=True)
args = parser.parse_args()
if args.destination.exists() or args.source.resolve() == args.destination.resolve():
    raise ValueError('Use a fresh candidate path.')
ns = {'a':'http://schemas.openxmlformats.org/drawingml/2006/main', 'p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
target = f'ppt/slides/slide{args.map_slide}.xml'
with zipfile.ZipFile(args.source) as src, zipfile.ZipFile(args.destination,'w',zipfile.ZIP_DEFLATED) as dst:
    for item in src.infolist():
        content = src.read(item.filename)
        if item.filename == target:
            root = etree.fromstring(content)
            pictures = root.findall('.//p:pic',ns)
            if len(pictures) != 2:
                raise ValueError('Expected exactly the two retained map panels.')
            for pic,x,left,right in zip(pictures,[84,1040],[4000,55000],[55000,4000]):
                fill = pic.find('p:blipFill',ns)
                crop = fill.find('a:srcRect',ns)
                if crop is None:
                    crop=etree.Element('{'+ns['a']+'}srcRect')
                    fill.insert(1,crop)
                crop.attrib.update({'l':str(left),'r':str(right),'t':'0','b':'0'})
                xf=pic.find('p:spPr/a:xfrm',ns)
                xf.find('a:off',ns).attrib.update({'x':str(x*9525),'y':str(440*9525)})
                # Source crop is 0.41 * 3012 by 756 pixels; retain its aspect.
                xf.find('a:ext',ns).attrib.update({'cx':str(810*9525),'cy':str(round(810/(.41*3012/756)*9525))})
            content=etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
        dst.writestr(item,content)
print(json.dumps({'map_slide':args.map_slide,'native_crop_insets':[[.04,0,.55,0],[.55,0,.04,0]],'map_bytes_changed':False}))
