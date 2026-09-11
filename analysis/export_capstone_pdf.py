"""Restore authored links in a PowerPoint-native PDF without rasterizing pages."""
from pathlib import Path
import argparse, hashlib, json
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.generic import NameObject, TextStringObject


def build(build_dir, native_pdf, output):
    build_dir, native_pdf, output = map(Path, (build_dir, native_pdf, output))
    if output.exists() or native_pdf.resolve() == output.resolve():
        raise ValueError('Use a fresh final PDF path.')
    if not (build_dir/'final/montgomery-crash-safety-2026-09-11.pptx').is_file():
        raise ValueError('Validate the final PPTX before exporting its PDF.')
    reader = PdfReader(native_pdf)
    links = json.loads((build_dir/'source-links.json').read_text(encoding='utf-8'))
    manifest = json.loads((build_dir/'slide-manifest.json').read_text(encoding='utf-8'))['slides']
    if len(reader.pages) != 43 or len(manifest) != 43 or len(links) != 13:
        raise ValueError('Expected the current 43-slide contract and 13 source links.')
    if any(page.get('/Annots') for page in reader.pages):
        raise ValueError('Use a fresh native PDF without existing annotations.')
    writer = PdfWriter(clone_from=str(native_pdf))
    # Native PowerPoint can supply generic bookmarks, depending on its settings.
    # Rebuild exactly one outline from the authored slide titles.
    writer.root_object.pop(NameObject('/Outlines'), None)
    for item in links:
        page = writer.pages[item['slide']-1]
        w, h = float(page.mediabox.width), float(page.mediabox.height)
        x, y, ww, hh = [item[k] for k in ['x','y','width','height']]
        rect = (x/1920*w, (1080-y-hh)/1080*h, (x+ww)/1920*w, (1080-y)/1080*h)
        annotation = Link(rect=rect, url=item['url'], border=[0,0,0])
        annotation[NameObject('/Contents')] = TextStringObject(item['label'])
        writer.add_annotation(page_number=item['slide']-1, annotation=annotation)
    for i, row in enumerate(manifest):
        writer.add_outline_item(row['title'].replace('\n',' '), i)
    writer.add_metadata({'/Title':'Montgomery County crash safety', '/Author':'Abdulla Tarek',
                         '/Subject':'43-slide presentation of the accepted September 2026 analysis'})
    output.parent.mkdir(parents=True, exist_ok=True)
    writer.write(output)
    final, actual = PdfReader(output), []
    for i, (before, after) in enumerate(zip(reader.pages, final.pages), 1):
        if before.get_contents().get_data() != after.get_contents().get_data():
            raise ValueError(f'Changed page content {i}')
        if before.extract_text() != after.extract_text():
            raise ValueError(f'Changed text {i}')
        for ref in after.get('/Annots', []):
            annotation = ref.get_object()
            if annotation.get('/A', {}).get('/URI'):
                actual.append((i, str(annotation['/A']['/URI'])))
    if actual != [(x['slide'], x['url']) for x in links] or len(final.outline) != 43:
        raise ValueError('Links or bookmarks differ from the authored contract.')
    receipt = {'status':'PASS', 'source_native_pdf_sha256':hashlib.sha256(native_pdf.read_bytes()).hexdigest(),
               'final_pdf_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
               'preserved_content_streams_and_text_pages':list(range(1,44)),
               'uri_annotations':len(actual), 'outline_items':len(final.outline), 'rasterized':False}
    (build_dir/'pdf-validation.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-dir', required=True, type=Path)
    parser.add_argument('--native-pdf', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.build_dir, args.native_pdf, args.output), indent=2))
