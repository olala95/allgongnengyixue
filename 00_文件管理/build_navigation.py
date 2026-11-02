from pathlib import Path
import csv
import json
import re
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[1]
MANAGEMENT = ROOT / '00_文件管理'
plan = json.loads((MANAGEMENT / '整理前清单与移动计划.json').read_text(encoding='utf-8-sig'))
records = plan['files']
generated = []

def write(relative, content):
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f'拒绝覆盖已有文件: {path}')
    path.write_text(content.rstrip() + '\n', encoding='utf-8')
    generated.append(path)

def target(name):
    matches = [r['new_relative_path'] for r in records if Path(r['new_path']).name == name]
    if len(matches) != 1:
        raise ValueError((name, matches))
    return matches[0]

def link(label, relative, from_file='00_先看这里.md'):
    import os
    dest = ROOT / relative
    # Forward links are checked after all navigation files have been written.
    rel = Path(os.path.relpath(dest, (ROOT / from_file).parent)).as_posix()
    return f'[{label}]({quote(rel, safe="/._-")})'

def doc(label, name, from_file='00_先看这里.md'):
    return link(label, target(name), from_file)

def note(record):
    p = record['new_relative_path']
    n = Path(record['new_path']).name
    if p.startswith('99_审阅缓存/'):
        return '历史审阅缓存；其中旧路径通过迁移对照定位'
    if p.startswith('90_来源资料包/'):
        if '01_当前采用基线/' in p:
            return '来源包中的架构/流程参考及审批台账；以原文状态为准，来源归档不代表作废'
        return '来源资料原件；保持原资料包结构与原文状态'
    if '90_历史版本/' in p or '90_历史参考/' in p:
        return '历史版本或早期任务参考；保留追溯，不自动作为当前版本'
    if n.startswith('功能医学健康管理Agent_项目总控'):
        return '当前已提供的最新总控阅读入口；V1.2 未冻结，原有待修项仍保留'
    if '/开发交接参考/' in p:
        return '开发治理/路线参考；当前工作阶段仍是完善方案'
    if '/02_CR032_' in p or '/03_CR033_' in p:
        return '对象归属或身份字段候选提案/复核/矩阵；不代表已批准或验收通过'
    if p.startswith('02_架构与跨模块契约/'):
        return '架构候选裁决材料；与来源包参考基线对照使用'
    if '/M02_健康事实与HFG/' in p:
        return 'M02/HFG 候选设计或审查；可见总纲到 V1.1，总控所引 V1.3 原件未随本批提供'
    if n.endswith('.zip'):
        return '原始归档包；未展开、不删除、不改内容'
    if p.startswith('03_模块方案/'):
        return '模块方案/工程任务/验收设计或历史实现记录；具体状态按原文核实'
    return '原编写约定；其中列出的计划交付不等于均已提供'

