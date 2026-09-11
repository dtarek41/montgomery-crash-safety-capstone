"""Export the executed fieldbook as a portable, script-free HTML report."""
from pathlib import Path
import argparse, hashlib, html, json
import nbformat
import markdown
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
CSS='''
:root{--ink:#142c3c;--paper:#faf7ef;--harm:#a4432d;--road:#805016;--action:#12675d;--muted:#586975}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;color:var(--ink);background:var(--paper);font:18px/1.7 Georgia,'Times New Roman',serif}
a{color:var(--action);text-underline-offset:.2em}a:hover{color:var(--harm)}
.rail{position:fixed;inset:0 auto 0 0;width:240px;background:var(--ink);color:var(--paper);padding:42px 26px;overflow:auto;font:13px/1.6 Arial,sans-serif}
.rail strong{display:block;letter-spacing:.15em;font-size:11px;color:#dd b772}.rail p{font:27px/1.12 Georgia,serif}.rail a{display:block;color:#e9e3d7;text-decoration:none;margin:15px 0}.rail a:hover{color:#ddb772}
main{max-width:1360px;margin-left:240px;padding:54px 80px 110px}
h1,h2,h3,h4{font-family:Arial,sans-serif;line-height:1.13;letter-spacing:-.035em}h1{font-size:68px;margin:.1em 0}h2{font-size:39px;margin:1.8em 0 .55em}h3{font-size:23px;margin:1.6em 0 .45em}p,li{max-width:970px}p{margin:.8em 0 1.05em}li{margin:.4em 0}strong{font-weight:700}
.cover{margin:0 -12px 50px}.cover>div{padding:65px!important}.cover h1{font-size:84px}.cover h2{font-size:36px;color:#ddb772;margin:.7em 0 1.4em}.cover p{font-family:Arial,sans-serif;font-size:16px;line-height:1.6}.cover>p{font:18px/1.6 Georgia,serif;padding:0 12px}
.markdown-cell{margin:0 0 28px}.markdown-cell[data-role=interpretation]{border-left:3px solid var(--action);padding:0 0 0 26px;margin:25px 0 55px}.markdown-cell[data-role=interpretation] h3{font-size:14px;letter-spacing:.1em;text-transform:uppercase;color:var(--action);margin:0 0 15px}
.markdown-cell[data-role=research]{border-top:4px solid var(--road);padding-top:12px;margin-top:65px}.markdown-cell[data-role=research] h2{color:var(--road)}
figure{margin:22px 0 8px}figure img{width:100%;height:auto;display:block}figcaption{font:12px/1.5 Arial,sans-serif;color:var(--muted);padding:8px 0}
table{border-collapse:collapse;width:100%;font:14px/1.55 Arial,sans-serif;margin:20px 0 26px}th{text-align:left;border-bottom:2px solid var(--ink);padding:12px 13px;background:#e9e3d7}td{padding:12px 13px;border-bottom:1px solid #d5dad7;vertical-align:top}tbody tr:nth-child(even){background:#f0ede5}.table-wrap{overflow:auto}
.code-cell{margin:26px 0 8px}details{font:13px/1.5 Arial,sans-serif;margin:20px 0;color:var(--muted)}summary{cursor:pointer;padding:8px 0;border-top:1px solid #d5dad7}pre{overflow:auto;background:#eeeae1;padding:20px;color:var(--ink);font:12px/1.6 Consolas,monospace}code{font-family:Consolas,monospace;font-size:.86em}p code,li code{background:#e9e3d7;padding:.1em .25em;overflow-wrap:anywhere}
.output{overflow:auto}.output pre{white-space:pre-wrap}.receipt{font:13px/1.6 Arial,sans-serif;border-top:2px solid var(--ink);margin-top:70px;padding-top:18px;color:var(--muted);overflow-wrap:anywhere}
@media(max-width:1050px){.rail{position:relative;width:auto;padding:22px 28px}.rail a{display:inline-block;margin:4px 14px 4px 0}.rail p{margin:6px 0}main{margin:0;padding:30px 28px}h1,.cover h1{font-size:55px}h2{font-size:31px}.cover>div{padding:30px!important}}
@media print{.rail,details{display:none}main{margin:0;padding:20px;max-width:none}body{font-size:12px}h2{break-before:page}figure,table{break-inside:avoid}a{color:inherit}h1,.cover h1{font-size:48px}}
'''.replace('#dd b772','#ddb772')

