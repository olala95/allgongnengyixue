"""Generate an M16 review copy from the one editable Markdown source.

Requires python-docx==1.2.0. Generated copies are NOT approved releases.
Output stays outside the editable source tree. Render-review before publication.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from check_m16_source import ROOT, POLICY, check


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error('Generate outside the repository, then render-review before publishing a derived copy.')
    if output.exists() or output.with_suffix('.source.json').exists():
        parser.error('Refusing to overwrite an existing review copy or provenance record.')
    check()
    import docx
    from docx import Document
    from docx.shared import Inches, Pt
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    if docx.__version__ != '1.2.0':
        parser.error('Use the pinned python-docx==1.2.0 converter.')
    policy = json.loads(POLICY.read_text(encoding='utf-8'))
    source = ROOT / policy['editable_source']['path']
    lines = source.read_text(encoding='utf-8').splitlines()
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.top_margin = section.bottom_margin = Inches(.75)
    section.left_margin = section.right_margin = Inches(.7)
    for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'Heading 3']:
        style = document.styles[name]
        style.font.name = 'Microsoft YaHei'
        style.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
    document.styles['Normal'].font.size = Pt(11)
    document.styles['Normal'].paragraph_format.space_after = Pt(6)
    document.styles['Normal'].paragraph_format.line_spacing = 1.15
    def inline(paragraph, value):
        for part in re.split(r'(\*\*.*?\*\*|`[^`]+`)', value):
            run = paragraph.add_run(part[2:-2] if part.startswith('**') else part[1:-1] if part.startswith('`') else part)
            if part.startswith('**'):
                run.bold = True
            elif part.startswith('`'):
                run.font.name = 'Consolas'
    code = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('```'):
            code = not code
        elif code:
            p = document.add_paragraph()
            run = p.add_run(line)
            run.font.name, run.font.size = 'Consolas', Pt(9)
        elif line == '<!-- PAGEBREAK -->':
            document.add_page_break()
        elif re.match(r'^#{1,4} ', line):
            level = len(line) - len(line.lstrip('#'))
            p = document.add_paragraph(style='Title' if level == 1 else f'Heading {min(level-1, 3)}')
            inline(p, line[level+1:])
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            i -= 1
            width = max(map(len, rows))
            table = document.add_table(rows=0, cols=width)
            table.style = 'Table Grid'
            for row_no, cells in enumerate(rows):
                row = table.add_row()
                for index, value in enumerate(cells):
                    inline(row.cells[index].paragraphs[0], value)
                if row_no == 0:
                    prop = row._tr.get_or_add_trPr()
                    prop.append(OxmlElement('w:tblHeader'))
                    for cell in row.cells:
                        for run in cell.paragraphs[0].runs:
                            run.bold = True
            document.add_paragraph()
        elif line.strip() and line != '---':
            p = document.add_paragraph(style='List Bullet' if line.startswith('- ') else 'Normal')
            inline(p, line[2:] if line.startswith('- ') else line)
        i += 1
    assert not code, 'Unclosed Markdown code block'
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    document.core_properties.title = 'M16 受控循证知识库工程规格'
    document.core_properties.subject = 'DEVELOPMENT_SYNTHETIC_ONLY generated review copy'
    document.core_properties.keywords = 'M16-SOURCE-20261106-C source-sha256=' + source_sha
    document.core_properties.comments = 'Generated from Markdown. Edit the source only. Not a production or clinical approval.'
    output.parent.mkdir(parents=True, exist_ok=True)
    document.save(output)
    receipt = {'source': policy['editable_source']['path'], 'source_sha256': source_sha,
               'derived_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
               'converter': 'python-docx==1.2.0', 'direction': 'MARKDOWN_TO_DOCX_ONLY',
               'render_review': 'NOT_RUN', 'publish_allowed': False}
    output.with_suffix('.source.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'generated': str(output), 'publish_allowed': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
