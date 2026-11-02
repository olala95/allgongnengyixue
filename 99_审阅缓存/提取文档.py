"""Read Office files from the organized workspace without changing originals."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import hashlib
import json
import posixpath
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'

def extract(path):
    lines = [f'SOURCE: {path}', f'SHA256: {hashlib.sha256(path.read_bytes()).hexdigest()}']
    with ZipFile(path) as archive:
        if path.suffix.lower() == '.docx':
            body = ET.fromstring(archive.read('word/document.xml')).find(W + 'body')
            for number, element in enumerate(body, 1):
                if element.tag == W + 'p':
                    value = ''.join(x.text or '' for x in element.iter(W + 't'))
                    if value:
                        lines.append(f'[B{number}] {value}')
                elif element.tag == W + 'tbl':
                    for row_number, row in enumerate(element.findall(W + 'tr'), 1):
                        cells = [' / '.join(''.join(x.text or '' for x in para.iter(W + 't')) for para in cell.findall(W + 'p')) for cell in row.findall(W + 'tc')]
                        lines.append(f'[B{number} R{row_number}] ' + ' | '.join(cells))
        else:
            strings = []
            if 'xl/sharedStrings.xml' in archive.namelist():
                strings = [''.join(x.text or '' for x in element.iter(S + 't')) for element in ET.fromstring(archive.read('xl/sharedStrings.xml'))]
            relationships = {e.attrib['Id']: e.attrib['Target'] for e in ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))}
            for sheet in ET.fromstring(archive.read('xl/workbook.xml')).find(S + 'sheets'):
                lines.append('\nSHEET: ' + sheet.attrib['name'])
                location = relationships[sheet.attrib[R + 'id']]
                location = location.lstrip('/') if location.startswith('/') else posixpath.normpath('xl/' + location)
                for row in ET.fromstring(archive.read(location)).iter(S + 'row'):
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
    return '\n'.join(lines)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', choices=('working', 'sources'), default='working')
    parser.add_argument('--list-only', action='store_true')
    args = parser.parse_args()
    folders = ['01_项目总控', '02_架构与跨模块契约', '03_模块方案'] if args.scope == 'working' else ['90_来源资料包']
    paths = sorted(path for folder in folders for path in (ROOT / folder).rglob('*') if path.is_file() and path.suffix.lower() in ('.docx', '.xlsx'))
    if args.list_only:
        print(json.dumps({'scope': args.scope, 'files': len(paths), 'sources': [str(p.relative_to(ROOT)) for p in paths]}, ensure_ascii=False))
        return
    destination = ROOT / '99_审阅缓存' / '重新提取' / args.scope
    manifest = []
    for path in paths:
        output = destination / path.relative_to(ROOT).with_suffix(path.suffix + '.txt')
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(extract(path), encoding='utf-8')
        manifest.append({'source': str(path), 'source_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'text': str(output)})
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'scope': args.scope, 'files': len(manifest), 'output': str(destination)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
