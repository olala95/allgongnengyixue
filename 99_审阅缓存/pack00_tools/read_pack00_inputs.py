from pathlib import Path
import hashlib,json,re,sys,zipfile
from docx import Document
from docx.oxml.ns import qn
import openpyxl
ROOT=Path('D:/功能医学agent')
B=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐'
OUT=B/'pack00_执行回执_20261102';OUT.mkdir(exist_ok=True)
sys.stdout.reconfigure(encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def doc_lines(p):
    doc=Document(p);lines=[]
    for node in doc.element.body:
        if node.tag==qn('w:p'):
            lines.append(''.join(x.text or '' for x in node.iter(qn('w:t'))))
        elif node.tag==qn('w:tbl'):
            for tr in node.findall(qn('w:tr')):
                lines.append(' | '.join(''.join(x.text or '' for x in tc.iter(qn('w:t'))) for tc in tr.findall(qn('w:tc'))))
    return lines
inputs={}
for prefix,key in [('10_Codex','manual'),('09_M17','eval'),('01_项目总控与唯一','base')]:
    p=next(B.glob(prefix+'*.docx'));lines=doc_lines(p)
    (OUT/(key+'_source.txt')).write_text('\n'.join(lines),encoding='utf-8');inputs[p.name]=dict(path=str(p),sha256=sha(p))
    if key=='manual':
        sections={};active='intro'
        for line in lines:
            match=re.match(r'^(\d{1,2})[ \u3000]+',line)
            if match:active=match[1]
            sections.setdefault(active,[]).append(line)
        for num in ['2','3','4','14','15']:print('\n'.join(sections.get(num,[])))
    if key=='eval':
        for i,line in enumerate(lines):
            if re.match(r'^12\s',line):
                j=next((j for j in range(i+1,len(lines)) if re.match(r'^13\s',lines[j])),len(lines));print('\n'.join(lines[i:j]))
p=next(B.glob('11_Codex*.xlsx'));inputs[p.name]=dict(path=str(p),sha256=sha(p))
wb=openpyxl.load_workbook(p,read_only=True,data_only=False);wb_values=openpyxl.load_workbook(p,read_only=True,data_only=True)
rows=[]
for ws in wb:
    print('SHEET',ws.title,ws.max_row,ws.max_column)
    for row in ws:
        if not row:continue
        vals=[cell.value for cell in row]
        if any(re.search(r'P00-0[123]|EV-00[1-9]',str(v)) for v in vals if v is not None):
            obj=dict(sheet=ws.title,row=row[0].row,values=vals,cached_values=[c.value for c in wb_values[ws.title][row[0].row]])
            rows.append(obj);print(json.dumps(obj,ensure_ascii=False,default=str))
        elif row[0].row<=2:print('HEADER',json.dumps(vals,ensure_ascii=False,default=str))
(OUT/'pack00_ledger_source_rows.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
z=ROOT/'90_来源资料包/Agent项目_当前工作资料包_20261031/06_M00工程底座/个性化精准营养管理Agent平台_M00-DEV-03数据库底座源码与验收交付包_V1.0.zip'
inputs[z.name]=dict(path=str(z),sha256=sha(z))
with zipfile.ZipFile(z) as archive:
    entries=[dict(name=x.filename,bytes=x.file_size) for x in archive.infolist()]
    print('ZIP',len(entries));print(json.dumps(entries,ensure_ascii=False))
    (OUT/'dev03_zip_entries.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'input_sha256.json').write_text(json.dumps(inputs,ensure_ascii=False,indent=2),encoding='utf-8')
