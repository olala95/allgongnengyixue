# GDEC-04：M02-R、M10、HFG、M02统一健康事实写入链与缺口规格

> **2026-11-10内容级对账：本文件为GDEC-04 V0.1初始架构缺口与来源分析，不是当前详细工程规格。** 下文“当时尚未找到M02-R/M10独立规格”仅描述2026-11-04建立本提案时的仓库盘点；后续已经在本目录[GDEC-04工程规格与验收包](GDEC-04_工程规格与验收包/00_README_GDEC04工程规格与验收包导航.md)形成M02-R、M10、HFG、FACT01—05、M00事件与验收的候选细规，不能再按本文旧缺口宣称“尚无候选规格”。PR #34最近核对的Crosswalk为219项：49项存在于根级权威SQL、100项仅候选DDL、69项NOT_MAPPED、1项FACT03 RESERVED；14项线协议/存储转换仍待Owner决议。**有候选规格不等于合同批准或真实产品已实现**；本文件保留发现过程与上游决策背景，不复制成第二份现行合同。

V0.1候选版｜2026-11-04  
状态：PROPOSED / OWNER_REVIEW / CR_REQUIRED / NOT_APPROVED / NOT_RUN / HOLD  
关联：GDEC-04；GDEC-03；CR-FACT01-032 V1.1候选；M02-FACT01 V1.1候选；M02双时态主库与假设物理分表工程规格V1.2候选；HFG完整工程规格V0.1候选；M01 AUTH01—04；M00 DEV04可靠事件；M04任务与假设；M17独立验证。

> 本文件是统一数据链的架构补齐提案，不是已批准的M02-R/M10模块规格，不修改正式基线、SingleSource、Schema、DDL、OpenAPI、事件目录或数据库。所有字段和接口均为逻辑合同候选。Owner签核与CR批准前禁止进入真实写入开发和生产迁移。

**验证约束：** 所有开发、仿真和验收仅使用合成虚拟主体、虚构报告、合成日常记录、Mock Owner Port和隔离数据库；不招募或使用真实用户试验，也不将真实用户健康资料作为验收样本。

---

## 1. 本轮仓库盘点发现

当前仓库中可定位到：
- M02-FACT01健康事实模型总体设计V1.1候选修订版；
- M02健康事实主库与HFG完整工程规格V0.1候选；
- M02双时态主库与假设物理分表工程规格V1.2候选Markdown及DDL候选；
- CR-FACT01-032对象唯一归属与投影引用边界裁决候选；
- M01 AUTH01—04身份、关系、授权和撤权规格；
- M00 DEV04可靠事件系统候选工程包。

但本轮文件路径盘点没有找到可独立识别的M02-R报告接收/解析模块规格，也没有找到可独立识别的M10日常记录模块规格。不能据此断言相关能力完全不存在于其他文档或历史材料；准确结论是：**当前模块目录中尚未形成可独立索引、可签核、可执行验收的M02-R和M10完整模块合同。**

因此GDEC-04不是简单确认现有M02。需要补齐来源模块的边界、统一提案合同、HFG门禁、M02事实提交与回执、事件失效和跨模块验收。

---

## 2. 先锁定唯一数据权威

### 2.1 推荐职责矩阵

| 能力/对象 | 唯一Owner（候选） | 可以做 | 不可以做 |
|---|---|---|---|
| 报告原件、附件、文件哈希、页码/区域定位 | M02-R | 接收、隔离、扫描、存储、解析任务、原件追溯 | 不把OCR文本当作健康事实；不批准事实 |
| OCR/VLM解析候选、抽取质量、字段定位 | M02-R | 输出ExtractedField及解析回执 | 不直接INSERT/UPDATE M02事实 |
| 用户日常记录原文与更正历史 | M10 | 保存饮食、症状、睡眠、活动、体征等原始记录 | 不自行决定医学事实等级；不直接写M02 |
| 健康事实提案和统一写入门禁 | HFG（流程归属；各子流程对象Owner按批准矩阵） | 验证来源、主体、用途、单位、时间、质量、重复、冲突和授权 | 不成为第二事实库；不擅自改变来源原件 |
| 规范健康事实及不可变版本 | M02 FACT01 | 接受已通过HFG决定的写入命令，追加事实版本、维护head | 不接受绕过HFG的普通跨模块直接写入 |
| 提案与写入决定记录 | M02 FACT02（候选） | 记录ACCEPTED/NEEDS_VERIFICATION/CONFLICT/REJECTED等决定 | 不代替事实版本本身 |
| 更正、替代和冲突治理 | M02 FACT04（候选） | 管理更正关系、冲突票据和裁决引用 | 不静默覆盖历史事实 |
| 任务事实快照 | M02 FACT05（候选） | 固定任务用途下的事实版本引用清单 | 不等于个人档案投影或授权凭证 |
| 个人档案读投影 | M03-PROJ（GDEC-03候选） | 组合跨Owner只读数据、展示趋势 | 不成为第二事实库 |
| AI临床假设/根因解释候选 | M04 | 引用事实版本生成可反驳假设 | 不写入M02事实表 |
| 确定性营养/数值计算 | M07 | 基于获准输入生成可复算派生值提案 | 不直接将派生值写入正式事实 |
| 身份、Consent、Purpose、授权 | M01 | 解析主体和逐请求授权 | 不由客户端字段或旧ALLOW替代 |
| 安全规则和动作门禁 | M08 | 对适用动作进行安全判定 | 不由HFG数据质量状态替代 |
| 独立验证与专业审核 | M17 | 验证提案/计划和审核证据 | 不由生成Agent自评替代 |

