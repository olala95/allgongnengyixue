"""Capture the pre-change workspace fingerprint; never edit existing originals."""
from pathlib import Path
import hashlib,json
B=Path(__file__).resolve().parent;ROOT=B.parents[1]
p=B/'m07_m09_m11_m17_原件起始指纹.json'
if not p.exists():
    files=[f for f in ROOT.rglob('*') if f.is_file() and '.git' not in f.parts and '__pycache__' not in f.parts
      and not any('审阅缓存' in part for part in f.parts) and f.name!='prepare_m07_m09_m11_m17.py']
    p.write_text(json.dumps({str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Pre-change fingerprint captured or retained')
