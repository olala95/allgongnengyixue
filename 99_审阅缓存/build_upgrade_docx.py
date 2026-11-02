from pathlib import Path
import json,re,sys
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐'
CACHE=ROOT/'99_审阅缓存/架构优化升级_20261102'

def font(run,size=None,bold=None):
    run.font.name='Microsoft YaHei'
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'Microsoft YaHei')
    run.font.color.rgb=RGBColor(0,0,0)
    if size:run.font.size=Pt(size)
    if bold is not None:run.bold=bold

def inline(p,text,size=None):
    for bit in re.split(r'(\[[^\]]+\]\(https?://[^)]+\)|\*\*[^*]+\*\*)',text):
        m=re.match(r'\[([^\]]+)\]\((https?://[^)]+)\)',bit)
        if m:
            # Keep reference titles and URLs readable in exported Word/PDF.
            font(p.add_run(m[1]+' '+m[2]),size)
        else:font(p.add_run(bit.strip('*')),size,bit.startswith('**'))

paths=[]
for source in sorted(OUT.glob('0[123]_*.md')):
    if len(sys.argv)>1 and not source.name.startswith(sys.argv[1]):
        continue
    doc=Document();sec=doc.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.top_margin=Cm(2.0);sec.bottom_margin=Cm(1.9)
    sec.left_margin=Cm(2.15);sec.right_margin=Cm(2.15)
    for sty in ['Normal','Title','Subtitle','Heading 1','Heading 2']:
        s=doc.styles[sty];s.font.name='Microsoft YaHei';s.font.color.rgb=RGBColor(0,0,0)
        s._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'Microsoft YaHei')
    for border in list(doc.styles.element.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
    normal=doc.styles['Normal'];normal.font.size=Pt(10.5)
    normal.paragraph_format.line_spacing=1.22;normal.paragraph_format.space_after=Pt(6)
    for name,size in [('Title',21),('Heading 1',14),('Heading 2',12)]:
        s=doc.styles[name];s.font.size=Pt(size);s.font.bold=True
        s.paragraph_format.space_before=Pt(12);s.paragraph_format.space_after=Pt(6)
        s.paragraph_format.keep_with_next=True
    title=doc.styles['Title'];title.paragraph_format.space_before=Pt(0)
    footer=sec.footer.paragraphs[0];footer.alignment=2
    font(footer.add_run('候选设计  未审批  |  '),8)
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
    lines=source.read_text(encoding='utf-8').splitlines();i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('# '):
            p=doc.add_paragraph(style='Title');title_text=line[2:]
            if title_text.startswith('M02'):
                inline(p,'M02健康事实双时态主库');p.add_run().add_break();inline(p,'与假设物理分表工程规格')
            elif title_text.startswith('M04'):
                inline(p,'M04复杂度三级路由');p.add_run().add_break();inline(p,'与核心自主运行PEV架构设计')
            else:inline(p,title_text)
            i+=1;continue
        if line.startswith('## '):inline(doc.add_paragraph(style='Heading 1'),line[3:]);i+=1;continue
        if line.startswith('### '):inline(doc.add_paragraph(style='Heading 2'),line[4:]);i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                vals=[v.strip() for v in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[-: ]+',v) for v in vals):rows.append(vals)
                i+=1
            n=len(rows[0]);table=doc.add_table(rows=1,cols=n);table.autofit=False
            widths=([4.3,6.2,6.2] if n==3 else [1.3,4.6,5.1,5.7] if n==4 else [16.7/n]*n)
            for j,w in enumerate(widths):table.columns[j].width=Cm(w)
            pr=table._tbl.tblPr
            borders=OxmlElement('w:tblBorders')
            for edge in ['top','left','bottom','right','insideH','insideV']:
                e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
            pr.append(borders)
            for rno,vals in enumerate(rows):
                row=table.rows[0] if rno==0 else table.add_row()
                if rno==0:
                    repeat=OxmlElement('w:tblHeader');row._tr.get_or_add_trPr().append(repeat)
                cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
                for j,value in enumerate(vals):
                    cell=row.cells[j];cell.width=Cm(widths[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    tcpr=cell._tc.get_or_add_tcPr();margins=OxmlElement('w:tcMar')
                    for side in ['top','left','bottom','right']:
                        e=OxmlElement('w:'+side);e.set(qn('w:w'),'90');e.set(qn('w:type'),'dxa');margins.append(e)
                    tcpr.append(margins);shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'DCE6F1' if rno==0 else 'F5F7FA' if rno%2==0 else 'FFFFFF');tcpr.append(shade)
                    p=cell.paragraphs[0];p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(2);p.paragraph_format.line_spacing=1.12
                    inline(p,value,9)
                    if rno==0:
                        for r in p.runs:r.bold=True
            doc.add_paragraph().paragraph_format.space_after=Pt(2)
            continue
        p=doc.add_paragraph();p.paragraph_format.widow_control=True
        inline(p,line)
        i+=1
    doc.core_properties.title=doc.paragraphs[0].text
    doc.core_properties.subject='架构候选修订与可核对契约'
    doc.core_properties.author='项目方案工作区'
    doc.core_properties.keywords='S1,CANDIDATE,NOT_APPROVED,NOT_IMPLEMENTED'
    dest=source.with_suffix('.docx');doc.save(dest);paths.append(str(dest))
all_paths=[str(p) for p in sorted(OUT.glob('0[123]_*.docx'))]
(CACHE/'deliverables.json').write_text(json.dumps(all_paths,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'docx_files':paths},ensure_ascii=False))