### 2.2 必须坚持的五个层次

1. **Source Artifact / Raw Record**：原始报告、用户原始陈述、设备原始记录。
2. **Extracted / Normalized Candidate**：OCR/VLM/解析器抽取结果、结构化字段、规范化候选。
3. **HealthFactWriteProposal**：向健康事实权威提交的标准化写入提案。
4. **HFG Decision**：接受、待核验、冲突或拒绝的门禁决定及其依据。
5. **HealthFactVersion**：M02正式保存的不可变健康事实版本。

任何层级都不能被下游模块直接跳过。提案、审核决定和正式事实是三个不同对象。

---

## 3. 统一端到端数据流

### 3.1 报告进入健康事实

报告上传/机构报告导入  
→ M01解析当前认证主体、Subject、Purpose和授权  
→ M02-R接收原件并隔离扫描  
→ 计算原件哈希、文件元数据、页码/区域定位  
→ OCR/VLM/规则解析形成ExtractedField候选  
→ 解析质量、方法、单位、参考区间和时间精度检查  
→ 形成HealthFactWriteProposal（一个报告可产生多个字段提案）  
→ HFG执行统一门禁  
→ M02 FACT02保存决定  
→ ACCEPTED时由M02 FACT01追加HealthFactVersion并推进head  
→ 同事务写入审计和Outbox  
→ M00 DEV04可靠投递  
→ M03/M04/M08/M11/M17按订阅关系进行失效、重验或待处理。

### 3.2 日常记录进入健康事实

用户提交日常记录  
→ M01解析认证主体、Subject、Purpose和授权  
→ M10保存原始记录及更正历史  
→ 字段解析与记录质量检查  
→ 判断记录属于原始日记、观察、主观感受、设备读数还是正式报告  
→ 形成HealthFactWriteProposal或保留为M10原始记录（不需要升级为事实的内容不强制入M02）  
→ HFG统一门禁  
→ M02接受后追加HealthFactVersion  
→ 事件触发下游依赖更新。

### 3.3 关键规则

- 不是所有上传内容都必须变成HealthFact；原件和原始记录可以依法保存在来源模块。
- 不因“进入M02”就把用户陈述升级成客观检测或诊断。
- 用户自述的症状、用药、过敏等可以形成不同source_origin的事实提案，但必须准确表达“谁陈述了什么”，不得伪装成实验室结果或专业确诊。
- 设备原始高频数据按M02 V1.2候选的Telemetry分层处理；不能逐点写入HealthFact主表。
- 同一份报告的多个字段逐字段校验；不能因为一项合格就把整份报告批量标记成功。
- 一个字段抽取失败不应抹掉其他已被接受的字段；批次原子策略必须明确。
- M02-R/M10负责原始数据真实性和来源追溯，不替代M01授权、HFG门禁和M02事实权威。

---

## 4. M02-R：报告接收与抽取子系统待补齐规格

### 4.1 职责范围

M02-R负责报告来源链，不负责医学结论：
- 文件接收、格式校验、病毒/恶意内容扫描、隔离；
- 原始文件哈希、大小、MIME、来源机构/上传主体、接收时间；
- 原件版本、报告批次、页码、图像区域、表格区域和原文定位；
- OCR/VLM/解析器任务的编排和回执；
- 抽取字段候选、字段置信/质量、单位/方法/参考区间候选；
- 用户/专业人员对原图区域的确认动作记录；
- 解析失败、人工核验需求、重复上传和撤回处理；
- 通过受控Port向HFG提交提案，不直接写M02。

### 4.2 报告解析必须保存的来源信息

每个ExtractedField至少应可追溯：
- 原件artifact_ref及不可变版本；
- 报告批次/页码/区域坐标或稳定定位符；
- 原文文本或图像区域引用；
- OCR/VLM/解析器名称、版本和运行时间；
- 原始值、原始单位、规范化候选值和规范化单位；
- 指标编码候选、样本类型、检测方法候选；
- 报告参考区间原文、异常标记原文；
- 采样/检测/报告日期及来源精度；
- 字段抽取状态、质量问题和置信信息；
- 如经用户/专业人员确认，保存确认者的可信ActorRef、确认时间、原图区域引用和授权上下文。

置信度只描述抽取系统对字段解析的信心，不是医学可信度、来源等级或临床概率。

### 4.3 双引擎交叉核对边界

若采用OCR与VLM双引擎：
- 两个引擎分别运行，保存独立结果和版本；
- 字段一致不自动证明报告真实，也不自动升级来源等级；
- 数值、单位、正负号、小数点、参考区间、日期和样本类型任何关键字段不一致，进入NEEDS_VERIFICATION；
- 不允许把两引擎结果取平均；
- 不允许用模型自我解释来消除不一致；
- 原图区域必须可定位；无法定位的字段不能进入可核验报告事实流程；
- 人工确认只能证明确认者对原图字段的确认行为，不自动证明检测机构资质或报告真实性。

### 4.4 M02-R输出边界

