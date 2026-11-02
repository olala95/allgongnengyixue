from pathlib import Path
from zipfile import ZipFile
from urllib.parse import unquote
import hashlib
import json
import re
import runpy
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MANAGEMENT = ROOT / '00_文件管理'
plan = json.loads((MANAGEMENT / '整理前清单与移动计划.json').read_text(encoding='utf-8-sig'))
issues = []
for record in plan['files']:
    path = Path(record['new_path'])
    if not path.is_file():
        issues.append({'kind': 'missing_original', 'path': str(path)})
        continue
    if path.stat().st_size != record['size_bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
        issues.append({'kind': 'original_changed', 'path': str(path)})
    if Path(record['old_path']).exists():
        issues.append({'kind': 'old_location_still_exists', 'path': record['old_path']})

office = [Path(r['new_path']) for r in plan['files'] if Path(r['new_path']).suffix.lower() in ('.docx', '.xlsx')]
extractor = runpy.run_path(str(ROOT / '99_审阅缓存' / '提取文档.py'))
external_relationships = []
for path in office:
    try:
        content = extractor['extract'](path)
        if not content.startswith('SOURCE: ') or len(content.splitlines()) < 3:
            issues.append({'kind': 'empty_office_extraction', 'path': str(path)})
        with ZipFile(path) as archive:
            for name in archive.namelist():
                if name.endswith('.rels'):
                    for relationship in ET.fromstring(archive.read(name)):
                        if relationship.attrib.get('TargetMode') == 'External':
                            external_relationships.append({'file': str(path), 'target': relationship.attrib.get('Target')})
    except Exception as error:
        issues.append({'kind': 'office_read_failure', 'path': str(path), 'error': str(error)})

navigation_files = [ROOT / '00_先看这里.md', MANAGEMENT / '01_文件索引.md', MANAGEMENT / '02_整理说明与校验.md', ROOT / '99_审阅缓存/缓存使用说明.md', ROOT / '05_新资料收件箱/放新文件到这里.md']
links = 0
for page in navigation_files:
    for raw in re.findall(r'\[[^\]]*\]\(([^)]+)\)', page.read_text(encoding='utf-8')):
        if '://' in raw or raw.startswith('#'):
            continue
        links += 1
        resolved = (page.parent / unquote(raw.split('#', 1)[0])).resolve()
        if not resolved.exists():
            issues.append({'kind': 'missing_navigation_target', 'page': str(page), 'link': raw})

report = {
    'status': 'PASS' if not issues else 'FAIL',
    'original_files_checked': len(plan['files']),
    'original_content_changes': sum(x['kind'] == 'original_changed' for x in issues),
    'office_files_read_successfully': len(office) - sum(x['kind'] == 'office_read_failure' for x in issues),
    'external_office_relationships': external_relationships,
    'navigation_links_checked': links,
    'working_office_files': sum(str(p.relative_to(ROOT)).startswith(('01_项目总控', '02_架构与跨模块契约', '03_模块方案')) for p in office),
    'source_office_files': sum(str(p.relative_to(ROOT)).startswith('90_来源资料包') for p in office),
    'issues': issues,
    'scope': '文件完整性、Office只读提取与导航检查；不是系统测试或方案审批',
}
(MANAGEMENT / '最终检查结果.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False))
if issues:
    raise SystemExit(1)