nav = f'''# 功能医学 Agent 资料导航

当前工作阶段是完善方案。这一目录是完整项目的部分资料；本次整理只归类已提供文件，不推定整个项目的完成情况。

## 先看这些

1. {doc('项目总控清单 V1.2', '功能医学健康管理Agent_项目总控清单_V1.2.docx')}，配套 {doc('项目总控台账 V1.2', '功能医学健康管理Agent_项目总控台账_V1.2.xlsx')}。这是当前已提供的最新阅读入口，仍为未冻结版本。
2. {doc('CR-032 对象归属候选提案', 'CR-FACT01-032_核心对象唯一归属与投影引用边界裁决提案_V1.1候选修订版.docx')}，配套复核报告与矩阵放在 {link('CR-032 资料组', '02_架构与跨模块契约/02_CR032_对象归属')}。
3. {doc('CR-033 身份字段候选提案', 'CR-M01-033_身份字段规范映射与可信上下文裁决提案_V1.0候选版.docx')}，配套复核报告与矩阵放在 {link('CR-033 资料组', '02_架构与跨模块契约/03_CR033_身份字段')}。
4. 需要逐一找文件时，打开 {link('完整文件索引', '00_文件管理/01_文件索引.md')}；需要找整理前的位置时，打开 {link('原路径与新路径对照', '00_文件管理/原路径与新路径对照.csv')}。

## 目录用途

| 目录 | 内容 |
| --- | --- |
| {link('01 项目总控', '01_项目总控')} | V1.2 总控入口、V1.1 历史版本、开发交接参考 |
| {link('02 架构与跨模块契约', '02_架构与跨模块契约')} | P0 架构候选、CR-032、CR-033 |
| {link('03 模块方案', '03_模块方案')} | M00、M01、M02、M04；Word 与 Excel 配套保留，成套任务包不拆散 |
| {link('04 方案编写工作区', '04_方案编写工作区')} | 原编写约定及后续方案编写位置 |
| {link('05 新资料收件箱', '05_新资料收件箱')} | 后续新增文件先放这里，保留原文件名和版本 |
| {link('90 来源资料包', '90_来源资料包')} | 20261031 原资料包整体保留，内部目录不变 |
| {link('99 审阅缓存', '99_审阅缓存')} | 文本提取、临时脚本、历史审阅缓存，与正式方案分开 |
| {link('00 文件管理', '00_文件管理')} | 文件索引、迁移清单、完整性校验与撤销脚本 |

## 按模块查找

- {link('M00 工程底座', '03_模块方案/M00_工程底座')}：总体审查、DEV03 验收任务包、DEV04 可靠事件包、DEV05/06 配套文件。
- {link('M01 身份与授权', '03_模块方案/M01_身份与授权')}：总体审查与 AUTH01–04；跨模块身份裁决另见 CR-033。
- {link('M02 健康事实与 HFG', '03_模块方案/M02_健康事实与HFG')}：已提供的 V1.1 总纲及审查、HFG 基础规格、V1.0 历史稿。总控引用的 FACT01 V1.3 与第三轮复审原件未随本批提供。
- {link('M04 动态决策与领域能力', '03_模块方案/M04_动态决策与领域能力')}：DomainCapabilityContract 与 M04 跨领域规格。文档只存一份，同时作为跨模块契约参考。
- F01、旧版 M04、虚拟用户资料及候选接口保留在 {link('原来源资料包', '90_来源资料包/Agent项目_当前工作资料包_20261031')}，通过完整索引直接定位。

## 架构与流程参考

{doc('V1.3.1 总体设计参考基线', '个性化精准营养管理Agent平台_统一总体设计基线_V1.3.1_全人群接入与强制专业审核修订版.docx')} 和 {doc('V1.0.1 业务流程参考', '个性化精准营养管理Agent平台_全平台业务流程与跨模块协同设计_V1.0.1_一致性修订版.docx')} 仍保存在来源包中。

“来源资料包”表示文件出处，不能理解为内容全部过时。总控最新、版本号较大、存放在某个目录，都不代表已批准、已冻结或已运行通过。原文件中的审批和验收状态保持不变。

## 后续放文件的方法

新资料先放入“05 新资料收件箱”。同一事项的正文、台账、矩阵和附件一起保留；新增版本保留版本号，不覆盖旧版。后续归组时同步更新索引。当前索引对应本次整理，新增文件尚未登记时以收件箱为准。

本次移动保留全部原文件名及文件内容；已发现的方案正文问题留待后续修订。{link('整理说明、校验与撤销方法', '00_文件管理/02_整理说明与校验.md')} 记录了详细结果。
'''

write('05_新资料收件箱/放新文件到这里.md', '''# 新资料收件箱

后续新增的方案、审查、台账和附件可以先放这里。保留原文件名和版本号，配套文件一起放入；不要覆盖已有版本。归类后再更新总索引。本目录中的文件尚不代表已纳入当前方案或已批准。
''')

write('00_先看这里.md', nav)

index_path = '00_文件管理/01_文件索引.md'
lines = ['# 已提供资料文件索引', '', '范围仅限本次工作区资料。所有链接指向整理后位置；文件内容、版本及审批状态未因整理而改变。原始文件总数 192，其中审阅缓存 84 份单独存放。本页列出其余 108 份资料；完整迁移清单包含全部 192 份。', '', '此索引为本次整理快照，后续新增资料先放新资料收件箱，再登记归组。', '']
for group in ['01_项目总控', '02_架构与跨模块契约', '03_模块方案', '04_方案编写工作区', '90_来源资料包']:
    rows = sorted([r for r in records if r['new_relative_path'].startswith(group + '/')], key=lambda r: r['new_relative_path'])
    lines += [f'## {group}（{len(rows)} 份）', '', '| 文件 | 位置 | 使用说明 |', '| --- | --- | --- |']
    for record in rows:
        name = Path(record['new_path']).name
        location = str(Path(record['new_relative_path']).parent).replace('\\', '/')
        lines.append(f'| {link(name, record["new_relative_path"], index_path)} | {location} | {note(record)} |')
    lines.append('')
