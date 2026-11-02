from pathlib import Path
from pypdf import PdfReader
from pdf2image import convert_from_path
from PIL import Image, ImageDraw
import json,hashlib,runpy
ROOT=Path(__file__).resolve().parents[2]
W=Path(__file__).resolve().parent
poppler=r'C:\Users\61489\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\poppler\Library\bin'
renders=[]
for pdf in sorted(W.glob('*.pdf')):
    dest=W/pdf.stem
    dest.mkdir(exist_ok=True)
    cached=sorted(dest.glob('page-*.png'))
    images=[Image.open(dest/f'page-{i}.png') for i in range(1,len(cached)+1)] if len(cached)==len(PdfReader(pdf).pages) and all(x.stat().st_mtime>=pdf.stat().st_mtime for x in cached) else convert_from_path(str(pdf),dpi=96,poppler_path=poppler,thread_count=2)
    for i,image in enumerate(images,1):image.save(dest/f'page-{i}.png')
    for start in range(0,len(images),4):
        group=images[start:start+4]
        width=max(x.width for x in group);height=max(x.height for x in group)+26
        contact=Image.new('RGB',(width*2,height*2),'#bbbbbb')
        draw=ImageDraw.Draw(contact)
        for j,img in enumerate(group):
            x=(j%2)*width;y=(j//2)*height
            contact.paste(img,(x,y+26));draw.text((x+8,y+6),f'{pdf.stem} / Page {start+j+1}',fill='black')
        contact.save(W/f'{pdf.stem}_review_{start//4+1}.png')
    renders.append({'pdf':str(pdf),'pages':len(images)})
sources=json.loads((W/'source_hashes.json').read_text(encoding='utf-8'))
for name,expected in sources.items():
    path=ROOT/name if '/' in name or '\\' in name else ROOT/'05_新资料收件箱'/name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,path
extract=runpy.run_path(str(ROOT/'99_审阅缓存/提取文档.py'))['extract']
texts={p.name:extract(p) for p in (ROOT/'04_方案编写工作区/20261102_架构整合修订').glob('*.docx')}
core=next(t for name,t in texts.items() if '核心自主' in name)
assert 'GATE-02授权DENY' not in core
assert '需要专业审核时，M17已匹配' not in core
assert '所有正式个性化T1计划均须专业审核' in core
assert 'CR-FACT01-032' in core and 'CR-M01-033' in core
(W/'qa_result.json').write_text(json.dumps({'source_hashes_unchanged':len(sources),'semantic_checks':'PASS','renders':renders,'visual_review':'PENDING'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'renders':renders,'source_hashes_unchanged':len(sources)},ensure_ascii=False))
