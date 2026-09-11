"""Create a linked PDF from the verified final PPTX's exact page renders."""
from pathlib import Path
import argparse, json, hashlib
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader
from PIL import Image

def build(build_dir,output):
    build_dir,output=Path(build_dir),Path(output)
    if output.exists():raise FileExistsError('Use a new candidate output path.')
    manifest=json.loads((build_dir/'slide-manifest.json').read_text(encoding='utf-8'))
    links=json.loads((build_dir/'source-links.json').read_text(encoding='utf-8'))
    final_pptx=build_dir/'final/montgomery-crash-safety-2026-09-11.pptx'
    assert final_pptx.is_file()
    output.parent.mkdir(parents=True,exist_ok=True)
    pdf=Canvas(str(output),pagesize=(1440,810),pageCompression=1)
    pdf.setTitle('Montgomery crash safety: Evidence for the next review')
    pdf.setAuthor('Abdulla Tarek')
    pdf.setSubject('11 September 2026 technical fieldbook; complete 2020–2025 and separate provisional 2026')
    pages=[]
    for row in manifest['slides']:
        n=row['slide'];png=build_dir/f'slide-{n:02}.png'
        with Image.open(png) as im:assert im.size==(1920,1080)
        pdf.drawImage(ImageReader(str(png)),0,0,width=1440,height=810)
        key=f'slide-{n}';pdf.bookmarkPage(key);pdf.addOutlineEntry(f'{n}. '+row['title'],key,level=0)
        for link in links:
            if link['slide']==n:
                x,y,w,h=[link[k]*.75 for k in ['x','y','width','height']]
                pdf.linkURL(link['url'],(x,810-y-h,x+w,810-y),relative=0,thickness=0)
        pdf.showPage();pages.append({'page':n,'render_sha256':hashlib.sha256(png.read_bytes()).hexdigest()})
    pdf.save()
    reader=PdfReader(output)
    assert len(reader.pages)==len(manifest['slides'])
    actual=[a.get_object()['/A']['/URI'] for page in reader.pages for a in page.get('/Annots',[]) if a.get_object().get('/A',{}).get('/S')=='/URI']
    assert actual==[a['url'] for a in links]
    for n,page in enumerate(reader.pages,1):
        assert len(page.images)==1
        with Image.open(build_dir/f'slide-{n:02}.png') as source:
            assert source.convert('RGB').tobytes()==page.images[0].image.convert('RGB').tobytes(),n
    proof={'method':'PDF pages reproduce exact final PPTX raster renders, with bookmarks and source links. Editable text/charts/tables/diagrams remain in PPTX. Native application verification, when performed, is recorded separately.','page_count':len(reader.pages),'source_link_count':len(actual),'all_embedded_images_match_final_pptx_renders':True,'pdf_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'pptx_sha256':hashlib.sha256(final_pptx.read_bytes()).hexdigest(),'pages':pages}
    (build_dir/'pdf-validation.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in proof.items() if k!='pages'}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--build-dir',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();build(args.build_dir,args.output)
