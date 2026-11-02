from pathlib import Path
from zipfile import ZipFile, BadZipFile
from io import BytesIO
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[1]
patterns={
    'private_key':re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'github_token':re.compile(rb'gh[pousr]_[A-Za-z0-9]{30,}'),
    'github_pat':re.compile(rb'github_pat_[A-Za-z0-9_]{40,}'),
    'aws_access_key':re.compile(rb'AKIA[A-Z0-9]{16}'),
    'openai_key':re.compile(rb'sk-(?:proj-)?[A-Za-z0-9_-]{40,}'),
}
findings=[]
def scan(data,location,depth=0):
    for kind,pattern in patterns.items():
        if pattern.search(data):findings.append({'file':location,'kind':kind})
    if depth<2 and data[:4]==b'PK\x03\x04':
        try:
            with ZipFile(BytesIO(data)) as z:
                for item in z.infolist():
                    if not item.is_dir() and item.file_size<10000000:
                        scan(z.read(item),location+'!'+item.filename,depth+1)
        except BadZipFile:pass
files=[]
for p in ROOT.rglob('*'):
    if not p.is_file():continue
    rel=p.relative_to(ROOT)
    if rel.parts[0] in ('99_审阅缓存','.git'):continue
    if p.name.startswith('~$') or p.name.startswith('.env') or p.suffix.lower() in ('.key','.pem','.tmp','.pyc'):continue
    data=p.read_bytes()
    scan(data,str(rel))
    files.append({'path':rel.as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
result={'files':files,'count':len(files),'bytes':sum(x['bytes'] for x in files),'credential_pattern_findings':findings,'excluded':'99_审阅缓存、凭据与临时文件'}
(ROOT/'99_审阅缓存/github_upload_manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='files'},ensure_ascii=False))
if findings:raise SystemExit(1)
