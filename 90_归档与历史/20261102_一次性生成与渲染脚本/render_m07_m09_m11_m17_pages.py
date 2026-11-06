from pathlib import Path
import json,sys,hashlib
sys.stdout.reconfigure(encoding='utf-8')
import pypdfium2 as pdf
B=Path(__file__).resolve().parent/'m07_m09_m11_m17_审阅缓存'
for module in ['m07_m09','m11_m17']:
    root=B/module;doc=pdf.PdfDocument(root/'review.pdf');pages=[];changes=[]
    for i in range(len(doc)):
        path=root/f'page-{i+1}.png';old=hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        page=doc[i];page.render(scale=1.6).to_pil().save(path)
        if old!=hashlib.sha256(path.read_bytes()).hexdigest():changes.append(i+1)
        text=page.get_textpage().get_text_range();pages.append(dict(page=i+1,chars=len(text),head=text[:100],tail=text[-130:]))
    (root/'page_text_inventory.json').write_text(json.dumps(pages,ensure_ascii=False,indent=2),encoding='utf-8')
    (root/'last_render_changed_pages.json').write_text(json.dumps(changes),encoding='utf-8')
    print(module,len(doc),'changed_pages',changes)
