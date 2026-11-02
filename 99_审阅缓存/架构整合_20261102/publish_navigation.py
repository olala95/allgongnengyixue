from pathlib import Path
from urllib.parse import quote,unquote
import json,csv,hashlib,re,shutil
ROOT=Path(__file__).resolve().parents[2]
W=Path(__file__).resolve().parent
OUT=ROOT/'04_方案编写工作区/20261102_架构整合修订'
outputs=sorted(OUT.glob('*.docx'))+sorted(OUT.glob('*.xlsx'))
def link(p,label=None,base=ROOT):
    import os
    return f'[{label or p.name}]({quote(Path(os.path.relpath(p,base)).as_posix(),safe="/._-")})'
rows=[f'| {link(p,base=OUT)} | '+('保留全部原测试ID；修正门禁与CR引用；NOT_RUN' if p.suffix=='.xlsx' else '整合修订候选；未审批、未冻结')+' |' for p in outputs]
readme='''# 本轮架构整合修订

本轮在既有候选上修正已确认的文档不一致，保留原稿、原CR审批状态和测试未执行状态。这里是2026年11月2日新增修订的统一阅读入口。

## 修订文件

| 文件 | 状态 |
| --- | --- |
'''+ '\n'.join(rows)+'''

## 已完成的定点修订

1. 核心架构及配套矩阵中CORE-SIM-017统一指向M04-GATE-01身份授权检查。
2. 所有正式个性化T1计划专业审核均写为必需条件；没有匹配审核人或当前版本批准时不激活。
3. 双侧架构第8.1节按工作项状态表达，专业批准、退回修改、拒绝和转介由版本化审核决定表达，与第18.3节对齐。
4. 对象归属与投影/快照议题关联CR-FACT01-032；身份与可信上下文议题关联CR-M01-033。来源问题ID保留映射，不自动关闭或批准CR。
5. M04恢复时的TaskPlanVersion与M11正式PlanVersion明确分开；总控将设计完善和开发后的运行验证分开记录。

## 本轮资料与后续核对

| 范围 | 本批可见依据 | 下一步核对或补齐 |
| --- | --- | --- |
| M03长期记忆 | 核心架构第8节、附录E/F、记忆字段和生命周期、PHUM研究模型引用 | 先引入已有独立细规与PHUM源文档；再核对准入、字段来源、有效期、冲突、更正、撤权、删除、重建、检索及M02/M04边界 |
| M17验证与专业治理 | 核心架构第10节与附录G/H；双侧架构第7/8/18.3节 | 先核对已有细规；再补工作项与决定的独立契约、资质/范围/COI、版本签名、修改重验、无人接单和超时恢复 |
| 机构服务过程 | 双侧架构InstitutionServiceEngagement候选 | 明确是否需要独立业务对象及唯一Owner；当前不将F03当作模块 |
| 身份/授权 | CR-033已有候选及双侧授权链 | 补本人、代理、服务、匿名路径的条件字段和提交时重验；不由本轮替代CR审批 |

本批未提供某独立细规，仅记录为待核对，不表示完整项目缺失。现有测试目录映射、跨领域能力、Snapshot命名及未决Owner仍需后续审议；本轮不是全平台冻结审查。

## 版本和验证记录

来源12份文件仍在新资料收件箱，原总控V1.2及台账保留原样。V1.2台账是上一轮快照，本轮新增项以V1.3总控与本入口为准，后续统一台账时保留源ID。

本轮核对了修订文本、矩阵单元格差异、源文件哈希及Word/Excel本地预览。只进行了文档核对，没有执行Agent、数据库、业务测试，也没有代替专业或架构Owner签核。
'''
(OUT/'README_本轮修订与阅读顺序.md').write_text(readme,encoding='utf-8')

nav=ROOT/'00_先看这里.md'
backup=W/'导航更新前.md'
if not backup.exists():shutil.copy2(nav,backup)
text=nav.read_text(encoding='utf-8')
section='## 2026年11月2日架构整合修订\n\n'+link(OUT/'README_本轮修订与阅读顺序.md','本轮统一入口')+' 汇总核心架构V1.0.2、双侧架构V1.1.1、配套追溯矩阵及总控V1.3整合候选。原稿保留，所有候选与审批状态保持原样。旧V1.2总控及台账作为前一轮快照。\n\n'
if section not in text:text=text.replace('## 先看这些',section+'## 前一轮总控及基础资料',1)
text=text.replace('这是当前已提供的最新阅读入口，仍为未冻结版本。','这是前一轮阅读入口及台账快照；本轮增量见上方整合入口。')
nav.write_text(text,encoding='utf-8')

index=ROOT/'00_文件管理/01_文件索引.md'
text=index.read_text(encoding='utf-8')
if '## 20261102新增与整合修订' not in text:
    addition='\n## 20261102新增与整合修订\n\n本节为增量；前文192份原件清单与移动校验记录保持为首次整理快照。\n\n'
    for p in outputs+[OUT/'README_本轮修订与阅读顺序.md']+sorted((ROOT/'05_新资料收件箱').glob('*.docx'))+sorted((ROOT/'05_新资料收件箱').glob('*.xlsx')):
        addition+='- '+link(p,base=index.parent)+'\n'
    text+=addition
index.write_text(text,encoding='utf-8')

csv_path=ROOT/'00_文件管理/文件索引.csv'
with csv_path.open(encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f); fields=reader.fieldnames; records=list(reader)
known={x['当前相对路径'] for x in records}
for p in outputs+sorted((ROOT/'05_新资料收件箱').glob('*.docx'))+sorted((ROOT/'05_新资料收件箱').glob('*.xlsx')):
    relative=p.relative_to(ROOT).as_posix()
    if relative in known:continue
    records.append(dict(zip(fields,[p.name,relative.split('/')[0],relative,'20261102新增来源候选或整合候选；不表示已批准/运行通过',relative,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest()])))
with csv_path.open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(records)

errors=[];checked=0
for p in [nav,index,OUT/'README_本轮修订与阅读顺序.md']:
    for url in re.findall(r'\[[^\]]*\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
        checked+=1
        if not (p.parent/unquote(url)).resolve().exists():errors.append({'page':str(p),'url':url})
assert not errors,errors
qa=json.loads((W/'qa_result.json').read_text(encoding='utf-8'))
qa.update({'visual_review':'已人工检查49页Word预览及修订前后矩阵区域','navigation_links_checked':checked,'outputs':[str(p) for p in outputs],'runtime_tests':'NOT_RUN'})
(W/'qa_result.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'outputs':len(outputs),'index_records':len(records),'links_checked':checked,'missing_links':errors},ensure_ascii=False))
