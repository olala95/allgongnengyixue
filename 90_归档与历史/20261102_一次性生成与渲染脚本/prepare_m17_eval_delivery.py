from pathlib import Path
import hashlib,json,zipfile
from docx import Document
B=Path(__file__).resolve().parent;ROOT=B.parents[1];A=B/'m17_eval_交付支持';A.mkdir(exist_ok=True)
SRC=B/'m17_eval_审阅缓存/source_read';SRC.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
finger=B/'m17_eval_原件起始指纹.json'
if not finger.exists():
    files={str(p.relative_to(ROOT)):sha(p) for p in ROOT.rglob('*') if p.is_file() and not any(x in p.parts for x in ['.git','node_modules','__pycache__']) and not any('审阅缓存' in x for x in p.parts) and p.name!=Path(__file__).name}
    dump(finger,files)
sources=[*ROOT.glob('01_项目总控/开发交接参考/*'),*ROOT.glob('90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/*')]
sources+=list(ROOT.glob('90_来源资料包/Agent项目_当前工作资料包_20261031/03_F01_用户接入与渐进建档/*.json'))
sources+=list(ROOT.glob('03_模块方案/M00_工程底座/DEV03_验收任务/M00-DEV03-AT/*任务书*.docx'))
sources+=list(ROOT.glob('03_模块方案/M00_工程底座/DEV04_可靠事件/**/10_DELIVERABLES/*规格*.docx'))
sources+=list(ROOT.glob('03_模块方案/M00_工程底座/DEV05_异步任务/*规格*.docx'))
sources+=list(B.glob('0[1-8]_*.md'))+[B.parents[1]/'00_权威合同_SingleSource/core_contracts.sql',B.parents[1]/'00_权威合同_SingleSource/core_schemas.py']
inventory=[]
for p in sources:
    if not p.is_file():continue
    row=dict(path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size)
    if p.suffix=='.docx':
        doc=Document(p);text='\n'.join(x.text for x in doc.paragraphs)+'\n'+'\n'.join(' | '.join(c.text for c in r.cells) for t in doc.tables for r in t.rows)
        (SRC/(p.stem+'.source.txt')).write_text(text,encoding='utf-8');row['extracted_chars']=len(text)
    if p.suffix=='.zip':
        with zipfile.ZipFile(p) as z:
            row['members']=[dict(name=x.filename,bytes=x.file_size) for x in z.infolist()]
            for n in z.namelist():
                if n.endswith(('.json','.csv','.md','.yaml','.yml')):
                    try:(SRC/('archive_'+Path(n).name+'.txt')).write_text(z.read(n).decode('utf-8-sig'),encoding='utf-8')
                    except UnicodeDecodeError:pass
    inventory.append(row)
dump(A/'source_inventory.json',inventory)
print('Protected files',len(json.loads(finger.read_text(encoding='utf-8'))),'sources',len(inventory))
for x in inventory:
    if 'members' in x:print(json.dumps(x['members'],ensure_ascii=True))