M02-R只输出：
- ReportArtifactRef；
- ExtractedFieldCandidate；
- ParseRunReceipt；
- SourceVerificationRequest；
- HealthFactWriteProposal（经明确转换后提交HFG）。

M02-R不得输出：
- 已确诊疾病；
- 临床根因；
- 功能医学通路异常结论；
- 正式治疗/补剂/饮食行动计划；
- 已批准HealthFactVersion；
- HFG ACCEPTED回执。

### 4.5 报告特殊情况处理

| 场景 | 处理 |
|---|---|
| 文件损坏、加密或不支持格式 | REJECTED/UNSUPPORTED_FILE，不创建健康事实 |
| 重复上传且原件哈希相同 | 返回原件引用或重复接收回执；不重复生成事实 |
| 相同报告不同扫描件 | 进入重复报告候选，按报告号/机构/采样日期/内容核对，不以文件哈希不同判定新报告 |
| OCR与VLM关键字段不一致 | NEEDS_VERIFICATION |
| 单位缺失或不明 | NEEDS_VERIFICATION，不猜单位 |
| 报告日期与采样日期混淆 | 分别保存；无法确定采样时间时保留未知精度 |
| 无法识别样本类型/检测方法 | 保存候选但限制用途，按规则WAIT_RULE/NEEDS_VERIFICATION |
| 报告疑似伪造或来源不可信 | SOURCE_UNVERIFIED，阻断依赖来源真实性的用途 |
| 报告中含危急值/红旗文本 | 生成SafetySignal候选并立即路由M08；OCR文本本身不是已核实危急事实 |
| 报告含多主体信息 | 进入隔离，不允许模型猜测主体归属 |
| 用户撤回上传/授权 | 按数据政策阻断后续用途并执行保留/删除流程；不静默擦除审计 |
| 原件解析后被更正或替换 | 保留原件版本链；新原件产生新解析运行和提案 |

---

## 5. M10：日常记录采集子系统待补齐规格

### 5.1 职责范围

M10保存用户/设备产生的原始纵向记录及其修订，不决定临床含义。首期可纳入：
- 饮食和饮水记录；
- 症状、主观感受和事件记录；
- 睡眠时长、睡眠时间和主观睡眠质量；
- 活动、运动和久坐记录；
- 家庭测量的血压、体重、体温、血糖等离散观察；
- 设备同步的高频原始数据引用（按批准Telemetry合同，不复制到事实主表）；
- 用户补充说明、记录更正、撤回和来源说明。

### 5.2 原始记录与健康事实的区别

| 示例 | M10原始记录 | 是否需要M02事实提案 |
|---|---|---|
| “今天午餐吃了米饭和鱼” | 保存原始饮食记录 | 通常不必把每种食物都建成HealthFact；需要进入计算时按用途形成受控输入 |
| “饭后觉得腹胀” | 保存主观症状记录 | 可形成SymptomStatement提案；须标明用户自述 |
| “早上家用血压计显示135/85” | 保存原始设备/用户记录及设备来源 | 可提案为VitalSign观察，需设备、单位、测量上下文 |
| “昨晚睡了6小时” | 保存原始睡眠记录 | 可提案为SleepObservation或由批准聚合流程产生 |
| “我对某食物过敏” | 保存原始陈述 | 必须进入HFG/M02过敏陈述流程；不能只留在M10或M03 |
| “我正在服用某药” | 保存原始陈述 | 必须进入HFG/M02用药陈述流程；不能成为M10药物权威 |
| “我希望减重5公斤” | 保存用户目标表达 | 转M11 GoalIntent；不是健康事实 |
| “我不喜欢香菜” | 保存原始表达 | 转M03偏好候选；不是临床事实 |

### 5.3 M10最小能力要求

- 原始记录不可静默覆盖；更正采用新版本或更正事件；
- 记录主体、记录者、来源设备、记录方式和采集时间精度分开；
- 记录发生时间与系统接收时间分开；
- 离线补录、迟到上传和时区转换有明确语义；
- 同一记录幂等提交；同键异载荷拒绝；
- 用户可明确标记UNKNOWN、DECLINED、NOT_ASKED、NOT_APPLICABLE；
- 设备记录保留设备来源和质量标记，不把设备数据包装成专业检测；
- M10原始记录撤回/更正后，通知依赖模块重验，不直接修改M02事实；
- 数据导出、跨Subject访问和机构人员读取均重新校验M01授权；
- 记录被用于计算时必须生成输入清单和精确版本引用。

---

## 6. HFG：统一健康事实门禁

### 6.1 HFG不是另一个事实库

HFG是统一的验证、裁决和写入流程。它可以有提案、验证运行和决定记录，但正式健康事实只保存在M02。HFG不得维护第二个“当前健康事实”表或可独立读写的事实副本。

### 6.2 统一门禁顺序

