"""Refresh the existing candidate manifest and full-file index from Git's file set."""
from pathlib import Path
import hashlib
import json
import subprocess
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[1]
SS=ROOT/'00_权威合同_SingleSource'
INDEX='00_文件管理/03_全量文件索引.md'

def source_paths():
    raw=subprocess.check_output(['git','-C',str(ROOT),'ls-files','-z','--cached','--others','--exclude-standard'])
    return sorted({x.decode('utf-8') for x in raw.split(b'\0') if x and (ROOT/x.decode('utf-8')).is_file()})

def main():
    files=source_paths()
    manifest_path=SS/'contract_manifest.json'
    manifest=json.loads(manifest_path.read_text('utf-8'))
    manifest['files']=[{'path':rel.removeprefix('00_权威合同_SingleSource/'),
        'bytes':(ROOT/rel).stat().st_size,'sha256':hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()}
        for rel in files if rel.startswith('00_权威合同_SingleSource/') and rel!='00_权威合同_SingleSource/contract_manifest.json']
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf-8',newline='\n')
    files=[rel for rel in files if rel!=INDEX]
    lines=['# 全量文件索引','','本索引按当前 Git 候选文件集合生成，排除索引自身和本地运行缓存。目录归档、测试通过或上传均不改变 Owner/CR 审批状态。','',f'共 {len(files)} 份文件，总字节数 {sum((ROOT/p).stat().st_size for p in files):,}。','','| 目录 | 文件数 |','| --- | ---: |']
    for folder in sorted({p.split('/')[0] for p in files if '/' in p}):
        lines.append(f'| {folder} | {sum(p.startswith(folder+"/") for p in files)} |')
    lines+=['','| 文件 | 字节数 |','| --- | ---: |']
    for rel in files:
        lines.append(f'| [{rel}](../{quote(rel,safe="/")}) | {(ROOT/rel).stat().st_size:,} |')
    (ROOT/INDEX).write_text('\n'.join(lines)+'\n','utf-8',newline='\n')
    print(json.dumps({'manifest_files':len(manifest['files']),'indexed_files':len(files)}))

if __name__=='__main__': main()
