from pathlib import Path
from copy import deepcopy
import hashlib,json,runpy
from docx import Document
from docx.shared import RGBColor

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'05_新资料收件箱'
OUT=ROOT/'04_方案编写工作区/20261102_架构整合修订'
OUT.mkdir(parents=True,exist_ok=True)
WORK=Path(__file__).resolve().parent
changes=[]
sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in SRC.glob('*') if p.is_file()}
master=ROOT/'01_项目总控/功能医学健康管理Agent_项目总控清单_V1.2.docx'
sources[str(master.relative_to(ROOT))]=hashlib.sha256(master.read_bytes()).hexdigest()

def paras(doc):
    return list(doc.paragraphs)+[p for t in doc.tables for row in t.rows for c in row.cells for p in c.paragraphs]

def replace(doc,old,new,label,required=True):
    count=0
    for p in paras(doc):
        if old not in p.text: continue
        before=p.text
        # Preserve paragraph and run styling; redistribute only the edited text.
        text=before.replace(old,new)
        if p.runs:
            anchor=next((r for r in p.runs if r.text),p.runs[0])
            for r in p.runs:
                if r is not anchor:r.text=''
            anchor.text=text
        else:p.add_run(text)
        changes.append({'file':label,'before':before,'after':text})
        count+=1
    if required and not count:raise ValueError((label,old))
    return count

def append_note(doc,heading,text):
    doc.add_heading(heading,level=1)
    for line in text:doc.add_paragraph(line)

def save(doc,name):
    path=OUT/name
    doc.save(path)
    return path

core_name='功能医学健康管理Agent_核心自主运行架构与跨模块协作设计_V1.0.1严格审查修订候选版.docx'
d=Document(SRC/core_name)
replace(d,'V1.0.1 严格审查修订候选版','V1.0.2 整合修订候选版','核心架构')
replace(d,'A02建议动作但GATE-02授权DENY','A02建议动作但M04-GATE-01身份/主体/用途授权检查DENY','核心架构')
replace(d,'需要专业审核时，M17已匹配有效资质/人群/领域/动作范围/COI/容量；专业决定批准的是当前PlanVersion。','所有正式个性化T1计划均须专业审核。M17必须匹配有效资质、人群、领域、动作范围、COI和容量，专业决定必须批准当前PlanVersion；无匹配审核人或当前版本未获批准时不得激活。','核心架构')
replace(d,'必要时创建新PlanVersion。','必要时由M04创建新TaskPlanVersion；若正式健康计划内容改变，另由M11生成对应PlanVersion并重新验证、专业审核及用户确认。','核心架构')
replace(d,'DATA-003/CR裁决','CR-FACT01-032裁决（DATA-003保留为来源问题映射）','核心架构')
replace(d,'DATA-003裁决','CR-FACT01-032裁决（DATA-003为来源映射）','核心架构')
replace(d,'CORE-CR-01至12阻断项有明确批准或保守默认；Owner签核','REV-01至REV-12映射的既有CR/D/UCR有明确批准或保守默认；Owner签核','核心架构',required=False)
replace(d,'DATA-003；M04-CR-01；P0统一工程基线','CR-FACT01-032；DATA-003（来源映射）；M04-CR-01；P0统一工程基线','核心架构')
replace(d,'GoalVersion所有权与M11冲突待CR。','GoalVersion归属统一关联CR-FACT01-032候选裁决；审批状态仍OPEN，不新建平行议题。','核心架构')
append_note(d,'本轮整合与跨文件引用',[
    'V1.0.2以V1.0.1为直接修订底稿。修正CORE-SIM-017的身份授权门禁编号、将正式个性化T1专业审核写为必需条件，并明确TaskPlanVersion与M11 PlanVersion的边界。本轮只完成文档修订，不产生运行PASS或架构批准。',
    '对象归属、PersonProfile投影、FactSnapshot与任务上下文边界统一关联CR-FACT01-032 V1.1；Actor/Subject/Principal/Account/Session、可信字段来源及服务/代理路径统一关联CR-M01-033 V1.0。两项CR均保持候选和待批准状态；DATA-003等来源问题号保留映射，不另起重复裁决。',
    '专业机构协作参照《C端与专业机构端双侧架构设计》V1.1.1整合修订候选版。ReviewWorkItem管理工作流，ProfessionalReviewDecision保存版本化审核决定，M11独立管理计划激活。',
    '配套追溯矩阵使用V1.0.2。原M04、F01、PHUM和CORE测试编号全部保留；文档一致性修正不等于场景已执行。'
])
core_out=save(d,core_name.replace('V1.0.1严格审查修订','V1.0.2整合修订'))

