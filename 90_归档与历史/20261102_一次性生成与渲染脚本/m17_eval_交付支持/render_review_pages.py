from pathlib import Path
import json,hashlib,sys
import pypdfium2 as pdf
sys.stdout.reconfigure(encoding='utf-8')
B=Path(__file__).resolve().parents[1];cache=B/'m17_eval_审阅缓存'
out={}
for path in cache.glob('*/review.pdf'):
 root=path.parent;doc=pdf.PdfDocument(path);pages=[];changed=[]
 for i in range(len(doc)):
  p=doc[i];dest=root/f'page-{i+1}.png';old=hashlib.sha256(dest.read_bytes()).hexdigest() if dest.exists() else None
  p.render(scale=1.5).to_pil().save(dest)
  if old!=hashlib.sha256(dest.read_bytes()).hexdigest():changed.append(i+1)
  text=p.get_textpage().get_text_range();pages.append(dict(page=i+1,chars=len(text),head=text[:90],tail=text[-110:]))
 (root/'page_text_inventory.json').write_text(json.dumps(pages,ensure_ascii=False,indent=2),encoding='utf-8')
 out[root.name]=dict(pages=len(doc),changed=changed,sparse=[x for x in pages if x['chars']<260])
(cache/'render_summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False,indent=2))
