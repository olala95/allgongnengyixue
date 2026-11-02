from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import json

ROOT = Path(r'D:\功能医学agent')
OUT = Path(r'D:\功能医学agent\review_work\current_review_text\m02')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
manifest = []
for p in sorted(ROOT.glob('*.docx')):
    if not ('M02' in p.name or 'DomainCapability' in p.name):
        continue
    if p.suffix not in ('.docx', '.xlsx'):
        continue
    dest = OUT / p.relative_to(ROOT).with_suffix(p.suffix + '.txt')
    dest.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'SOURCE: {p}']
    with ZipFile(p) as z:
        if p.suffix == '.docx':
            body = ET.fromstring(z.read('word/document.xml')).find(W+'body')
            for n, el in enumerate(body, 1):
                if el.tag == W+'p':
                    text = ''.join(el.itertext()) if False else ''.join(x.text or '' for x in el.iter(W+'t'))
                    if text: lines.append(f'[B{n}] {text}')
                elif el.tag == W+'tbl':
                    for rowno, row in enumerate(el.findall(W+'tr'), 1):
                        cells = [' / '.join(''.join(x.text or '' for x in para.iter(W+'t')) for para in cell.findall(W+'p')) for cell in row.findall(W+'tc')]
                        lines.append(f'[B{n} R{rowno}] ' + ' | '.join(cells))
        else:
            strings = []
            if 'xl/sharedStrings.xml' in z.namelist():
                strings = [''.join(x.text or '' for x in si.iter(S+'t')) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
            rels = {e.attrib['Id']: e.attrib['Target'] for e in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
            for sheet in ET.fromstring(z.read('xl/workbook.xml')).find(S+'sheets'):
                lines.append('\nSHEET: '+sheet.attrib['name'])
                target = rels[sheet.attrib[R+'id']]
                target = target.lstrip('/') if target.startswith('/') else 'xl/'+target
                for row in ET.fromstring(z.read(target)).iter(S+'row'):
                    cells = []
                    for cell in row.findall(S+'c'):
                        value = cell.findtext(S+'v', default='')
                        if cell.attrib.get('t') == 's': value = strings[int(value)] if value else ''
                        elif cell.attrib.get('t') == 'inlineStr': value = ''.join(x.text or '' for x in cell.iter(S+'t'))
                        formula = cell.findtext(S+'f')
                        if value or formula: cells.append(cell.attrib['r']+'='+value+(f' [FORMULA: {formula}]' if formula else ''))
                    if cells: lines.append(' | '.join(cells))
    dest.write_text('\n'.join(lines), encoding='utf-8')
    manifest.append({'source':str(p),'text':str(dest),'lines':len(lines),'chars':sum(map(len,lines))})
(OUT.parent/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
for x in manifest: print(f"{x['lines']:4} {x['chars']:7} {Path(x['source']).name}")