dual_name='功能医学健康管理Agent_C端与专业机构端双侧架构设计_V1.1审查修订候选版.docx'
d=Document(SRC/dual_name)
replace(d,'V1.1 审查修订候选稿｜2026-11-01','V1.1.1 整合修订候选稿｜2026-11-02','双侧架构')
replace(d,'8.1 专业审核状态机','8.1 审核任务与审核决定分别建模','双侧架构')
# Align the earlier lifecycle table to the split already specified in section 18.3.
table=next(t for t in d.tables if t.rows[0].cells[0].text=='状态/转移')
table.rows[0].cells[0].text='审核工作项状态'
mapping={
'MODIFIED':('NEEDS_INFO','专业审核决定为MODIFIED_RETURN；候选改动生成新版本并重验','工作项保持NEEDS_INFO或ON_HOLD；修改意见由不可变ProfessionalReviewDecision记录'),
'APPROVED':('CLOSED（审核工作完成）','M17记录绑定当前版本的APPROVED决定后关闭本工作项','专业批准保存在ProfessionalReviewDecision；M11另行核验独立验证与用户确认，工作项关闭不激活计划'),
'REJECTED':('CLOSED（已记录拒绝决定）','记录版本化REJECTED决定后结束本工作项','保留受控理由；不得自动转换为其他行动'),
'REFERRED':('ON_HOLD（待转介回执）','记录REFERRED决定并发起受控转介','接收回执前不宣称完成；交接结束后由Owner关闭或取消工作项'),
'TIMEOUT/NO_CAPACITY':('ON_HOLD','超时或无人接单','等待、升级或转介；不得自动批准，超时/容量不足作为原因字段')}
for row in table.rows[1:]:
    key=row.cells[0].text
    if key in mapping:
        before=[c.text for c in row.cells]
        for cell,text in zip(row.cells,mapping[key]):
            first=cell.paragraphs[0]
            ppr=deepcopy(first._p.pPr)
            styled=next((r for r in first.runs if r.text),None)
            rpr=deepcopy(styled._r.rPr) if styled is not None else None
            cell.text=text
            if ppr is not None:
                existing=cell.paragraphs[0]._p.pPr
                if existing is not None:cell.paragraphs[0]._p.remove(existing)
                cell.paragraphs[0]._p.insert(0,ppr)
            if rpr is not None:cell.paragraphs[0].runs[0]._r.insert(0,rpr)
        changes.append({'file':'双侧架构','before':before,'after':list(mapping[key])})
replace(d,'审核任务、分派、接单、退回和结论','审核任务、分派、接单和补充资料状态；审核结论只引用独立ProfessionalReviewDecision','双侧架构')
replace(d,'与现有F01-F05流程对象的映射仍待裁决。','与现有F01-F05流程对象的映射仍待裁决；F03仅为流程号，不作为模块Owner。','双侧架构')
append_note(d,'本轮整合与跨文件引用',[
    'V1.1.1以V1.1为底稿，将第8.1节工作项状态与第18.3节分权结构对齐。APPROVED、MODIFIED_RETURN、REJECTED、REFERRED属于专业审核决定；排队、接单、待补资料、挂起、关闭属于工作项。两者通过决定引用及版本关联，不能靠同一status字段互相覆盖。',
    '对象归属和投影/快照边界统一引用CR-FACT01-032 V1.1；身份字段、可信上下文和服务/代理路径引用CR-M01-033 V1.0。机构服务过程的独立用途和唯一Owner仍待裁决，不默认归M17、M04或F03。',
    '专业审核前的验证、专业修改后的重验、用户确认与M11激活，参照核心自主运行架构V1.0.2。现有DUAL-AT编号和原验收状态保持不变；本轮未改写原双侧整改矩阵，后续验收继续保留其来源追溯。'
])
dual_out=save(d,dual_name.replace('V1.1审查修订','V1.1.1整合修订'))

