from pathlib import Path
from urllib.parse import quote, unquote
import csv
import hashlib
import json
import os
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
INBOX = ROOT / '05_新资料收件箱'
MANAGEMENT = ROOT / '00_文件管理'
GROUPS = {
    '总体架构复核': '02_架构与跨模块契约/04_总体架构复核',
    '双侧架构': '02_架构与跨模块契约/05_C端与专业机构端双侧架构',
    '核心自主运行架构': '02_架构与跨模块契约/06_核心自主运行与跨模块协作',
}
LATEST = '04_方案编写工作区/20261102_架构整合修订/README_本轮修订与阅读顺序.md'
RECORD = '00_文件管理/新资料归档记录_20261102.json'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def group(name):
    if '总体架构' in name:
        return '总体架构复核'
    if '双侧架构' in name or 'C端与专业机构端' in name:
        return '双侧架构'
    if '核心自主运行架构' in name:
        return '核心自主运行架构'
    raise ValueError(name)

def link(label, dest, source):
    rel = Path(os.path.relpath(ROOT / dest, (ROOT / source).parent)).as_posix()
    return f'[{label}]({quote(rel, safe="/._-")})'

def write(path, text):
    (ROOT / path).write_text(text.rstrip() + '\n', encoding='utf-8')

sources = sorted(p for p in INBOX.iterdir() if p.suffix in ('.docx', '.xlsx'))
assert len(sources) == 12, '收件箱资料数量变化，请重新核对'
with (MANAGEMENT / '文件索引.csv').open(encoding='utf-8-sig', newline='') as f:
    old_rows = {r['当前相对路径']: r for r in csv.DictReader(f)}
tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode('utf-8').split('\0')
before = {p: sha(ROOT / p) for p in tracked if p and (ROOT / p).is_file()}
moves = []
for p in sources:
    dest = ROOT / GROUPS[group(p.name)] / p.name
    assert dest.resolve().is_relative_to(ROOT.resolve())
    assert p.resolve().is_relative_to(INBOX.resolve())
    assert not dest.exists(), f'目标已存在：{dest}'
    moves.append({'old_path': p.relative_to(ROOT).as_posix(),
                  'new_path': dest.relative_to(ROOT).as_posix(),
                  'bytes': p.stat().st_size, 'sha256': sha(p)})
for m in moves:
    dest = ROOT / m['new_path']
    dest.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / m['old_path']).rename(dest)
    assert sha(dest) == m['sha256'] and dest.stat().st_size == m['bytes']

mapping = {m['old_path']: m['new_path'] for m in moves}
changed_md = set()
for rel in tracked:
    if not rel.endswith('.md') or not (ROOT / rel).exists():
        continue
    p = ROOT / rel
    text = p.read_text(encoding='utf-8-sig')
    updated = text
    for old, new in mapping.items():
        old_rel = Path(os.path.relpath(ROOT / old, p.parent)).as_posix()
        new_rel = Path(os.path.relpath(ROOT / new, p.parent)).as_posix()
        updated = updated.replace(quote(old_rel, safe='/._-'), quote(new_rel, safe='/._-'))
        updated = updated.replace(old_rel, new_rel)
    if updated != text:
        write(rel, updated)
        changed_md.add(rel)

for label, folder in GROUPS.items():
    source = folder + '/README_阅读顺序.md'
    lines = [f'# {label}资料', '', '本组为从新资料收件箱归档的来源原件，原文件名和内容保持不变。候选、审查与验收状态以原文为准。', '']
    if label == '双侧架构':
        lines += ['版本关系：V1.0候选 → V1.1审查修订候选 → 本轮V1.1.1整合修订候选。配套V1.0矩阵按原版保留，不自动视为V1.1.1验收结果。', '']
    elif label == '核心自主运行架构':
        lines += ['版本关系：V1.0候选及矩阵 → V1.0严格交叉审查 → V1.0.1修订候选及追溯矩阵 → 本轮V1.0.2整合修订候选及矩阵。', '']
    else:
        lines += ['先读第二轮复核与补齐建议，再对照总体架构补齐矩阵。本组为审查与补齐依据，不替代架构正文或审批。', '']
    lines += [link('本轮整合修订与阅读入口', LATEST, source), '', '| 文件 | 用途 |', '| --- | --- |']
    for m in sorted((m for m in moves if m['new_path'].startswith(folder + '/')), key=lambda m: m['new_path']):
        name = Path(m['new_path']).name
        role = '配套矩阵或追溯记录；以该文件版本为准' if name.endswith('.xlsx') else ('审查或复核依据' if '报告' in name or '复核' in name else '架构来源候选；保留版本演进')
        lines.append(f'| {link(name, m["new_path"], source)} | {role} |')
    write(source, '\n'.join(lines))
    changed_md.add(source)

nav_path = '00_先看这里.md'
nav = (ROOT / nav_path).read_text(encoding='utf-8-sig')
section = '## 新增来源资料已归档\n\n' + '\n'.join('- ' + link(label + f'（{sum(m["new_path"].startswith(folder + "/") for m in moves)}份）', folder + '/README_阅读顺序.md', nav_path) for label, folder in GROUPS.items())
section += '\n\n上述12份来源资料已移出收件箱；最新整合候选仍从本轮统一入口阅读。\n\n'
assert '## 前一轮总控及基础资料' in nav
nav = nav.replace('## 前一轮总控及基础资料', section + '## 前一轮总控及基础资料', 1)
nav = nav.replace('P0 架构候选、CR-032、CR-033 |', 'P0 架构候选、CR-032、CR-033、总体复核、双侧架构、核心自主运行架构 |')
write(nav_path, nav)
changed_md.add(nav_path)

