"""Surgical Markdown clauses and synchronized DOCX, using existing styles."""
from pathlib import Path
import json,re,hashlib,shutil
B=Path(__file__).resolve().parent
S=B.parents[1]/'00_权威合同_SingleSource'
C=B/'deep_patches_审阅缓存'
TOTAL='01_项目总控与唯一架构基线裁决清单_V1.4候选版'
M02='02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版'
OLD04='03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.1候选版'
M04=OLD04.replace('V1.1','V1.2')

TELEMETRY='''### 2.1 高频穿戴流与离散事实分层

CGM 每5分钟一条及手环高频心率、HRV 原始点，只能批量追加到 fm_v14.m02_timeseries_telemetry；禁止逐点写入 m02_health_facts、获取 HFG fact head 锁或产生逐点 Outbox。M02 拥有时序数据，专用 telemetry_ingest 角色只有时序追加权限；M07 只读获准窗口，没有事实写权限。批次包含 tenant、subject、device_stream_ref、batch_ref、metric_code、measured_at、received_at、value、unit、quality_flag 和 source_ref，唯一键为主体、设备流、指标和测量时点。同键异值报冲突；不得使用 ON CONFLICT DO UPDATE 静默改写原始点。

仅 M07 已发布定时或窗口算子提炼日级／事件级 CGM_TIR_24H、POSTPRANDIAL_AUC、HRV_NOCTURNAL_RMSSD 或 CRITICAL_TELEMETRY_EVENT，再向 HFG 提交 DERIVED_VALUE。聚合提案绑定窗口左闭右开、原始批次及输入 manifest hash、算法、单位、有效点／期望点数、M08 规则及计算回执。缺失段、覆盖率、设备校准、时区、餐时与夜间定义均从发布策略读取；缺值不得当零，AUC 不得跨未获准间断外推，RMSSD 需真实连续 RR 间期而非对 HRV 汇总值再运算。

危急事件由 M07 短窗口确定性规则优先提炼并立即转 M08，不等次日日汇总；没有批准阈值时 HOLD／WAIT_RULE。原始流本身不发布事实事件，只有获 HFG 接受的摘要或危急事件才进入事实、审计与 Outbox 同事务链。TTL、压缩或分区保留期另经数据政策批准，不在本轮猜定天数。

'''
PANEL='''### 4.1 复合面板与方法参考区间

| 字段 | 类型与语义 | 约束 |
| --- | --- | --- |
| panel_group_ref | 同主体复合面板或动态曲线组引用 | 绑定四点唾液皮质醇、OGTT 胰岛素曲线、SIBO 呼气曲线、同批肠道菌群子项；复合外键防跨主体串组 |
| assay_method_code | 受控方法编码，如 LC-MS/MS、ECLIA | 方法、标本、单位和适用人群不同不得直接比较 |
| lab_ref_low 与 lab_ref_high | 实验室报告参考下上界，可单侧为空 | 规范化到事实相同单位；保留报告原界和方法来源 |
| functional_opt_low 与 functional_opt_high | 已发布功能目标区间下上界，可为空 | 独立于实验室区间，不据此自动标为危急 |
| abnormal_flag | NORMAL / LOW / HIGH / CRITICAL_LOW / CRITICAL_HIGH / POSITIVE | 可为空表示未判定；源报告标记或 M08 规则回执决定，非 LLM 生成 |
| structured_payload_json | 版本化对象载荷 | 保存基因型 CT、半定量分级或复合给药方案；药物结构保留成分、剂量、单位、频次及来源，不构成处方授权 |
| physiological_context | 周期相位、周期天、空腹状态与时长、标本和采样协议 | 未知明确 UNKNOWN，不从性别或上传时点推断 |

同一 panel_group_ref 记录受控报告与协议，子项仍保留各自采样时间、相对餐后／晨起分钟、样本序号及精确事实版本；这些子项字段通过 payload_schema_ref 注册到 structured_payload_json。panel 分组不等于把所有时间点合成一个数值，不同报告批次不得自动串组。区间低于上界或等于上界均合法，下界大于上界拒绝；区间必须有单位和 assay。非数值基因型的 normalized_value 为空，missing_reason=NOT_APPLICABLE；不能把 CT、阳性或分级硬转成数值。payload 只承载原始结构化信息，AI 假设仍只归 M04。

'''
RCV='''变化比例只作为描述性中间量保留，不能独自判断生理显著性。M07 LongitudinalChangeRequest 必须携 physiological_context、同单位及同 assay 的可比性回执、个人滑动基线窗口和精确输入版本。周期相位卵泡期／黄体期、空腹状态、标本或采样协议不可比时返回 NOT_COMPARABLE；缺失不能当“相同”。

Rolling Baseline Mean／SD 仅从窗口内、当前采样之前、无冲突且符合发布策略的个人观察计算。SD 使用样本标准差，最少点数与窗口长度由政策提供；当前结果不得混入自己的基线，重复版本不得重复计数，疾病急性期／干预期是否排除由规则明确。资料不足返回 WAIT_INPUT，不借人群均值伪装个人基线。

RCV 使用实验室分析变异 CV_A 与个体内生物变异 CV_I，连同来源、方法／人群适用性、置信水平 z 和模型发布版本。系数统一为比例单位。对已批准的对称高斯模型，先求 CV_A 与 CV_I 平方和，乘2后开平方，再乘政策 z 得 RCV 比例；将两次测量的变化比例绝对值与此值作严格大于比较。右偏分布需要对数非对称 RCV 的专用适配器，本轮不静默套用对称式。

计算回执同时保留描述变化比例、基线均值／SD、RCV 和 statistically_significant；统计上超出变异不等于诊断、临床获益或治疗因果。CV_A、CV_I、适用策略缺失返回 WAIT_RULE，旧值为零／非正或不可比返回原因码及空显著性。M08 负责临床意义及动作门禁，M17 独立验证。'''
DAY1='''### 11.1 首日渐进式确定性分级交付

增设 TIER_2B_USER_CONFIRMED_REPORT：报告须有 OCR、VLM 两份核对回执、原图哈希和用户确认的原图区域引用；两者不一致时待核验。历史慢病陈述仅精确到年／月，也可使用该来源级别，但 evidence_kind=CHRONIC_HISTORY_PERIOD，仅表示“用户确认的历史陈述”，不得伪装检验报告或已确诊诊断。保留 effective_period、YEAR／MONTH，日期与时间戳均为空，不补造某月1日。

在当前授权有效、来源／确认回执可核验、事实版本当前且无未决冲突、相应用途策略已发布，并由 M08 明确排除红旗与特殊人群绝对禁忌后，decision_eligible 可按 DELIVERY_GRADE_0_FOUNDATIONAL 放行所需计算，无需所有 Tier 2A 合作实验室报告到齐。历史时间精度只需满足本次基础动作，不以精确检验时点的 TTL 要求卡死所有服务；不得用粗日期通过依赖近期生化值的动作。

Grade 0 仅含 Phase-0 安全基础饮食、水合习惯、睡眠与生活方式过渡，不借此开放疾病治疗、限制性饮食、补充剂剂量、药物调整或依赖缺失化验的精细营养计算。水合与饮食也先排除适用禁忌，不默认“所有人均安全”。未知安全状态 HOLD；未获准动作 WAIT_INPUT／WAIT_RULE。Grade 1 标准方案仍满足其动作特定证据要求，Tier 2B 不得越级。

m02_candidate_eligible_facts 是授权过滤后的用途候选；通用 m02_decision_eligible_facts 排除 Tier 2B，防止旧下游误用。m02_grade0_candidate_facts 明示等级，仍须通过 DeliveryEligibilityRequest 的 M08／策略判定，视图可见不等于已放行。正式 Grade-0 个性化计划仍由 M11 保存同一 PlanVersion，M17 技术验证、主责专业签核、用户确认后激活；逐步收齐证据只创建新版，不能继承旧批准或提高来源等级。

'''
PLANNER='''### 7.1 InvestigationPlanner 检测建议与采样排期

当 m04_clinical_hypotheses 有多个待鉴别假设，或关键证据缺口尚未解决，M04 调用已注册 InvestigationPlanner 确定性工具生成 NextBestInvestigationOrder。它与最多3轮自然语言追问并行可用，不把检测建议当第4轮追问，也不通过建新任务重置预算；所有工具仍计入每节点3次及每轮6步上限。

建议单绑定 tenant、subject、task、假设ID、缺失证据、规则发布和 M08 回执；每项列 panel_code、对应 hypothesis_refs、推荐理由、assay_method_code、证据来源、采样要求与复查锚点。候选目录可覆盖肠道菌群、有机酸 OAT、LC-MS/MS 荷尔蒙、急性／慢性过敏及基础肝肾生化。目录存在不代表对所有人推荐；仅依据已批准适应证、检测效度、负担和可替代性规则选择。过敏类型、方法、用途须分开，不能把未经验证的食物敏感性面板自动当成诊断依据。

SamplingTimingRequirement 将要求结构化为 WAKE_WINDOW 晨起后分钟、CLOCK_WINDOW 本地时间与时区、CYCLE_DAYS 月经周期天数、FASTING 空腹小时，以及 SUPPLEMENT_WASHOUT 特定补充剂和洗脱天数。每项明确上下界、单位、实验室协议版本；洗脱必须有负责临床人员的 clearance_ref，不由系统建议自行停药或停用治疗。实际数值取所选 assay／实验室与个体适用的发布协议，模型不得填“常用数值”。

复查 repeat_after_weeks 可依据已发布干预规则选择4／8／12周，显式绑定 INTERVENTION_STARTED 或 LAST_SAMPLE 的实际版本引用。缺晨起、月经、末次采样或干预开始锚点时 NEEDS_ANCHOR，不捏造日历日期；锚点齐备并核验协议后才写 READY_TO_SCHEDULE 及精确时区时间窗，锚点改变需重新排期和复核。缺规则 WAIT_RULE，红旗 HOLD 并先转 M08。输出是待审核建议单，executable_lab_order=false；实际开单、收费、预约及对用户的医疗建议遵循专业范围及确认，不凭假设自动执行。

'''
ADHERENCE='''### 3.1 A01 与 M04 先诊断依从性阻力

完食率低、打卡中断或计划未执行只触发阻力识别，禁止直接据此按机械比例下调营养量或重算。A01 提供微卡片或最多1轮温和追问，由用户确认 AdherenceBarrierType；此轮仍计入已有最多3轮追问总预算，卡片不得绕过总预算。UNKNOWN、DECLINED、NO_RESPONSE 分开保存，不将缺打卡当作不配合。

| AdherenceBarrierType | 首要处理 | 可提出的下一步 |
| --- | --- | --- |
| PHYSIOLOGICAL_DISCOMFORT | 立即转 M08 ADR 排查并暂停受影响动作 | 按风险处理，不先用食材替换掩盖不良反应 |
| TASTE_OR_COOKING_FRICTION | 了解口味或备餐难点 | 简化一道菜或一个备餐步骤，生成偏好替换草案 |
| SOCIAL_DINING_OUT | 识别外食场景及可得食物 | 外食应急替换，先过过敏／器官／DSSI等 M08 门禁 |
| PSYCHOLOGICAL_STRESS_OVERLOAD | 非评判地回应压力，支持自主选择 | 用户选一个可做到的小步，减少任务负担，不用羞责或强迫提醒 |

动机访谈沟通先征求讨论意愿、反映困难、提供可选择的小目标，再确认用户愿意尝试哪一步；不宣称心理诊断或治疗。只有阻力确认、安全排查完成且用户接受调整方向后，才调用 M07／M09 生成必要的确定性重算草案。计划变更仍走同版本技术验证、专业签核、用户确认和 M11 激活；无法识别时保留原获准且不受影响部分或转人工。

'''
CACHE='''L1 输入预算改为两个独立槽位：Static Cached Prefix 上限2500 Tokens，包含系统指令、工具 Schema 与固定安全准则；Dynamic Active Suffix 上限2000 Tokens，包含 HL7 IPS 风格紧凑患者摘要及当前轮输入。总上界4500，取消旧的混合3000上限；不能把缓存命中后的“计费新增 Tokens”误当完整上下文预算。精简摘要只借鉴 IPS 的摘要组织，不宣称本轮已实现 FHIR IPS 互操作。

静态前缀保持内容及顺序稳定，按前缀 hash、模型／tokenizer、工具 Schema 和安全规则发布版本建立缓存身份；不含患者事实、身份或会话历史。供应商支持时使用 Prompt Caching；MISS／UNSUPPORTED 仍发送完整安全前缀，按相同双预算处理，不因没有命中而自动升档。计费、缓存最小长度、TTL、数据留存与命中率按实际供应商配置核验，本轮不承诺缓存节省或延迟。

动态摘要只取当前获准的必要问题、过敏／用药／特殊人群／红旗、关键事实版本与缺口、计划状态；其余历史按需检索，不无界累加。先确定性选择与当前任务相关的字段，再校验安全覆盖和最新授权／依赖。动态超2000先压缩非必需历史并重验；静态超2500或必需安全信息放不下时用确定性展示／异步处理，不截断安全准则凑配额。分别记录静态、动态、缓存命中和完整输入 Tokens，以验证老用户不再因无界历史被误降级。'''
REVIEW='''### 10.1 M17 SBAR 与一岗通审

M17 审核摘要用 SBARReviewCard 展示 Situation 现状、Background 背景、Assessment 评估和 Recommendation 建议，绑定同一 PlanVersion、依赖 hash、M08 回执与可展开证据引用。四段字段上限依次180／240／240／180字符，总正文不超过800字符；证据最多12条、阻断原因最多12条。优先显示风险、异常、资料缺口、建议变化与待签动作；不贴完整病史、重复指标、Prompt或思维链。字段超长应重新摘取，不截断禁忌或不确定性；全量证据仍可按权限查看。

常规范围内的方案由一名主责营养师或健康管理师签核，primary_role 是二选一，不要求二者都签，也不默认每例医师和药师会签。主责人员必须具备当前地区、领域与动作范围的有效资格。仅 M08 命中特殊人群、DSSI 或高危补充剂规则时，自动升级专项会签：特殊人群加执业医师；DSSI／高危补充剂加临床药师；叠加命中则合并去重。规则规定进一步专项要求时按其版本执行，HOLD／未知风险不因会签排队自动解除。

ReviewRoutingRequest 的标记只来自当前且绑定计划版本的 M08 回执；M17 生成具体 required_roles 并进入 ReviewWorkItem。技术验证者、规划者与专业签核者继续独立；一岗通审只减少常规专业岗位数量，不合并独立技术验证，也不改变 M11 的用户确认、版本、授权和安全守卫。主责签核不越过医师处方／诊断范围，变更内容或风险触发须重生成摘要与路由并重新签核。

'''
SOURCES='''## 七项补丁的研究依据与适用边界

以下来源截至2026年11月2日核对。研究提供设计启发；本项目2500／2000预算、Grade 0、三轮追问、具体字段、SBAR字数和单人签核路由均为本项目设计，不宣称来自研究验证或已达到其临床效果。

[AMIE 疾病管理原始研究](https://arxiv.org/abs/2503.06074)支持管理推理与诊疗对话的研究方向；检测选择与采样规则仍须本地专业发布。

[Google Personal Health Agent 原始研究](https://research.google/pubs/the-anatomy-of-a-personal-health-agent/)区分数据分析、健康知识与健康教练能力；本项目将阻力识别与小步调整写成受控流程。

[MedCache 原始研究](https://arxiv.org/abs/2608.29528)研究纵向临床智能体的时效记忆与效率，不构成本项目静态前缀预算的实测证据。

[HAO 原始研究](https://arxiv.org/abs/2509.06602)研究多模态肿瘤讨论摘要编排，不证明营养审核单人签核的临床效果。

[EFLM 生物变异研究资料](https://www.eflm.eu/upload/publications/1682-2021-ClinChemLabMed-Coskun-et-al.pdf)解释个体内变异与纵向变化判断；[连续实验室数据 RCV 研究](https://academic.oup.com/clinchem/article/68/4/595/6524576)讨论分析与个体内变异公式及其限制。本项目不填通用 CV 或临床阈值。

[AHRQ SBAR 工具](https://www.ahrq.gov/teamstepps-program/curriculum/communication/tools/sbar.html)定义现状、背景、评估、建议的结构化沟通框架；[HL7 IPS 官方规范](https://hl7.org/fhir/uv/ips/)仅作为紧凑患者摘要的组织参考。
'''

