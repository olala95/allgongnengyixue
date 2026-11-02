from pathlib import Path,PurePosixPath
import hashlib,json,zipfile,sys
ROOT=Path('D:/功能医学agent');B=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐'
OUT=B/'pack00_执行回执_20261102';DEST=ROOT/'99_审阅缓存/code_workspace_dev03'
z=ROOT/'90_来源资料包/Agent项目_当前工作资料包_20261031/06_M00工程底座/个性化精准营养管理Agent平台_M00-DEV-03数据库底座源码与验收交付包_V1.0.zip'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=sha(z);files=[]
with zipfile.ZipFile(z) as archive:
    seen=set()
    for info in archive.infolist():
        path=PurePosixPath(info.filename)
        if path.is_absolute() or '..' in path.parts or '\\' in info.filename or ':' in info.filename:raise ValueError('unsafe ZIP member')
        if path.parts[0]!='M00_DEV03_project' or info.is_dir():continue
        if info.filename.casefold() in seen:raise ValueError('duplicate archive path')
        seen.add(info.filename.casefold())
        target=DEST.joinpath(*path.parts).resolve()
        if not target.is_relative_to(DEST.resolve()):raise ValueError('ZIP target escapes sandbox')
        data=archive.read(info)
        if target.exists():
            if target.read_bytes()!=data:raise ValueError('existing sandbox source differs; never overwrite')
        else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        files.append(dict(path=str(target.relative_to(DEST/'M00_DEV03_project')),sha256=sha(target),bytes=len(data)))
assert sha(z)==before
(OUT/'dev03_source_manifest.json').write_text(json.dumps(dict(archive=str(z),archive_sha256=before,source_root=str(DEST/'M00_DEV03_project'),files=files),ensure_ascii=False,indent=2),encoding='utf-8')
sys.stdout.reconfigure(encoding='utf-8');print(json.dumps(dict(code_root=str(DEST/'M00_DEV03_project'),files=len(files),zip_sha256=before),ensure_ascii=False))
