from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import re, sys

p = Path(sys.argv[1])
pattern = re.compile(sys.argv[2])
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
with ZipFile(p) as z:
    body = ET.fromstring(z.read('word/document.xml')).find(W+'body')
    print('SOURCE', p)
    for n, el in enumerate(body, 1):
        if el.tag == W+'p':
            text = ''.join(x.text or '' for x in el.iter(W+'t'))
            if pattern.search(text):
                print(f'[B{n}] {text}')
        elif el.tag == W+'tbl':
            for rn, row in enumerate(el.findall(W+'tr'), 1):
                cells = [' / '.join(''.join(x.text or '' for x in para.iter(W+'t')) for para in cell.findall(W+'p')) for cell in row.findall(W+'tc')]
                text = ' | '.join(cells)
                if pattern.search(text):
                    print(f'[B{n} R{rn}] {text}')