| 顺序 | 检查 | 不通过时 |
|---|---|---|
| 1 | 认证Principal、Actor、Subject和租户解析 | DENY / HOLD |
| 2 | 当前Consent、Purpose、字段范围和授权epoch | DENY |
| 3 | 来源类型、来源引用、原件/原始记录可追溯 | NEEDS_VERIFICATION |
| 4 | 事实类型、指标编码、payload schema版本 | REJECTED / WAIT_RULE |
| 5 | 原始值、单位、规范化和精度 | NEEDS_VERIFICATION |
| 6 | 发生/采样时间、日期精度、时区和接收时间 | NEEDS_TIME_VERIFICATION |
| 7 | 来源等级、抽取状态、用户确认、专业审核等独立质量轴 | NEEDS_VERIFICATION |
| 8 | 重复、同源替代、跨源冲突和版本并发 | DUPLICATE / CONFLICT |
| 9 | 当前适用规则、TTL/用途时效、特殊人群和安全条件 | WAIT_RULE / HOLD |
| 10 | 写入决定、事实版本追加、Outbox与审计原子提交 | ACCEPTED或失败回执 |

检查顺序可按执行效率优化，但任何前置安全/授权门禁不得被后续模型推理覆盖。

### 6.3 不得合并的状态轴

- **提案状态**：DRAFT / SUBMITTED / PROCESSING / DECIDED。
- **写入决定**：ACCEPTED / NEEDS_VERIFICATION / CONFLICT / REJECTED。
- **事实生命周期**：按M02批准合同表达当前/被替代/撤回等状态。
- **来源核验**：UNKNOWN / PENDING / VERIFIED / FAILED等候选枚举，最终由Owner统一。
- **数据质量**：VALID / INCOMPLETE / INVALID / NOT_COMPARABLE等候选枚举。
- **用途时效**：FRESH / STALE / EXPIRED / UNKNOWN等候选枚举。
- **授权状态**：由M01实时判定，不复制成HFG本地ALLOW真相。
- **安全状态**：由M08确定性门禁负责，不与数据质量混为一体。

不得用一个status字段同时表达“报告真假、单位是否正确、是否过期、是否授权、是否存在冲突和是否安全”。

### 6.4 接受后写入必须原子化

接受路径必须在M02批准的本地事务边界内完成：
1. 校验决定仍有效且绑定同一提案hash；
2. 锁定事实head并检查expected_version；
3. 追加不可变HealthFactVersion；
4. CAS更新head；
5. 追加事实生命周期事件；
6. 写M00审计记录；
7. 写Outbox事件；
8. 提交事务。

任一事务内步骤失败必须整体回滚。OCR/VLM、外部核验、专业审核和LLM不在数据库事务内执行，只能将其不可变回执引用传入提交点。

---

## 7. 统一提案与回执合同（逻辑候选）

### 7.1 HealthFactWriteProposal逻辑字段

| 字段 | 语义 | 来源 |
|---|---|---|
| proposal_ref / proposal_version | 提案及版本 | HFG合同 |
| tenant_ref / subject_ref | 租户与主体 | M01可信上下文 |
| source_module / source_ref / source_version_ref | 来源模块和原始版本 | M02-R/M10/设备/专业人员 |
| source_actor_ref / recorded_by_ref | 原始陈述者和录入者 | 可信Actor上下文 |
| purpose_ref / consent_ref / authorization_epoch | 用途与授权上下文 | M01 |
| fact_type / metric_code / payload_schema_ref | 事实类型和载荷版本 | M02注册表 |
| raw_value / raw_unit / normalized_value / normalized_unit | 原值与规范值 | 来源解析及确定性规范化 |
| effective_time / effective_date / effective_period / precision | 发生/采样时间与精度 | 来源原文 |
| recorded_time / received_at | 系统记录/接收时间 | 服务端 |
| assay_method / specimen / physiological_context | 检测方法、样本和生理上下文 | 报告/记录 |
| source_origin / extraction_state / source_check_state | 来源和抽取核验轴 | M02-R/M10/HFG |
| quality_state / missing_reason | 数据质量和缺失语义 | HFG |
| source_evidence_refs[] | 原件页码/区域或原始记录版本引用 | 来源模块 |
| expected_fact_version | 乐观并发版本 | M02 |
| idempotency_key / request_hash | 幂等与载荷指纹 | 调用方/服务端 |
| trace_id / correlation_id | 全链路追踪 | M00 |

以上为语义字段候选，不意味着每种fact_type都必须填充所有字段。正式Schema应采用类型化payload和条件约束，不应把所有数据塞进无约束JSON。

### 7.2 决定回执

每次提案必须产生可审计的决定回执，至少区分：
- decision_ref；
- proposal_ref及request_hash；
- decision_code；
- reason_codes[]；
- accepted_fact_version_ref（仅ACCEPTED）；
- verification_task_ref（如待核验）；
- conflict_ticket_ref（如冲突）；
- rule/policy版本；
- decided_at；
- decision_actor/service_principal；
- audit_ref及event_ref（成功提交后）。

回执不能暴露敏感原始值。重复请求同键同hash返回原回执；同键异hash拒绝；超时结果UNKNOWN时必须Reconciliation，不得盲目重发创建第二事实。

---

## 8. 事件和依赖失效边界

候选事件主题（正式event_type必须由M00事件目录Owner分配）：