def export(destination):
    source=ROOT/'notebooks_or_analysis/Notebook.ipynb'
    nb=nbformat.read(source,as_version=4)
    assert all(c.execution_count is not None for c in nb.cells if c.cell_type=='code'), 'Execute every code cell first.'
    assert not any(o.output_type=='error' for c in nb.cells if c.cell_type=='code' for o in c.outputs)
    fragments=[]
    figures=0
    for i,cell in enumerate(nb.cells,1):
        role=cell.metadata.get('role','')
        if cell.cell_type=='markdown':
            rendered=markdown.markdown(cell.source,extensions=['tables','fenced_code','toc','sane_lists'])
            fragments.append(f'<section class="markdown-cell {"cover" if role=="cover" else ""}" data-role="{role}" data-cell="{i}">{rendered}</section>')
        elif cell.cell_type=='code':
            outputs=[]
            for output in cell.outputs:
                data=output.get('data',{})
                if 'image/png' in data:
                    figures+=1
                    label=cell.metadata.get('figure','Analytical evidence').replace('-',' ')
                    outputs.append(f'<figure><img alt="{html.escape(label)}" src="data:image/png;base64,{data["image/png"]}"><figcaption>Figure {figures}. {html.escape(label.capitalize())}. Source: accepted 11 September 2026 release.</figcaption></figure>')
                elif 'text/html' in data:
                    outputs.append(data['text/html'])
                elif 'text/markdown' in data:
                    outputs.append(markdown.markdown(data['text/markdown'],extensions=['tables']))
                elif output.output_type=='stream':
                    outputs.append('<pre>'+html.escape(output.text)+'</pre>')
                elif 'text/plain' in data:
                    outputs.append('<pre>'+html.escape(data['text/plain'])+'</pre>')
            fragments.append(f'<section class="code-cell" data-cell="{i}"><details><summary>Inspect reproducible code</summary><pre><code>{html.escape(cell.source)}</code></pre></details><div class="output">'+''.join(outputs)+'</div></section>')
    titles=['Annual harm','Timing','Road users','Circumstances','Vehicles','Lighting','Road screen','Geometry / cases','Documents']
    slugs=['annual-harm-and-coverage','timing-and-provisional-2026','road-users','recorded-circumstances','first-impact-and-damage','lighting-comparisons','road-concentration-and-sensitivity','historical-geometry-and-current-cases','documentary-analysis']
    nav=[('decision-brief','Decision brief'),('source-and-measurement-contract','Source contract')]+[(f'o{i}-{slugs[i-1]}',f'O{i} · '+title) for i,title in enumerate(titles,1)]+[('prioritization-research','Prioritization research'),('recommendations-and-limitations','Actions and limits'),('references-and-reproduction','References')]
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    payload='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Montgomery crash safety · Technical fieldbook</title><style>'+CSS+'</style></head><body><nav class="rail" aria-label="Report contents"><strong>TECHNICAL FIELDBOOK</strong><p>Montgomery<br>crash safety</p>'+''.join(f'<a href="#{anchor}">{label}</a>' for anchor,label in nav)+'</nav><main>'+''.join(fragments)+f'<footer class="receipt">Fixed release: {html.escape(nb.metadata.report.release_id)}<br>Executed notebook SHA256: {digest}<br>Substantial AI assistance supported the original and revised work. Reviewable artifacts do not establish independent mastery of every method.</footer></main></body></html>'
    soup=BeautifulSoup(payload,'html.parser')
    for script in soup.find_all('script'): script.decompose()
    # Generated heading IDs already provide portable anchors without duplicates.
    for anchor in soup.find_all('a',id=True):
        if not anchor.get_text(strip=True) and not anchor.get('href'):
            anchor.decompose()
    seen_ids={}
    for element in soup.find_all(id=True):
        original=element['id'];count=seen_ids.get(original,0)+1;seen_ids[original]=count
        if count>1:element['id']=f'{original}-{count}'
    # Public repository links keep a standalone downloaded report usable.
    repo='https://github.com/dtarek41/montgomery-crash-safety-capstone/blob/main/'
    for a in soup.find_all('a',href=True):
        href=a['href']
        if href.startswith('../'):
            a['href']=(repo.replace('/blob/','/tree/') if href.endswith('/') else repo)+href.removeprefix('../')
        elif href=='Historical_research_2020_2024.ipynb': a['href']=repo+'notebooks_or_analysis/'+href
    for table in soup.find_all('table'):
        wrapper=soup.new_tag('div',attrs={'class':'table-wrap'})
        table.wrap(wrapper)
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(str(soup),encoding='utf-8')
    print(json.dumps({'html':str(destination),'figures':figures,'cells':len(nb.cells),'notebook_sha256':digest,'html_sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),'external_scripts':0}))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'outputs/montgomery-technical-report-2026-09-11.html')
    export(parser.parse_args().output)
