"""Embed all 43 final PDF page renders in the offline presentation preview."""
import argparse, base64, hashlib, json
from pathlib import Path


def build(build_dir, render_dir, output):
    build_dir, render_dir, output = map(Path, (build_dir, render_dir, output))
    if output.exists():
        raise ValueError('Use a fresh preview output path.')
    slides = json.loads((build_dir/'slide-manifest.json').read_text(encoding='utf-8'))['slides']
    if len(slides) != 43:
        raise ValueError('Expected all 43 final PDF page renders.')
    images = []
    for i, slide in enumerate(slides, 1):
        image = (render_dir/f'slide-{i:02}.png').read_bytes()
        images.append({'title':slide['title'].replace('\n',' '),
                       'sha256':hashlib.sha256(image).hexdigest(),
                       'src':'data:image/png;base64,'+base64.b64encode(image).decode()})
    template = (Path(__file__).parent/'templates/presentation-preview.html').read_text(encoding='utf-8')
    if template.count('__PAGES__') != 1:
        raise ValueError('Preview template requires exactly one page-data slot.')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace('__PAGES__', json.dumps(images, ensure_ascii=False).replace('</','<\\/')), encoding='utf-8', newline='\n')
    return {'slides':len(images), 'sha256':hashlib.sha256(output.read_bytes()).hexdigest()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-dir', required=True, type=Path)
    parser.add_argument('--render-dir', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.build_dir, args.render_dir, args.output)))