def swap(s,a,b):
    assert a in s,a[:70]
    return s.replace(a,b)

def revise():
    C.mkdir(exist_ok=True)
    before={}
    for stem in (TOTAL,M02,OLD04):
        for ext in ('.md','.docx'):
            p=B/(stem+ext);before[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
            dest=C/'before'/p.name;dest.parent.mkdir(exist_ok=True)
            if not dest.exists():shutil.copy2(p,dest)
    (C/'before_sha256.json').write_text(json.dumps(before,ensure_ascii=False,indent=2),encoding='utf-8')
    p=B/(M02+'.md');s=p.read_text(encoding='utf-8')
    s=swap(s,'## 3 稳定身份',TELEMETRY+'## 3 稳定身份')
    s=swap(s,'## 5 双时态',PANEL+'## 5 双时态')
    s=swap(s,'日期级来源使用effective_date及DATE精度，effective_time为空；','日期级来源使用effective_date及DATE精度，effective_time为空；年／月级历史来源使用effective_period及YEAR／MONTH精度，effective_date与effective_time均为空；')
    s=swap(s,'## 7 四级来源与独立核验轴','## 7 来源分级与独立核验轴')
    s=swap(s,'| TIER_2_LAB_REPORT_VERIFIED | 0.95 | 来源真实性已核验 不等于报告指标绝对正确 |','| TIER_2A_LAB_REPORT_VERIFIED | 0.95 | 已核验实验室来源，保留旧 TIER_2_LAB_REPORT_VERIFIED 为同义兼容值 |\n| TIER_2B_USER_CONFIRMED_REPORT | 0.80 | 双校验原图区域加用户确认，或年／月级慢病历史陈述；仅限 Grade 0 |')
    s=swap(s,'上述权重是本轮建议的排序常量，不是经临床标定的概率。Tier1需要professional_review_ref；Tier2需要SOURCE_AUTHENTICITY_CHECKED，OCR提取和用户确认均不满足这个条件。四级之外无法归类的候选先留在提案区待核验，不发明第五级或强制伪归类。','上述权重仅为候选检索排序常量，不是临床可信概率。Tier 1 需要 professional_review_ref；Tier 2A 需要 SOURCE_AUTHENTICITY_CHECKED，不能由 OCR 或用户确认升级。Tier 2B 的双校验和用户确认独立保存，不升级为 2A；历史陈述分支见第11.1节。未满足任何来源要求的提案留待核验。')
    s=swap(s,'变化率仅在单位可确定性换算、时间和方法可比、前值非零时计算为新值减旧值再除以前值绝对值。前值为0、不可比或缺值时返回NULL与原因码；趋势不证明治疗因果，不能由LLM算术填补。变化阈值和临床解释依赖M08已发布规则。',RCV)
    s=swap(s,'## 12 撤权',DAY1+'## 12 撤权')
    s+='\n'+SOURCES;p.write_text(s,encoding='utf-8')
    p=B/(M04+'.md');s=(B/(OLD04+'.md')).read_text(encoding='utf-8').replace('V1.1候选版','V1.2候选版')
    s=swap(s,'## 4 PEV显式状态图',ADHERENCE+'## 4 PEV显式状态图')
    s=swap(s,'## 8 持久化预算',PLANNER+'## 8 持久化预算')
    s=swap(s,'L1总Input Tokens上限3000，计入系统指令、工具Schema、历史、检索和用户输入，不能只数本轮文字。安全必需上下文放不下时降级为确定性状态展示、要求缩小范围或升异步路径，不裁掉安全条件凑Token。',CACHE)
    s=swap(s,'## 11 取消',REVIEW+'## 11 取消')
    s=s.replace('016验证3000Token和TTFT测量','016验证静态2500与动态2000分槽预算、缓存未命中及TTFT测量')
    s+='\n'+SOURCES;p.write_text(s,encoding='utf-8')
    p=B/(TOTAL+'.md');s=p.read_text(encoding='utf-8').replace('1.4.0-candidate.1','1.4.0-candidate.2').replace('M04 V1.1工程规格','M04 V1.2工程规格')
    s=swap(s,'| 用户本轮六项修改要求 |','| 用户前轮修改及本轮七项补丁 |')
    s=swap(s,'| HealthFact与不可变版本 |','| 高频原始时序流 | M02 专用批量追加入口 | m02_timeseries_telemetry；M07只读窗口聚合，不逐点HFG或Outbox |\n| 复合曲线面板组 | M02 经HFG治理 | m02_panel_groups；同主体panel_group_ref绑定子项 |\n| HealthFact与不可变版本 |')
    s=swap(s,'## 11 开发顺序', '''### 10.1 七项深层补丁裁决

本轮修订覆盖 M02 V1.2、M04 V1.2 和 SingleSource 1.4.0-candidate.2。M04 V1.1 为历史候选；本节与对应新条款替换旧 M07 简单变化率、旧 L1 混合3000上限及全岗位默认会签的解释。旧 M07／M17 模块中的通用描述须按《七项深层补丁_联动与验收.md》接入，不能拼接成两套生效规则。

| 补丁 | 本轮裁决 | 确定性验收边界 |
| --- | --- | --- |
| 1 高频流分层 | M02批量时序原始流，M07窗口摘要或危急事件后再经HFG | 原始点无fact head锁及逐点Outbox；危急异常及时转M08 |
| 2 面板与参考区间 | panel_group_ref、assay、实验室与功能区间、abnormal_flag、structured_payload_json为一等字段 | 同主体曲线分组；方法单位匹配；不把功能区间外推成危急 |
| 3 纵向显著性 | physiological_context、个人滑动均值／SD、CV_A与CV_I的RCV | 不可比／缺规则显式阻断；统计变化不等于诊断因果 |
| 4 首日交付 | 增Tier 2B，可在无红旗及绝对禁忌时放行Grade 0基础动作 | 无需等全部Tier 2A；仍检查授权、来源、用途及M17签核 |
| 5 检测规划 | InvestigationPlanner生成NextBestInvestigationOrder | 绑定假设、面板、精确协议和复查锚点；缺规则不得猜采样数值 |
| 6 依从性阻力 | A01／M04先卡片或一轮温和追问再小步调整 | 生理不适先M08 ADR；拒答／未知不机械重算 |
| 7 缓存与审核 | L1静态2500加动态2000；SBAR精炼摘要与主责单签 | 仅M08特殊人群／DSSI／高危补充剂命中升级专项会签 |

常规方案由一名具备适用资质的主责营养师或健康管理师签核；特殊人群升级执业医师，DSSI或高危补充剂升级临床药师，叠加触发合并专项要求。独立技术验证、当前授权、安全HOLD、同一PlanVersion及用户确认继续生效；单签不是自动激活。Grade 0 不开放疾病治疗、药物调整或依赖缺失检验的精细方案。具体规则、阈值、周期与专业范围仍须发布审批。

## 11 开发顺序''')
    s+='\n'+SOURCES;p.write_text(s,encoding='utf-8')
    for p in [B/'README_本轮修改清单与阅读顺序.md',S/'README_契约使用与隔离运行.md']:
        s=p.read_text(encoding='utf-8').replace('1.4.0-candidate.1','1.4.0-candidate.2').replace(OLD04,M04)
        s+='\n## 七项深层补丁修订入口\n\n2026年11月2日追加修订总控V1.4、M02 V1.2、M04 V1.2及SingleSource。最新变更和分层验证见[七项补丁联动与验收](../七项深层补丁_联动与验收.md)。M04 V1.1及历史manifest保留各自时点，不再作为当前M04入口。deep_patch_models.py只定义新增字段，由core_schemas.py统一导出JSON Schema；deep_patch_reference.py提供有界合成参考函数；deep_patch_extensions.fragment.sql为构建输入，唯一可执行DDL仍为core_contracts.sql。apply_deep_patches.py是一次性修订脚本，不在日常生成流程重复执行。\n'
        if p.parent==B:s=s.replace('../七项深层补丁_联动与验收.md','七项深层补丁_联动与验收.md')
        s=s.replace('本轮仿真设计未修改SingleSource。','本轮仿真设计的历史状态保留；七项补丁已更新SingleSource。')
        p.write_text(s,encoding='utf-8')


def renderable_docx(stem,template):
    from docx import Document
    from docx.shared import Pt,Cm,RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
    doc=Document(template)
    for child in list(doc._element.body):
        if child.tag!=qn('w:sectPr'):doc._element.body.remove(child)
    normal=doc.styles['Normal'];normal.font.name='Calibri';normal.font.size=Pt(11)
    normal._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体')
    normal.paragraph_format.space_after=Pt(6);normal.paragraph_format.line_spacing=1.12
    for name in ['Title','Heading 1','Heading 2']:
        style=doc.styles[name];style.font.color.rgb=RGBColor(0,0,0)
        style._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'黑体')
    doc.styles['Title'].font.size=Pt(22)
    doc.styles['Heading 1'].font.size=Pt(15);doc.styles['Heading 2'].font.size=Pt(12)
    lines=(B/(stem+'.md')).read_text(encoding='utf-8').splitlines();i=0
    def clean(t):return t.replace('`','').replace('**','')
    def add_text(p,t):
        # Render real hyperlinks with compact labels; don't print long URLs in prose.
        pos=0
        for match in re.finditer(r'\[([^]]+)\]\(([^)]+)\)',t):
            p.add_run(clean(t[pos:match.start()]))
            link=OxmlElement('w:hyperlink');rid=doc.part.relate_to(match[2],'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True)
            link.set(qn('r:id'),rid);run=OxmlElement('w:r');props=OxmlElement('w:rPr');color=OxmlElement('w:color');color.set(qn('w:val'),'245A81');props.append(color);run.append(props)
            text=OxmlElement('w:t');text.text=match[1];run.append(text);link.append(run);p._p.append(link);pos=match.end()
        p.add_run(clean(t[pos:]))
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].lstrip().startswith('|'):
                vals=[clean(x.strip()) for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?',x) for x in vals):rows.append(vals)
                i+=1
            table=doc.add_table(rows=1,cols=len(rows[0]));table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.autofit=False
            # Preserve comfortable page margins; wide field-name columns receive room.
            width=doc.sections[0].page_width-doc.sections[0].left_margin-doc.sections[0].right_margin
            weights={2:[0.34,0.66],3:[0.29,0.32,0.39],4:[0.10,0.23,0.27,0.40]}.get(len(rows[0]),[1/len(rows[0])]*len(rows[0]))
            for col,weight in zip(table.columns,weights):col.width=int(width*weight)
            for n,values in enumerate(rows):
                cells=table.rows[0].cells if n==0 else table.add_row().cells
                for cell,value,weight in zip(cells,values,weights):
                    cell.width=int(width*weight);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    add_text(cell.paragraphs[0],value)
                    for p in cell.paragraphs:
                        p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3);p.paragraph_format.line_spacing=1.05
                        if n==0:p.paragraph_format.keep_with_next=True
                        for run in p.runs:run.font.size=Pt(10)
                    pr=cell._tc.get_or_add_tcPr();borders=OxmlElement('w:tcBorders')
                    for edge in ('top','left','bottom','right'):
                        e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
                    pr.append(borders);shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'DDEAF3' if n==0 else ('F4F7F9' if n%2==0 else 'FFFFFF'));pr.append(shade)
                    margins=OxmlElement('w:tcMar')
                    for edge in ('top','bottom','left','right'):
                        e=OxmlElement('w:'+edge);e.set(qn('w:w'),'75');e.set(qn('w:type'),'dxa');margins.append(e)
                    pr.append(margins)
                trpr=table.rows[n]._tr.get_or_add_trPr()
                trpr.append(OxmlElement('w:cantSplit'))
                if n==0:trpr.append(OxmlElement('w:tblHeader'))
            doc.add_paragraph().paragraph_format.space_after=Pt(2)
            continue
        level=3 if line.startswith('### ') else (2 if line.startswith('## ') else (1 if line.startswith('# ') else 0))
        p=doc.add_paragraph(style={1:'Title',2:'Heading 1',3:'Heading 2'}.get(level,'Normal'))
        title=line.lstrip('# ').strip() if level else line
        if level==1:
            title=title.replace('M02健康事实双时态主库与假设物理分表工程规格','M02健康事实双时态主库\n与假设物理分表工程规格').replace('M04复杂度三级路由与核心自主运行PEV架构设计','M04复杂度三级路由\n与核心自主运行PEV架构设计')
        add_text(p,title)
        if level:p.paragraph_format.keep_with_next=True
        if level==1:
            ppr=p._p.get_or_add_pPr()
            for tag in ('w:pBdr','w:shd'):
                for x in list(ppr.findall(qn(tag))):ppr.remove(x)
        i+=1
    # Keep full source text for reviewable diffs. Render source style and page size.
    doc.core_properties.title=lines[0].lstrip('# ').strip()
    doc.core_properties.subject='七项深层补丁 20261102 候选修订'
    doc.save(B/(stem+'.docx'))

if __name__=='__main__':
    import sys
    if '--docx' in sys.argv:
        for stem,template in [(TOTAL,C/'before'/(TOTAL+'.docx')),(M02,C/'before'/(M02+'.docx')),(M04,B/(OLD04+'.docx'))]:
            renderable_docx(stem,template);print(stem+'.docx')
    else:revise()
