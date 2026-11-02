from pathlib import Path
import json
import runpy
ROOT = Path(__file__).resolve().parents[1]
extract = runpy.run_path(str(ROOT / '99_审阅缓存/提取文档.py'))['extract']
OUT = ROOT / '99_审阅缓存/收件箱审阅_20261102'
OUT.mkdir(exist_ok=True)
manifest = []
for source in sorted((ROOT / '05_新资料收件箱').iterdir()):
    if source.suffix.lower() not in ('.docx', '.xlsx'):
        continue
    content = extract(source)
    destination = OUT / (source.name + '.txt')
    destination.write_text(content, encoding='utf-8')
    manifest.append({'source': str(source), 'text': str(destination), 'lines': len(content.splitlines()), 'chars': len(content)})
(OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
for row in manifest:
    print(row['lines'], row['chars'], Path(row['source']).name)