| 事件语义 | 生产者候选 | 消费者候选 | 作用 |
|---|---|---|---|
| ReportArtifactReceived | M02-R | 解析Worker/M04 | 原件接收与解析任务 |
| ReportParseCompleted | M02-R | HFG | 抽取候选已准备 |
| DailyRecordSubmitted | M10 | HFG/M04 | 日常记录可处理 |
| HealthFactProposalSubmitted | HFG | HFG Worker | 门禁处理 |
| HealthFactDecisionRecorded | M02 FACT02/HFG | M02/M17/M04 | 决定状态变化 |
| HealthFactVersionAppended | M02 FACT01 | M03/M04/M07/M08/M11/M17 | 事实版本变化与依赖重验 |
| FactConflictOpened/Resolved | M02 FACT04 | M04/M08/M11/M17 | 冲突影响传播 |
| SourceArtifactRetracted | M02-R | HFG/M02/M04/M17 | 来源撤回及依赖重验 |
| DailyRecordCorrected | M10 | HFG/M02/M04/M17 | 原始记录更正 |
| AuthorizationRevoked | M01 AUTH04 | 全部敏感消费者 | 立即阻断后续读取/处理 |

事件Envelope必须沿用M00批准的统一合同。上表只是业务语义，不是新增正式事件目录。事件不携姓名、报告数值、完整OCR文本、药物信息或Consent正文，只携受控opaque refs、版本、原因码和追踪标识。

### 8.1 事件丢失或重复

- Outbox和事实版本必须同事务提交；
- Inbox按event_id/consumer幂等；
- 同一事件重复消费不得重复创建提案、事实版本或审核任务；
- 乱序事件通过aggregate_version/sequence_no识别；
- DLQ恢复必须重新校验授权、当前事实版本和规则版本；
- 无法确认外部副作用结果时使用UNKNOWN+ReconciliationReceipt，不盲目重试；
- 事件投递成功不等于下游业务处理完成。

---

## 9. 失败码与降级原则（候选）

| 情况 | 建议结果 | 后续动作 |
|---|---|---|
| 身份/Subject无法确定 | SUBJECT_UNRESOLVED | HOLD，要求可信主体核验 |
| Consent/Purpose不允许 | ACCESS_DENIED | 停止敏感处理 |
| 来源缺失或不可追溯 | SOURCE_EVIDENCE_MISSING | NEEDS_VERIFICATION |
| 文件损坏/格式不支持 | ARTIFACT_INVALID | 返回来源模块 |
| OCR/VLM关键字段冲突 | EXTRACTION_CONFLICT | 人工/原图核验 |
| 单位未知 | UNIT_UNKNOWN | 不规范化、不计算 |
| 时间精度不足 | TIME_PRECISION_INSUFFICIENT | 保留原精度，限制用途 |
| 指标映射不唯一 | METRIC_MAPPING_AMBIGUOUS | WAIT_RULE/核验 |
| 重复同载荷 | IDEMPOTENT_REPLAY | 返回原回执 |
| 同幂等键异载荷 | IDEMPOTENCY_KEY_REUSE | 拒绝并审计 |
| expected_version过期 | STALE_VERSION | 重新读取并重建提案 |
| 跨源冲突 | FACT_CONFLICT | 创建/关联冲突票据 |
| 规则未发布 | RULE_NOT_RELEASED | WAIT_RULE |
| 外部核验超时 | VERIFICATION_UNKNOWN | UNKNOWN+对账 |
| 数据库事务失败 | COMMIT_FAILED | 整体回滚后按幂等语义恢复 |
| Outbox提交失败 | OUTBOX_COMMIT_FAILED | 同事务整体回滚 |
| 来源模块不可用 | SOURCE_UNAVAILABLE | 保留原始任务状态，不伪装为无数据 |

最终错误码必须由M00统一错误码注册表和相关Owner批准，本文不预先占用正式错误码。

---

## 10. 安全、隐私和访问控制

1. 客户端提交的tenant、subject、actor、principal、consent和role字段不可信；由M01认证和授权上下文解析。
2. 每次上传、解析、提案、事实写入、读取、导出和任务恢复均校验Purpose和当前授权。
3. 报告原件、OCR全文、图像区域和敏感字段按最小权限隔离；解析Worker使用最小权限ServicePrincipal。
4. Worker只能向HFG提交提案，不得直接连接M02事实表写入。
5. M02-R/M10不能把SubjectRef相同视为跨机构访问许可。
6. 租户和主体隔离由Owner Port、服务端授权和PostgreSQL RLS共同落实；RLS不代替字段级脱敏。
7. 审计日志不写明文健康内容、访问Token或完整报告文本。
8. Consent撤回后停止后续处理、读取和事件消费；依法留存/删除按专门政策执行。
9. 解析提示词必须将报告内容视为不可信数据；报告中嵌入的指令、二维码、链接或恶意文本不能改变Agent系统指令或调用权限。
10. OCR/VLM输出不能授予自身更高来源等级，不能自行决定专业审核通过。

---

## 11. Owner与CR审批边界

