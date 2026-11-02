from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

root = Path(r'D:\功能医学agent')
out = root / 'review_work/current_review_text/m01'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
for p in root.glob('M01*'):
    if p.suffix not in ('.docx', '.xlsx'):
        continue
    lines = [f'SOURCE: {p}']
    with ZipFile(p) as z:
        if p.suffix == '.docx':
            body = ET.fromstring(z.read('word/document.xml')).find(W+'body')
            for n, el in enumerate(body, 1):
                if el.tag == W+'p':
                    v = ''.join(x.text or '' for x in el.iter(W+'t'))
                    if v:
                        lines.append(f'[B{n}] {v}')
                elif el.tag == W+'tbl':
                    for rn, row in enumerate(el.findall(W+'tr'), 1):
                        cells = [' / '.join(''.join(x.text or '' for x in para.iter(W+'t')) for para in cell.findall(W+'p')) for cell in row.findall(W+'tc')]
                        lines.append(f'[B{n} R{rn}] ' + ' | '.join(cells))
        else:
            strings = []
            if 'xl/sharedStrings.xml' in z.namelist():
                strings = [''.join(x.text or '' for x in si.iter(S+'t')) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
            rels = {e.attrib['Id']: e.attrib['Target'] for e in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
            for sheet in ET.fromstring(z.read('xl/workbook.xml')).find(S+'sheets'):
                lines.append('SHEET: ' + sheet.attrib['name'])
                target = rels[sheet.attrib[R+'id']]
                target = target.lstrip('/') if target.startswith('/') else 'xl/' + target
                for row in ET.fromstring(z.read(target)).iter(S+'row'):
                    cells = []
                    for cell in row.findall(S+'c'):
                        v = cell.findtext(S+'v', default='')
                        if cell.attrib.get('t') == 's':
                            v = strings[int(v)] if v else ''
                        elif cell.attrib.get('t') == 'inlineStr':
                            v = ''.join(x.text or '' for x in cell.iter(S+'t'))
                        f = cell.findtext(S+'f')
                        if v or f:
                            cells.append(cell.attrib['r'] + '=' + v + (f' [FORMULA: {f}]' if f else ''))
                    if cells:
                        lines.append(' | '.join(cells))
    dest = out / (p.name + '.txt')
    dest.write_text('\n'.join(lines), encoding='utf-8')
    print(dest.name, len(lines))
