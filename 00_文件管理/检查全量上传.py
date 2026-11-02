"""生成全量文件清单；检查结果只记录位置，不输出凭据内容。"""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile, BadZipFile
import hashlib
import json
import os
import re
import csv
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {'.git', 'node_modules', '__pycache__', 'pycache', '.pytest_cache', '.ruff_cache', '.mypy_cache', 'site-packages'}
PATTERNS = {
    'private_key': rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    'github_token': rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})',
    'aws_access_key': rb'AKIA[A-Z0-9]{16}',
    'openai_key': rb'sk-(?:proj-)?[A-Za-z0-9_-]{40,}',
    'database_url_password': rb'postgres(?:ql)?(?:\+[a-z0-9]+)?://[^\s:/<>]+:([^\s@<>]+)@([^\s/\x22\x27]+)',
}
FINDINGS = []


def scan(data, location, depth=0):
    for kind, pattern in PATTERNS.items():
        for match in re.finditer(pattern, data):
            if kind == 'database_url_password':
                value = match.group(1).lower()
                if any(marker in value for marker in (b'password', b'example', b'change', b'redact', b'placeholder', b'${', b'%7b')):
                    continue
                # 本项目DEV03文档、CI与负向测试中的本地演示连接串。
                host = match.group(2).lower().split(b':')[0]
                if host in (b'localhost', b'127.0.0.1', b'host', b'192.0.2.1'):
                    continue
            FINDINGS.append({'file': location, 'kind': kind, 'line': data[:match.start()].count(b'\n') + 1})
    if depth < 3 and data[:4] == b'PK\x03\x04':
        try:
            with ZipFile(BytesIO(data)) as archive:
                for item in archive.infolist():
                    if not item.is_dir() and item.file_size < 20_000_000:
                        scan(archive.read(item), location + '!' + item.filename, depth + 1)
        except BadZipFile:
            pass


def inventory():
    files, excluded = [], []
    for current, directories, names in os.walk(ROOT, followlinks=False):
        for name in list(directories):
            path = Path(current) / name
            if name in SKIP_DIRS or name.startswith(('.venv', 'venv')) or path.is_symlink() or path.is_junction():
                directories.remove(name)
                if name != '.git':
                    excluded.append({'path': path.relative_to(ROOT).as_posix(), 'reason': '本地依赖、运行缓存或目录联接'})
        for name in names:
            path = Path(current) / name
            rel = path.relative_to(ROOT).as_posix()
            if name in ('全量上传文件清单.json', '全量上传核验结果.json', 'GitHub上传回执.json', '03_全量文件索引.md', '全量文件索引.csv'):
                continue
            if (name == '.env' or name.startswith('.env.') and name not in ('.env.example', '.env.sample')) or path.suffix.lower() in ('.pem', '.key', '.pyc', '.pyo', '.tmp') or name.startswith('~$') or name in ('.DS_Store', 'Thumbs.db'):
                excluded.append({'path': rel, 'reason': '本地凭据或临时文件'})
                continue
            data = path.read_bytes()
            scan(data, rel)
            files.append({'path': rel, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    return sorted(files, key=lambda row: row['path']), excluded


if __name__ == '__main__':
    files, excluded = inventory()
    result = {'date': '2026-11-02', 'file_count': len(files), 'bytes': sum(row['bytes'] for row in files), 'files': files, 'exclusions': excluded, 'credential_pattern_findings': FINDINGS, 'scope': '所有项目资料、源码、测试、来源附件、审阅记录；不含Git数据库、本地依赖、运行缓存与凭据。生成的全量索引、清单、核验结果与上传回执不参与自身指纹计算。数据库连接串中的本机演示/测试数据及占位符保留原样。'}
    (ROOT / '00_文件管理/全量上传文件清单.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (ROOT / '00_文件管理/全量文件索引.csv').open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=['path', 'bytes', 'sha256'])
        writer.writeheader()
        writer.writerows(files)
    lines = ['# 全量项目文件索引', '', f'2026年11月2日；共{len(files)}份文件，{sum(row["bytes"] for row in files):,}字节。包含项目资料、源码、测试、来源附件和审阅记录；不包含Git内部数据、本地依赖、运行缓存和凭据。此处数量不含自动生成的全量索引、清单、核验结果与上传回执本身。', '', '候选、审批及执行状态以各文件正文为准。既有分类索引和历史整理记录继续保留。', '', '[最新阅读入口](../04_方案编写工作区/20261102_架构优化升级与模块补齐/README_本轮修改清单与阅读顺序.md) · [CSV索引](全量文件索引.csv) · [SHA256清单及排除项](全量上传文件清单.json)', '']
    for group in sorted({row['path'].split('/')[0] for row in files}):
        rows = [row for row in files if row['path'].split('/')[0] == group]
        lines += [f'## {group}（{len(rows)}份）', '', '| 文件位置 | 字节数 |', '| --- | ---: |']
        lines += [f'| [{row["path"]}](../{quote(row["path"], safe="/._-")}) | {row["bytes"]} |' for row in rows]
        lines.append('')
    (ROOT / '00_文件管理/03_全量文件索引.md').write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps({key: value for key, value in result.items() if key not in ('files', 'exclusions')}, ensure_ascii=False, indent=2))