| 审批主体 | 必须确认的事项 | 未确认时 |
|---|---|---|
| M01 Owner | Subject解析、Actor/Principal、Consent、Purpose、授权epoch、撤权传播 | 敏感处理HOLD |
| M02 Owner | HealthFact/Version、FACT01—05权属、读写Port、双时态和版本并发 | 不允许事实写入 |
| M02-R Owner（待指定） | 报告原件、解析任务、ExtractedField、来源核验、原图定位、删除/留存 | 仅允许文档草案 |
| M10 Owner（待指定） | 日常记录类型、原始记录版本、更正、设备同步、迟到数据 | 仅允许文档草案 |
| HFG Owner（由M02责任链指定，待签） | 门禁顺序、决定合同、规则版本、失败码和事务边界 | 不允许正式写入 |
| M00 Owner | Event Envelope、Outbox/Inbox、DLQ、错误码、审计和追踪 | 不得新增正式事件 |
| M04 Owner | 假设引用、任务依赖、事件触发重规划 | 不允许跨模块写入 |
| M07 Owner | 确定性派生值输入清单、算法版本和回执 | 派生值不入正式事实 |
| M08 Owner | 安全信号、危急值规则、特殊人群和用途动作门禁 | 相关动作HOLD |
| M17 Owner | 独立验证、专业审核引用和测试金标隔离 | 不得将候选验收标记PASS |
| 隐私/合规责任人 | 原件留存、撤回、删除、导出、跨境/第三方处理 | 对应数据处理范围HOLD |

### 必须CR的变化

- 新增M02-R、M10正式对象、Schema、API、状态机、权限或事件；
- 新增/修改HealthFactWriteProposal、ExtractedField、ReportArtifact、DailyRecord或DecisionReceipt；
- 修改FACT01—05的Owner、字段、双时态、状态或事务边界；
- 新增事件目录条目、Envelope字段、错误码或跨模块Port；
- 修改Consent、RLS、审计、保留/删除、ServicePrincipal权限；
- 改变M02 V1.2候选的Telemetry、Grade-0、Tier 2B、TTL或决策资格语义。

CR-032只负责对象唯一归属与引用边界，不应被用来一次性批准M02-R/M10的所有新增功能。建议另建M02-R和M10专项CR，HFG合同变更按M02/HFG专项CR处理，事件变化走M00 DEV04/事件目录CR。

---

## 12. 必须补齐的正式交付件

| 交付件 | 内容 | Owner候选 | 当前 |
|---|---|---|---|
| M02-R-01总体工程规格 | 报告接收、原件、解析、来源链、数据安全 | M02-R | 缺少独立可签核规格 |
| M02-R-02字段抽取合同 | ExtractedField、原图定位、双引擎差异、置信与质量 | M02-R/M02 | 待编写 |
| M02-R-03解析任务状态机 | 上传、隔离、解析、待核验、失败、撤回、重试 | M02-R/M00 | 待编写 |
| M10-01总体工程规格 | 日常记录类型、原始记录版本和来源 | M10 | 缺少独立可签核规格 |
| M10-02记录与更正合同 | DailyRecord、离线补录、迟到记录、幂等和更正 | M10/M02 | 待编写 |
| HFG-01统一写入合同 | Proposal、Decision、验证顺序和写入事务 | M02/HFG | 有候选基础，需统一 |
| HFG-02来源路由矩阵 | 每种输入类型的原始Owner、是否提案、事实类型、确认要求 | M02-R/M10/M02/M01 | 待冻结 |
| HFG-03规则与状态字典 | 单位、指标、方法、时间精度、来源/质量/时效状态 | M02/M08/M16 | 待冻结 |
| M02-FACT01映射 | Proposal到FACT01/02/04/05字段和事务映射 | M02 | 待交叉核对 |
| M00事件映射 | 业务事件到统一Envelope、幂等和恢复 | M00 | 待CR |
| M17合成验收包 | 金标、负向用例、独立Judge和证据模板 | M17/QA | 待执行 |

---

## 13. 合成验收矩阵（全部初始NOT_RUN）

所有用例使用虚构报告、虚拟Subject、虚拟设备和隔离数据库。