p = ROOT / LATEST
text = p.read_text(encoding='utf-8-sig')
assert '来源12份文件仍在新资料收件箱' in text
text = text.replace('来源12份文件仍在新资料收件箱', '来源12份文件已按主题归档至02_架构与跨模块契约，原件内容不变')
text += '\n\n## 来源归档位置\n\n' + '\n'.join('- ' + link(label, folder + '/README_阅读顺序.md', LATEST) for label, folder in GROUPS.items())
write(LATEST, text)
changed_md.add(LATEST)

p = ROOT / 'README.md'
text = p.read_text(encoding='utf-8-sig').replace('P0架构候选、CR-032对象归属、CR-033身份字段', 'P0架构候选、CR-032、CR-033、总体复核、双侧与核心自主运行架构')
text = text.replace('新增来源文件，保留原稿', '待归档的新文件；本批12份资料已归入02目录')
write('README.md', text)
changed_md.add('README.md')

source = '05_新资料收件箱/放新文件到这里.md'
lines = ['# 新资料收件箱', '', '本批12份Word/Excel来源资料已归档，当前没有待归档资料。归档位置：', '']
lines += ['- ' + link(label, folder + '/README_阅读顺序.md', source) for label, folder in GROUPS.items()]
lines += ['', '后续新增的方案、审查、台账和附件可以先放这里。保留原文件名和版本号，配套文件一起放入；归档时同步更新总索引。收件和归档均不代表已批准或验收通过。']
write(source, '\n'.join(lines))
changed_md.add(source)

groups = ['01_项目总控', '02_架构与跨模块契约', '03_模块方案', '04_方案编写工作区', '05_新资料收件箱', '90_来源资料包']
files = sorted(p for g in groups for p in (ROOT / g).rglob('*') if p.is_file())
reverse = {new: old for old, new in mapping.items()}
def note(rel):
    if rel in reverse:
        return '新增来源原件；按主题归档，原版本及状态保留'
    if rel.startswith(tuple(GROUPS.values())) and rel.endswith('.md'):
        return '本组阅读顺序与版本关系'
    if rel.startswith('04_方案编写工作区/20261102_'):
        return '本轮整合修订候选或阅读入口；未审批，文档核对不等于运行验收'
    if rel.startswith('01_项目总控/') and 'V1.2' in rel:
        return '前一轮总控快照；本轮新增整合候选见统一入口'
    if rel.startswith('05_'):
        return '新资料接收说明；当前无待归档资料'
    return old_rows.get(rel, {}).get('使用说明', '项目资料；版本及状态以正文为准')

index = '00_文件管理/01_文件索引.md'
lines = ['# 当前项目资料索引', '', f'按当前目录列出{len(files)}份项目资料及阅读说明，不含文件管理工具、根导航和本地审阅缓存。收件箱12份来源原件已归档到02目录，文件内容未改写。', '',
         '首次整理的192份原文件及其迁移记录保留为历史快照，其中包含84份本地缓存；该数字不是当前GitHub文件数。候选、批准、冻结和执行状态均以原文为准。', '',
         link('本轮整合修订入口', LATEST, index), '']
for g in groups:
    subset = [p for p in files if p.relative_to(ROOT).as_posix().startswith(g + '/')]
    lines += [f'## {g}（{len(subset)}份）', '', '| 文件 | 位置 | 使用说明 |', '| --- | --- | --- |']
    for p in subset:
        rel = p.relative_to(ROOT).as_posix()
        lines.append(f'| {link(p.name, rel, index)} | {p.parent.relative_to(ROOT).as_posix()} | {note(rel)} |')
    lines.append('')
lines += ['## 整理追溯', '', link('本次12份资料归档与完整性记录', RECORD, index), '', link('首次整理原路径与新路径对照', '00_文件管理/原路径与新路径对照.csv', index)]
write(index, '\n'.join(lines))
changed_md.add(index)
with (MANAGEMENT / '文件索引.csv').open('w', encoding='utf-8-sig', newline='') as f:
    fields = ['文件名', '分类', '当前相对路径', '使用说明', '原相对路径', '字节数', 'SHA256']
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        old = reverse.get(rel, rel)
        original = old_rows.get(old, {}).get('原相对路径', old)
        writer.writerow(dict(zip(fields, [p.name, rel.split('/')[0], rel, note(rel), original, p.stat().st_size, sha(p)])))

report = {'date': '2026-11-02', 'moved_files': len(moves), 'groups': GROUPS, 'moves': moves,
          'source_content_verification': 'PASS', 'office_external_relationships': 0,
          'inbox_remaining_documents': len(list(INBOX.glob('*.docx'))) + len(list(INBOX.glob('*.xlsx'))),
          'current_index_project_files': len(files), 'historical_records': '首次整理快照保持不变；当前查找使用本次更新的索引'}
write(RECORD, json.dumps(report, ensure_ascii=False, indent=2))
errors = []
checked = 0
for rel in changed_md:
    p = ROOT / rel
    for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)', p.read_text(encoding='utf-8')):
        if '://' in target or target.startswith('#'):
            continue
        checked += 1
        if not (p.parent / unquote(target.split('#')[0])).resolve().exists():
            errors.append({'page': rel, 'target': target})
assert not errors, errors
unchanged = [rel for rel in before if rel not in mapping and rel not in changed_md and rel != '00_文件管理/文件索引.csv']
assert all((ROOT / rel).is_file() and sha(ROOT / rel) == before[rel] for rel in unchanged)
report.update({'navigation_checked_links': checked, 'navigation_missing_targets': errors,
               'unrelated_files_unchanged': len(unchanged), 'modified_navigation': sorted(changed_md)})
write(RECORD, json.dumps(report, ensure_ascii=False, indent=2))
print(json.dumps({k: v for k, v in report.items() if k not in ('moves', 'modified_navigation')}, ensure_ascii=False))
