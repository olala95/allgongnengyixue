from pathlib import Path
from zipfile import ZipFile
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET
import re,json
ROOT=Path(__file__).resolve().parents[2]
WORK=Path(__file__).resolve().parent
source=ROOT/'05_新资料收件箱/功能医学健康管理Agent_核心自主运行架构_决策与验收追溯矩阵_V1.0.1.xlsx'
out=ROOT/'04_方案编写工作区/20261102_架构整合修订/功能医学健康管理Agent_核心自主运行架构_决策与验收追溯矩阵_V1.0.2.xlsx'
edits={'xl/worksheets/sheet1.xml':{'B2':'V1.0.2整合修订候选版','B8':'M02/M11权属统一关联CR-FACT01-032；建议M11；DATA-003保留来源映射，仍待批准'},'xl/worksheets/sheet20.xml':{'D18':'A02建议动作但M04-GATE-01身份/主体/用途授权检查DENY'},'xl/worksheets/sheet21.xml':{'D2':'CR-FACT01-032；DATA-003为来源问题映射；保持OPEN'}}
log=[]
with ZipFile(source) as src, ZipFile(out,'w') as dest:
    for info in src.infolist():
        data=src.read(info.filename)
        if info.filename in edits:
            text=data.decode('utf-8')
            for ref,new in edits[info.filename].items():
                pattern=rf'<c\b[^>]*\br="{ref}"[^>]*>.*?</c>'
                matches=list(re.finditer(pattern,text))
                assert len(matches)==1,(info.filename,ref)
                match=matches[0]
                old=match.group(0)
                attr=old[:old.index('>')]
                attr=re.sub(r'\s+t="[^"]*"','',attr)
                replacement=attr+' t="inlineStr"><is><t>'+escape(new)+'</t></is></c>'
                text=text[:match.start()]+replacement+text[match.end():]
                log.append({'part':info.filename,'cell':ref,'old_xml':old,'new_text':new})
            data=text.encode('utf-8')
            ET.fromstring(data)
        dest.writestr(info,data)
with ZipFile(source) as src,ZipFile(out) as dest:
    assert src.namelist()==dest.namelist()
    changed=[n for n in src.namelist() if src.read(n)!=dest.read(n)]
    assert set(changed)==set(edits),changed
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    for part in changed:
        def cells(z):
            return {c.attrib['r']:ET.tostring(c) for c in ET.fromstring(z.read(part)).findall('.//s:c',ns)}
        a,b=cells(src),cells(dest)
        assert a.keys()==b.keys()
        assert {key for key in a if a[key]!=b[key]}==set(edits[part])
(WORK/'matrix_changes.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'output':str(out),'changed_cells':len(log),'all_other_zip_members_identical':True},ensure_ascii=False))