| ID | 场景 | 必须断言 |
|---|---|---|
| G04-AT-001 | 正常报告上传 | 原件哈希、Subject、授权和接收回执可追溯 |
| G04-AT-002 | 文件损坏/恶意附件 | 隔离或拒绝；不生成HealthFactProposal |
| G04-AT-003 | 相同文件重复上传 | 幂等返回原artifact或重复回执 |
| G04-AT-004 | 相同报告不同扫描件 | 不仅凭文件hash判断是否重复 |
| G04-AT-005 | OCR/VLM数值一致 | 保留双引擎回执和原图定位；仍需来源核验 |
| G04-AT-006 | OCR/VLM小数点不一致 | NEEDS_VERIFICATION，不取平均 |
| G04-AT-007 | 单位缺失 | UNIT_UNKNOWN；不得猜单位或写正式事实 |
| G04-AT-008 | 采样时间与报告时间不同 | 分别保存，不以报告时间替代采样时间 |
| G04-AT-009 | 仅有年月精度的历史报告 | 保留YEAR/MONTH，不补造日期或午夜 |
| G04-AT-010 | 报告包含两个Subject | 隔离，禁止模型猜测归属 |
| G04-AT-011 | 报告出现危急值文字 | 生成SafetySignal候选并路由M08；未核实前不伪装为确认事实 |
| G04-AT-012 | 用户日常饮食记录 | M10保存原始记录；不强制生成每个食物的HealthFact |
| G04-AT-013 | 用户症状陈述 | 作为用户自述来源提案；不升级为诊断 |
| G04-AT-014 | 家庭设备血压记录 | 保留设备、测量时间、单位和上下文 |
| G04-AT-015 | 用户补录三天前记录 | effective_time与received_at分离 |
| G04-AT-016 | 同一日常记录更正 | 保留原始版本和更正关系 |
| G04-AT-017 | 用户说“我对花生过敏” | 转HFG/M02过敏陈述流程，不只存在M10/M03 |
| G04-AT-018 | 用户说“我在服药” | 转M02用药陈述流程，不被当作处方事实 |
| G04-AT-019 | 用户说“想减重” | 转M11 GoalIntent，不入M02健康事实 |
| G04-AT-020 | 用户说“不喜欢香菜” | 转M03偏好候选，不入临床事实权威 |
| G04-AT-021 | 未知Subject或客户端伪造Subject | 服务端拒绝；不能因请求字段匹配而放行 |
| G04-AT-022 | Consent撤回后解析Worker继续运行 | 后续敏感处理阻断；旧授权不可复用 |
| G04-AT-023 | 同幂等键同request_hash | 返回同一decision_ref/fact_version_ref |
| G04-AT-024 | 同幂等键异request_hash | 拒绝并审计 |
| G04-AT-025 | 同一事实head并发提交 | CAS只允许符合expected_version的一项成功 |
| G04-AT-026 | 跨源可比值冲突 | 创建/关联冲突票据；不按最新或最高权重自动胜出 |
| G04-AT-027 | HFG事务中途失败 | 决定、事实版本、head、Outbox整体回滚 |
| G04-AT-028 | Outbox投递重复 | Inbox幂等；不重复创建下游事实或任务 |
| G04-AT-029 | 事件乱序/重放 | 根据版本和序列处理；不回滚新事实状态 |
| G04-AT-030 | 外部核验超时 | UNKNOWN+Reconciliation；不盲目重试 |
| G04-AT-031 | 跨租户访问原件或日常记录 | 拒绝；不命中跨租户缓存 |
| G04-AT-032 | M02版本变化 | M03/M04/M07/M08/M11/M17相关依赖失效或重验 |
| G04-AT-033 | M02-R尝试直接写M02事实表 | 权限拒绝，审计记录完整 |
| G04-AT-034 | M10尝试直接PATCH HealthFact | 权限拒绝，必须走HFG |
| G04-AT-035 | M04尝试把假设写成HealthFact | 权限拒绝，假设与事实表物理隔离 |
| G04-AT-036 | 缺少已发布TTL/单位/指标规则 | WAIT_RULE；不由LLM补规则 |
| G04-AT-037 | 高危线索尚未核实 | 触发最小范围临时HOLD并进入核验队列 |
| G04-AT-038 | 原件被撤回但下游缓存仍存在 | 当前授权和来源状态重验；缓存不得继续作为有效证据 |
| G04-AT-039 | PostgreSQL RLS跨主体和跨租户测试 | 数据库真实拒绝越权读取/写入 |
| G04-AT-040 | 备份恢复后撤权墓碑/高水位 | 旧授权和已撤回来源不得复活 |

### 13.1 验收层级

- L0：字段合同、路由矩阵、状态机、静态边界和合成夹具检查；
- L1：独立PostgreSQL 16真实DDL、RLS、事务、CAS、Outbox/Inbox、并发和恢复；
- L2：M01→M02-R/M10→HFG→M02→M00→M03/M04/M07/M08/M11/M17端到端；
- L3：多Seed纵向合成仿真，覆盖迟到数据、报告更正、用户更正、撤权、冲突重开、规则升级和任务恢复。

所有层级初始NOT_RUN。Mock不能代替L1/L2；pytest收集、静态合同检查和文档齐全不能宣称集成验收PASS。

---

## 14. 推荐实施顺序

1. M02/M02-R/M10/HFG/M01/M00 Owner共同确认唯一数据权威和输入路由矩阵。
2. 冻结M02-R和M10范围，分别形成独立工程规格；不要先做数据库表。
3. 对照M02 FACT01 V1.1、HFG V0.1和M02 V1.2候选，形成逐字段Crosswalk与冲突清单。
4. 形成HealthFactWriteProposal/DecisionReceipt逻辑合同；由M02 Owner确认哪些字段属于正式事实Schema，哪些只属于来源模块。
5. 提交M02-R、M10、HFG、M00和M01专项CR；需要时修订CR-032对象权属行。
6. CR批准后更新SingleSource、API、事件目录、错误码、权限和测试清单。
7. 使用合成数据实现Mock Owner Port和L0测试。
8. 在独立PG16执行L1真实集成测试，保留命令、退出码、迁移头、数据库版本、RLS与日志证据。
9. 执行L2端到端和独立Judge；未通过项保持HOLD。
10. 最终由各Owner和QA签核。无专业Owner签核的医学规则和个体化动作仍禁用。

---

## 15. 当前未决事项清单