d=Document(master)
replace(d,'项目总控清单 V1.2','项目总控清单 V1.3 整合候选版','项目总控')
replace(d,'版本日期：2026-11-01','版本日期：2026-11-02','项目总控')
replace(d,'CR-FACT01-032 V1.0 的源文件交叉复核已经完成，并形成 V1.1 候选修订稿。当前不是批准状态：下一步提交平台架构及相关模块 Owner 审议；签核前不得回写为正式生效决策。随后再完成 CR-033 字段级 Crosswalk。','CR-032 V1.1与CR-033 V1.0候选稿均已形成，当前应完成联合文档对齐并提交相关Owner审议。未获批准的内容保持OPEN；回写候选差异稿与正式基线发布分别记录。','项目总控')
replace(d,'CR-032 V1.1 经责任 Owner 审议并批准后，再形成 Subject/Actor/Principal/Account 的字段级 Crosswalk（CR-033）。如 CR-032 未获批准或需修改，先按 Owner 决策更新候选稿，不得假设通过。','CR-033字段级Crosswalk已有候选，继续完善本人、代理、服务和PUBLIC路径的条件字段，并与CR-032对象目录对齐。受未决项影响的内容保持候选；不受影响的规格草案和追溯整理可并行推进。','项目总控')
replace(d,'WAIT_FOR_1_4','WAIT_FOR_DESIGN_DECISIONS','项目总控')
replace(d,'完成 M00 PG16 / DEV04 Event / DEV06 Audit 前置门禁','编制M00事件/审计/恢复契约与后续运行验收计划','项目总控')
replace(d,'真实仓库只读盘点、PG16、迁移 head、事件/审计 CR 和 CI 证据齐全。','方案阶段明确契约、前置条件、执行方法和证据模板；PG16、迁移、CI等实际运行结果待后续开发验收阶段取得。','项目总控')
append_note(d,'13 本轮架构增量纳入与后续工作',[
    '本轮纳入收件箱中总体补齐、双侧协作和核心自主运行三组资料，共12份来源文件。原件保留在收件箱。新增整合候选为核心架构V1.0.2及其追溯矩阵、双侧架构V1.1.1；本清单V1.3只更新文档总控，不替代现行架构基线。',
    '已修正文档项：CORE-SIM-017门禁编号、正式个性化T1专业审核必需条件、审核工作项与审核决定的状态分离。已将新增对象与身份议题关联CR-032/033。文档修订完成不关闭源CR，不产生APPROVED或运行PASS。',
    '设计关闭与运行验收分开：设计问题在候选一致、责任人审议、文档回写复核后处理；实现与运行结果仍可保持NOT_RUN。不得要求先完成系统运行测试，才允许完善方案。',
    '本次可见M03/M17材料主要为总体章节、研究模型引用、角色/Port和验收设计；未随本批提供独立完整细规时登记为待核对，不据此判断全项目缺失。下一步先核对已有M03/M17细规及其版本，再补写入准入、记忆失效/删除、审核任务与决定、资格和修改重验等尚未展开的接口与状态。',
    'V1.2总控台账保留为上一轮快照。本轮新增文件与待办以本清单及整合目录README为增量入口；后续统一台账时保留原ID、原文和状态。'
])
master_out=save(d,'功能医学健康管理Agent_项目总控清单_V1.3整合候选版.docx')

(WORK/'word_changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
(WORK/'source_hashes.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2),encoding='utf-8')
(WORK/'deliverables.json').write_text(json.dumps([str(core_out),str(dual_out),str(master_out)],ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'word_outputs':[str(core_out),str(dual_out),str(master_out)],'changes':len(changes)},ensure_ascii=False))
