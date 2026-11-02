from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import json
import posixpath

ROOT = Path(r'D:\功能医学agent')
OUT = ROOT / 'review_work' / 'current_review_text'
OUT.mkdir(parents=True, exist_ok=True)
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
manifest = []
for p in sorted(ROOT.iterdir()):
    if p.suffix.lower() not in ('.docx', '.xlsx'):
        continue
    lines = [f'SOURCE: {p}']
    with ZipFile(p) as z:
        if p.suffix.lower() == '.docx':
            body = ET.fromstring(z.read('word/document.xml')).find(W + 'body')
            for n, el in enumerate(body, 1):
                if el.tag == W + 'p':
                    value = ''.join(x.text or '' for x in el.iter(W + 't'))
                    if value:
                        lines.append(f'[B{n}] {value}')
                elif el.tag == W + 'tbl':
                    for rowno, row in enumerate(el.findall(W + 'tr'), 1):
                        cells = [' / '.join(''.join(x.text or '' for x in para.iter(W + 't')) for para in cell.findall(W + 'p')) for cell in row.findall(W + 'tc')]
                        lines.append(f'[B{n} R{rowno}] ' + ' | '.join(cells))
        else:
            strings = []
            if 'xl/sharedStrings.xml' in z.namelist():
                strings = [''.join(x.text or '' for x in si.iter(S + 't')) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
            rels = {e.attrib['Id']: e.attrib['Target'] for e in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
            for sheet in ET.fromstring(z.read('xl/workbook.xml')).find(S + 'sheets'):
                lines.append('\nSHEET: ' + sheet.attrib['name'])
                target = rels[sheet.attrib[R + 'id']]
                target = target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/' + target)
                for row in ET.fromstring(z.read(target)).iter(S + 'row'):
                    cells = []
                    for cell in row.findall(S + 'c'):
                        value = cell.findtext(S + 'v', default='')
                        if cell.attrib.get('t') == 's':
                            value = strings[int(value)] if value else ''
                        elif cell.attrib.get('t') == 'inlineStr':
                            value = ''.join(x.text or '' for x in cell.iter(S + 't'))
                        formula = cell.findtext(S + 'f')
                        if value or formula:
                            cells.append(cell.attrib['r'] + '=' + value + (f' [FORMULA: {formula}]' if formula else ''))
                    if cells:
                        lines.append(' | '.join(cells))
    dest = OUT / (p.name + '.txt')
    dest.write_text('\n'.join(lines), encoding='utf-8')
    manifest.append({'source': str(p), 'text': str(dest), 'lines': len(lines), 'chars': sum(map(len, lines))})
(OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
for item in manifest:
    print(f"{item['lines']:4} {item['chars']:7} {Path(item['source']).name}")