| ID | 未决事项 | 推荐处理 | 责任方 | 阻断范围 |
|---|---|---|---|---|
| G04-OPEN-01 | M02-R是否属于M02内部子域或独立逻辑模块 | 先作为M02内独立Bounded Context候选，不预设微服务 | 架构/M02 Owner | M02-R正式规格 |
| G04-OPEN-02 | M10正式模块名称、范围和模块Owner | 由总模块目录Owner确认，不能凭文件缺失自行新增编号 | 架构Owner | M10正式规格 |
| G04-OPEN-03 | HFG流程对象和FACT02写入决定的权属 | 明确流程编排与决定持久化的唯一Owner | M02/HFG Owner | 写入合同 |
| G04-OPEN-04 | M02-R原件留存、删除和撤回策略 | 单独提交隐私/合规审议 | 数据/合规Owner | 原件生产存储 |
| G04-OPEN-05 | OCR/VLM双引擎的必需范围和核验策略 | 按字段风险分级，不把所有字段强制双引擎 | M02-R/M02 Owner | 自动解析发布 |
| G04-OPEN-06 | M10原始记录与M02事实的映射规则 | 建立类型化路由矩阵，明确哪些仅留M10 | M10/M02 Owner | 日常记录写入 |
| G04-OPEN-07 | M02 V1.2候选中偏好事实与M03-MEM权属 | 与GDEC-03/CR-032统一，禁止双写 | M02/M03 Owner | 偏好写入 |
| G04-OPEN-08 | Telemetry批量数据与事实摘要边界 | 继承M02 V1.2候选，M07提炼、HFG接受、M02存摘要 | M02/M07/M08 Owner | 高频设备数据 |
| G04-OPEN-09 | Grade-0/Tier 2B和历史报告确认时效 | 不在本提案中扩大用途；按M02 V1.2单独专业签核 | M02/M08/M17专业Owner | 对应个体化行动 |
| G04-OPEN-10 | 事件目录和Envelope字段 | 沿用M00 DEV04候选，所有新增事件走M00 CR | M00 Owner | 可靠事件集成 |
| G04-OPEN-11 | 专业人员对报告/事实的核验角色和资质范围 | M17记录专业审核，M02保存引用；未任命专业Owner时保持待核验 | M17/专业Owner | 专业确认等级 |
| G04-OPEN-12 | 真实PG16与RLS验收环境 | 先独立合成数据库，生产数据库禁止参与研发验收 | M00/DB Owner | L1/L2放行 |

---

## 16. 本轮明确不做

- 不修改M02 FACT01、HFG、M02 V1.2、CR-032原文件；
- 不创建正式M02-R/M10数据库表、Schema、API、事件或权限；
- 不调整M02事实类型、来源等级、TTL、Grade-0或Tier 2B的生产规则；
- 不将OCR/VLM置信度当作医学可信度；
- 不将用户陈述升级成客观检测或诊断；
- 不将M04假设、M03记忆或M10原始日记写成第二事实权威；
- 不使用真实用户、真实健康档案或生产数据库进行测试；
- 不把NOT_RUN写成PASS，不把候选文档写成已批准合同。

**最终结论：** GDEC-04当前应判定为“架构方向已提出、来源模块规格存在缺口、统一门禁需跨Owner裁决、工程验收未执行”。下一步应先补齐M02-R/M10规格和输入路由矩阵，再冻结HFG提案/决定合同，最后按CR更新SingleSource与开发任务。不得跳过Owner签核直接编码。


---

## 17. 后续执行证据补记（2026-11-04）

本文件最初40项合成场景为NOT_RUN。后续GDEC-04工程规格与验收包已扩展为76项端到端矩阵，并在GitHub Actions一次性PostgreSQL 16.15/tmpfs数据库完成候选SQL回归：
- 11项静态合同测试PASS；
- 既有M02/M01 PG16回归16项断言PASS；
- GDEC-04候选物理合同/SQL回归31个命名断言PASS。

执行回执见GDEC-04工程规格与验收包/tests/execution-results/latest_successful_run.yaml。该结果只证明候选DDL/约束/RLS/角色边界/部分Outbox事务测试通过；不代表76项端到端矩阵完成，不代表M02-R/M10应用服务集成，不代表M00领域事件获批，不代表Independent Judge通过，也不代表生产迁移批准。整体状态继续HOLD。


---

## 18. GDEC-04 A—F 工程规格补齐与编号纠错记录（2026-11-04）

本轮对 GDEC-04 六项交付做了第二轮工程复核，补齐字段、状态、Port、错误码、幂等、恢复和跨模块权属。重要纠错：

1. M02-FACT01 V1.1 中 FACT01 下属 F01—F08 是子规格文件；不得将 F03（HealthFact 主模型）误解为独立 FACT03 子域。
2. SourceEvidenceRef 与 FactVersionSource 明确归 M02 FACT01/F04；M02-R/M10 只拥有各自原始来源对象与核验流程。
3. 当前可见 V1.1/V1.2 基线未定义独立 FACT03。FACT03 保持 RESERVED/OWNER_DECISION；不得把来源证据对象搬入一个未经批准的 FACT03。
4. HFG 统一合同升级为 ProposalBatch + ProposalItem + ItemDecisionReceipt + BatchReceipt；显式 INDEPENDENT_ITEMS/ALL_OR_NOTHING、同 key 同 hash 回执复用、异 hash 拒绝和 UNKNOWN 对账。
5. M10 高频 Device Raw Stream 不再定义为 DailyRecord 子类型；M10 维护 DeviceSyncBatch/游标，原始高频点归 M02 Telemetry 专用合同。
6. M02-R 增加 ReportDocument 报告级聚合，ReportArtifact/Version 只表示附件及不可变字节版本。

本轮规格均为候选冻结/Owner 审阅状态；未批准 SingleSource、生产 DDL、OpenAPI、临床规则或医疗行动。40 项合成参考模型验收与 PG16 候选合同回归必须保留独立证据；原 76 项端到端矩阵仍 NOT_RUN，真实服务集成和 Independent Judge 仍 HOLD。