lines += ['## 审阅缓存', '', f'{link("历史审阅缓存", "99_审阅缓存", index_path)} 保留 84 份原文件；缓存中旧 SOURCE 路径按迁移对照表定位，不作为当前版本的直接证据。', '', f'{link("完整迁移对照 CSV", "00_文件管理/原路径与新路径对照.csv", index_path)} 包含所有原始文件的原路径、新路径、大小与 SHA256。']
write(index_path, '\n'.join(lines))

with (MANAGEMENT / '文件索引.csv').open('x', encoding='utf-8-sig', newline='') as handle:
    fields = ['文件名', '分类', '当前相对路径', '使用说明', '原相对路径', '字节数', 'SHA256']
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    for record in sorted(records, key=lambda r: r['new_relative_path']):
        writer.writerow(dict(zip(fields, [Path(record['new_path']).name, record['new_relative_path'].split('/')[0], record['new_relative_path'], note(record), record['old_relative_path'], record['size_bytes'], record['sha256']])))

write('99_审阅缓存/缓存使用说明.md', '''# 审阅缓存使用说明

本目录保存原 review_work 与 .review_architecture，完整保留此前的提取文本、清单和临时脚本。它们不作为正式方案原件。

旧缓存中的 SOURCE 及 manifest 保留整理前路径；请通过 00_文件管理/原路径与新路径对照.csv 找到当前原件。旧 extract_sources.py、extract_current_review.py 以及子目录临时提取脚本使用整理前目录，只作历史记录，不直接运行。

若需重新提取，使用本目录新增的“提取文档.py”。该入口按新目录定位，working 只读项目总控、跨模块契约和模块方案，sources 只读原来源资料包；输出到“重新提取”中，不覆盖历史缓存。运行时使用工作区依赖提供的 Python。
''')

write('00_文件管理/02_整理说明与校验.md', '''# 文件整理说明

整理日期按用户时区为 2026-11-01。本次只整理当前工作区提供的部分项目资料。

## 整理结果

- 完成 41 次移动：35 份根目录文件归组，6 个原目录整体移动。
- 192 份原文件、6,576,428 字节全部保留。移动后逐项核对大小与 SHA256，缺失和内容变化均为 0。
- 原 Word、Excel、ZIP、JSON、YAML、Markdown、脚本和缓存的文件名、内容均未改写，没有删除重复原件。
- Office 共 61 份。只读检查未发现外部关系链接；成套工程包、来源包和包内相对结构完整保留。
- 总控 V1.2 为当前已提供的最新阅读入口；V1.1 总控和 M02 V1.0 放入对应历史版本目录。目录归类不改变候选、批准、冻结或验收状态。
- 来源资料包中的 V1.3.1 参考基线继续可查。总控引用但本批未提供的 FACT01 V1.3 等文件未被判定为整个项目缺失。

## 记录

“整理前清单与移动计划.json”保存逐文件大小、SHA256、原位置和新位置；“已完成移动记录.json”保存 41 条移动记录；“原件完整性校验.json”保存移动后的核验结果。

“原路径与新路径对照.csv”用于按旧引用找原件。“文件索引.csv”和“01_文件索引.md”用于按新分类查找资料。导航链接另有检查结果。

旧提取脚本和历史缓存保留原样，旧绝对路径不会自动改变。新增“99_审阅缓存/提取文档.py”适配新目录，并将后续提取与历史记录分开。

## 撤销

在确需恢复整理前布局时，从工作区根目录运行：

```powershell
& '.\\00_文件管理\\撤销本次整理.ps1' -Apply
```

不带 -Apply 只做检查。脚本逐项核对当前文件的大小和 SHA256，并检查原位置没有同名文件；有冲突就停止，不覆盖。撤销只恢复原文件位置，不删除本次新增的导航、记录、空目录或后续新增文件。

“organize-files.ps1”保存本次整理过程，仅用于审计，不应在整理后的目录重复执行。
''')

link_errors = []
link_count = 0
for path in generated:
    if path.suffix != '.md':
        continue
    for raw in re.findall(r'\[[^\]]*\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
        if '://' in raw or raw.startswith('#'):
            continue
        resolved = (path.parent / unquote(raw.split('#', 1)[0])).resolve()
        link_count += 1
        if not resolved.exists():
            link_errors.append({'page': str(path), 'link': raw})
report = {'status': 'PASS' if not link_errors else 'FAIL', 'checked_links': link_count, 'missing_targets': link_errors, 'generated_markdown': [str(p.relative_to(ROOT)) for p in generated]}
(MANAGEMENT / '导航链接检查.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
if link_errors:
    raise RuntimeError(link_errors)
print(json.dumps(report, ensure_ascii=False))
