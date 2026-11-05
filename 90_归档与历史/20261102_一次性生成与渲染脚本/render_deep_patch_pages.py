from pathlib import Path
import json
import pypdfium2 as pdf
from PIL import Image,ImageDraw
B=Path(__file__).resolve().parent/'deep_patches_审阅缓存'
for module in ('total','m02','m04'):
    root=B/module;doc=pdf.PdfDocument(root/'review.pdf');records=[]
    for i in range(len(doc)):
        page=doc[i];page.render(scale=1.5).to_pil().save(root/f'page-{i+1}.png')
        text=page.get_textpage().get_text_range()
        records.append(dict(page=i+1,characters=len(text),head=text[:75],tail=text[-100:]))
    (root/'page_inventory.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    for start in range(0,len(doc),6):
        sheet=Image.new('RGB',(1200,2*575),'#c7cbd0');draw=ImageDraw.Draw(sheet)
        for offset,i in enumerate(range(start,min(start+6,len(doc)))):
            im=Image.open(root/f'page-{i+1}.png');im.thumbnail((390,540))
            x=(offset%3)*400;y=(offset//3)*575
            sheet.paste(im,(x,y+25));draw.text((x+8,y+5),module+' page '+str(i+1),fill='black')
        sheet.save(root/f'contact-{start//6+1}.png')
    print(module,len(doc),'pages',[(x['page'],x['characters']) for x in records])
