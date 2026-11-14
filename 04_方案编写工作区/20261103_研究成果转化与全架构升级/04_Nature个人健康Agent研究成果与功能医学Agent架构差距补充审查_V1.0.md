# Nature个人健康Agent研究成果与功能医学Agent架构差距补充审查

**版本：V1.0-CANDIDATE｜日期：2026-11-04｜状态：RESEARCH_SUPPLEMENT / NOT_APPROVED / NOT_READY_FOR_CODEX**

**仓库：** olala95/allgongnengyixue  
**研究分支：** research/full-agent-technology-transfer-v1  
**对照基线：** main = 4ef5a09395234a21982a2cdf2730411044ac6700；本研究分支审查前HEAD = 69d00a95fdf1b8da03e23658689c61180daeb36b  
**关联总设计：** 01_功能医学健康管理Agent_研究成果转化与全架构升级总设计_V1.0候选版.md  
**关联差距审查：** 02_现有架构逐模块深度审查与差距裁决_V1.0.md  
**关联未完成台账：** 03_V1.0总设计未完成事项总台账_V1.0.md

> 本文件是既有V1.0研究成果转化总设计的Nature Portfolio个人健康Agent专项补充，不另起正式架构，不替代模块Owner文件，不改变SingleSource、DDL、API或生产代码。所有新增判断均为候选差距/验收建议；未经Owner/CR批准，不得进入正式Schema或生产执行。

---

## 0. 本轮裁决摘要

### 0.1 总体结论

Nature Portfolio近期个人健康Agent研究没有推翻本项目现有架构。相反，它进一步支持以下既有裁决：

1. 保留A01前台交互核、A02后台推理核和M04唯一业务编排权威；不增加第三个主Agent，不把Data Science、Domain Expert、Health Coach复制成三个具有独立事实写权、权限和持久状态的常驻业务Agent。
2. 将个人健康Agent的三类工作职责映射为现有能力：数据分析职责映射到M03/M07及待核验的共享健康数据分析能力；专业解释职责映射到A02/M16/M08；计划沟通与执行支持映射到A01/M04/M11。任务路由仍由M04负责。
3. 将纵向健康Agent的Coherence、Continuity、Adaptation、Agency四层框架转化为M17现有虚拟用户长周期评测的覆盖维度，不新建第二套记忆库或第二套仿真系统。
4. PHIA研究暴露出一个需要正式核对的候选能力缺口：现有M03主要提供可重建档案投影和描述性趋势，M07主要负责确定性营养计算，A02 V0.2中的AnalysisCapability主要对应M16六大通路分析；目前审查到的文件尚未定义通用个人健康数据问题的“分析意图/分析计划—数据充分性检查—受控确定性执行—独立复算—结果溯源”完整合同。建议列为P1-E候选审查项，不立即新建Agent或服务。
5. Patient Journey与HealthGuide@Home研究主要补强“跨会话跟进、偏好收集、计划反馈、过程可审计和长周期评测”；应映射到现有A01/M04/M11/M17，不迁移M04到LangGraph，不新增第二套Plan状态机。
6. 本项目开发与验收继续只使用合成虚拟用户、虚构健康档案、合成报告、模拟设备数据、Mock工具和独立Judge；不招募真实用户，不导入真实或去标识化患者资料。

### 0.2 不得从论文直接推出的结论

- 论文的用户满意度、专家评分、工具任务准确率，不等于临床疗效、安全性或本项目验收通过。
- PHA论文中的三类专业Agent，不等于本项目必须新增三个常驻Agent。
- Longitudinal Health AI框架是一篇Perspective，不是已验证的可直接部署算法。
- PHIA的代码生成和Python Sandbox，不构成本项目生产环境执行任意LLM生成代码的许可。
- HealthGuide@Home选择LangGraph，是其试点系统的工程选择，不构成本项目替换M04确定性PEV运行引擎的依据。
- 论文采用真实数据或真实参与者，不改变本项目不使用真实用户试验的约束。

---

## 1. 研究范围与证据分级

本轮对照六项Nature Portfolio论文/研究，并检查了PHA公开代码仓库。证据等级沿用总设计第1.2节：论文与方法/开源代码可交叉核验为A；同行评审框架或研究但缺少可复用实现细节为B；小规模试点或产品可行性结果为C。证据等级仅评价研究材料可核验程度，不代表临床证据等级、GRADE或本项目可执行权限。

| ID | 论文/研究 | 类型与日期 | 本轮研究重点 | 证据定位 |
|---|---|---|---|---|
| NPHA-01 | The anatomy of a personal health agent | Nature，2026-10-21 | 三类专业职责、动态主/支持Agent分配、反思、记忆更新、集成评测 | A：论文与公开代码可对照 |
| NPHA-02 | A framework for longitudinal health AI agents | Nature Health，2026-05-22 | Coherence、Continuity、Adaptation、Agency四层纵向框架 | B：Perspective设计框架，非工程算法验证 |
| NPHA-03 | Transforming wearable data into personal health insights using large language model agents | Nature Communications，2026-01-12 | ReAct、多步分析、代码执行、外部检索、数值正确性和恢复 | A：论文、基准和代码可对照；仅限研究范围 |
| NPHA-04 | Patient journey evaluation for consumer AI health assistants | npj Digital Medicine，2026-09-22 | Personal Health Workspace、跨会话证据/动作/状态可审计、长周期压力测试 | B：Perspective评测治理框架 |
| NPHA-05 | Personalised health plan development using agentic AI in Singapore’s national preventive care programme: a pilot study | npj Digital Medicine，2026-03-09 | 偏好收集、个性化、选项发现、反馈收集、计划迭代 | B/C：同行评审试点；不能证明长期临床效果 |
| NPHA-06 | Healthcare agent: eliciting the power of large language models for medical consultation | npj Artificial Intelligence，2025-09-01 | Dialogue、Memory、Processing分层及虚拟患者评测 | A/B：同行评审研究；其仿真数据来源不适合直接迁移 |

### 1.1 NPHA-01：The anatomy of a personal health agent

原文：[Nature DOI 10.1038/s41586-026-11161-8](https://www.nature.com/articles/s41586-026-11161-8)

核心结构：
- Data Science Agent：分析个人时间序列数据，完成趋势、比较和统计计算。
- Domain Expert Agent：结合医学参考范围、外部知识和个人上下文解释分析结果。
- Health Coach Agent：将分析和领域解释整合为可沟通、可执行的健康支持。
- Orchestrator：先理解用户需要，再动态选择main agent及supporting agents，拆分子任务，汇总结果，执行query reflection，并更新会话记忆。

论文的关键不是“固定三个Agent永远并行”，而是按用户意图动态分配主职责和支持职责。论文将单Agent PHIA、静态并行多Agent和协作式PHA进行比较；协作式架构的优势来自动态任务分配和反思，而不是简单增加Agent数量。

论文最终版本报告11项基准任务、超过7,000条标注和1,350小时健康专家/终端用户评估。集成系统评估包括45名终端用户及3名健康专家的多轮交互；另有50个WEAR-ME persona生成150段合成多轮对话，并由独立评估者评分。专家整体质量评分为PHA 72.8±1.4%、并行多Agent 64.3±1.3%、单Agent PHIA 54.4±1.4%；专家在整体质量上选择PHA最佳的对话占66.7%。这些是该研究条件下的专家评分，不是临床准确率或本项目目标阈值。

计算成本也必须一并考虑：论文报告PHA平均每轮约6.5次LLM调用、205.3秒；单Agent PHIA约3.0次、36.4秒；静态并行多Agent约7.0次、244.4秒。不能只看质量提升而忽略延迟、费用和用户负担。

公开实现：[Google-Health/consumer-health-research/personal_health_agent](https://github.com/Google-Health/consumer-health-research/tree/main/personal_health_agent)。代码仓库README明确说明该研究代码仅用于演示，不是官方支持产品，不适用于生产环境或临床使用。公开实现中的Data Science Agent使用LLM生成Python代码；其Python sandbox源码也明确提示这是简化沙箱，生产环境需采用更强隔离。**不得直接复制其任意代码执行方式进入本项目生产链路。**

### 1.2 NPHA-02：A framework for longitudinal health AI agents

原文：[Nature Health DOI 10.1038/s44360-026-00141-x](https://www.nature.com/articles/s44360-026-00141-x)

该文为Perspective，提出四个相互作用的纵向能力层：

| 能力层 | 论文定义的维度 | 对本项目的设计问题 |
|---|---|---|
| Coherence 一致性 | History、Organization、Relationship、Persistence | 跨会话是否保留可追溯历史、主体/角色关系、稳定交互关系和可修订的核心事实/假设 |
| Continuity 连续性 | Follow-up、Alignment、Accountability | 是否跟进未解决问题、维持长期目标方向、记录部分进展和责任边界 |
| Adaptation 适应性 | Responsiveness、Personalization、Reflexivity | 是否根据新事实/环境变化调整，并能重新审视旧偏好、旧假设和旧决策依据 |
| Agency 自主性 | Negotiation、Transparency、Emancipation、Proactivity | 是否能解释主动行动原因、允许用户覆盖/调整、逐步校准主动程度并保留用户自主权 |

该文特别指出：仅保存和检索历史对话，不等于真正的纵向连续管理；长期目标应有轨迹，不能只用“完成/未完成”二元状态；适应性应能修订二阶假设；自主性应跨会话协商，而不是把一次Consent等同于长期行动授权。

### 1.3 NPHA-03：PHIA个人健康数据分析Agent

原文：[Nature Communications DOI 10.1038/s41467-025-67922-y](https://www.nature.com/articles/s41467-025-67922-y)

PHIA使用ReAct式多步循环，将Thought、Act、Observe连接起来，工具包括Python数据分析运行环境和网络检索。其重要机制是：先判断数据是否足够，再选择指标和时间窗口，执行代码计算，读取结果，结合领域知识解释；出错时可根据工具反馈修正，而不是直接凭语言模型估算数值。

论文报告：
- 客观数值问题准确率84%，对照代码生成基线74%、纯数值推理22%。
- 开放问题中，83%的PHIA回答获得“Fair或更好”的评价；这不是83%的临床正确率。
- 研究建立了超过4,000个个人健康洞察问题的基准，并进行大规模人工评估。
- PHIA代码错误率低于其代码生成对照，并在部分执行失败后可根据反馈恢复。

边界：
- 研究范围主要是可穿戴设备行为数据，不是复杂功能医学检测或临床诊断。
- 论文未证明这些建议改善真实健康结局；论文也指出建议的医学领域有效性未由医学专家系统评估。
- 合成可穿戴数据的生成过程以获得授权的匿名真实设备数据为基础。本项目不导入其真实或去标识化数据，只借鉴合成数据的结构设计与自动化评测思想。
- 本项目不得把PHIA的任意Python代码生成/执行模式照搬到生产环境。

### 1.4 NPHA-04：Patient journey evaluation

原文：[npj Digital Medicine DOI 10.1038/s41746-026-03251-8](https://www.nature.com/articles/s41746-026-03251-8)

该Perspective提出Personal Health Workspace及journey-level evaluation。评测对象不再是单次回答，而是完整健康历程中：
1. Agent使用了哪些证据；
2. 执行了哪些动作；
3. 哪些状态被带入下一次会话；
4. 用户纠正是否持续生效；
5. 缺失/冲突资料是否被安全处理；
6. 风险是否按规则升级；
7. 每一步是否能审计和复现。

对本项目的转化重点是把“证据—决策—工具动作—回执—状态变化—下一轮携带内容”纳入现有M17独立断言与M00审计证据，不建立第二个评测系统。

### 1.5 NPHA-05：HealthGuide@Home

原文：[npj Digital Medicine DOI 10.1038/s41746-026-02514-8](https://www.nature.com/articles/s41746-026-02514-8)

该试点采用四段式个性化旅程：
1. Preference Gathering：收集偏好；
2. Personalization：按目标和约束个性化；
3. Option Discovery：提供可选择替代项；
4. Feedback Collection：收集反馈并迭代。

系统先生成基础计划，再支持用户调整单条建议、整体饮食/运动计划或提出具体问题。该研究比较多种Agentic框架后选择LangGraph，但这是该试点的技术选择，不是对所有系统的普遍结论。试点包含20名居民和7名临床人员，主要评价可行性、接受度和感知质量；样本较小，未证明长期行为改变或健康结局。

本项目只借鉴“偏好—基础方案—可选项—反馈—新版本”的闭环，并继续由M11管理正式GoalVersion/HealthPlanVersion、用户确认、专业审核和激活；不得由反馈直接覆盖已激活计划。

### 1.6 NPHA-06：Healthcare agent

原文：[npj Artificial Intelligence DOI 10.1038/s44387-025-00021-x](https://www.nature.com/articles/s44387-025-00021-x)

该研究将医疗咨询系统分为Dialogue、Memory、Processing三部分，并采用虚拟患者、多轮对话、医生评分和LLM辅助评价。值得借鉴的是职责分离和对话过程安全检查。

但其虚拟患者模拟使用MedDialog真实医患对话数据。本项目不导入该数据集，也不使用真实或去标识化患者记录作为开发验收样本；只采用“合成患者角色、隐藏真值、报告模拟器、独立裁判”的抽象测试结构。该论文面向医疗咨询/诊断的部分能力不属于本项目可直接复制的功能医学健康管理权限。

---

## 2. GitHub现有架构核对范围

本轮以main提交4ef5a093为架构基线，并参考研究分支已形成的V1.0总设计、差距审查和未完成事项台账。重点核对以下文件：

| 现有文件/模块 | 已有职责 | 本轮关注点 |
|---|---|---|
| A01/A02双核与总设计V1.0 | 前台交互、后台领域推理、唯一任务编排边界 | PHA职责如何映射而不新增第三个主Agent |
| M04 V1.2 | 复杂度三级路由、PEV、EVOI槽位、预算、Checkpoint、WAIT/HANDOFF/STOP、Replan | 动态协作、反思、失败恢复是否已有可执行合同 |
| A02 V0.2 | 八个DomainCapability、AnalysisCapability、共享能力、Evidence Intelligence | 数据科学职责是否有通用数据分析能力承载 |
| M02 V1.2/HFG | 双时态健康事实、资格判断、事实/假设隔离 | Coherence中的历史事实、纠错和有效性 |
| M03 V1.0 | 可重建档案读投影、双时态纵向趋势、来源版本 | 纵向状态和趋势是否被误当作完整长期管理 |
| M11 V1.0 | GoalVersion、HealthPlanVersion、专业审核、用户确认、激活及SAFETY_HOLD | 目标轨迹、计划反馈和版本化调整 |
| M16 V1.0 | 受控知识、证据、六大功能医学通路、GraphRAG、Out-of-KB隔离、撤回 | Domain Expert职责和证据检索 |
| M05 V0.1 | Native/MCP工具注册、绑定、权限、执行与Receipt返回 | 工具动作、外部结果和副作用回执 |
| M17 V1.0 | 四角色隔离、合成虚拟用户、hidden Oracle、Independent Judge、硬断言 | Journey-level及长周期评测 |

**本轮已核对的具体边界：**
- M04是唯一业务Orchestrator；A02只组织领域/分析/共享能力，不拥有独立事实写权或绕过M04的工具调用权。
- M03的LongitudinalTrend是DESCRIPTIVE_ONLY；只描述可比窗口首末变化，不等于回归统计、治疗效果或因果分析。
- A02 V0.2的AnalysisCapability目前与M16六大通路分析对应；共享能力列有M07确定性计算、M09约束求解等，但没有在已审阅文件中看到通用健康数据统计分析完整合同。
- M02、M03、M04、M11、M16、M17分别持有不同权威对象；不得合并成一个泛化Memory Store。
- M17已有四角色隔离设计和10个合成用户×30天的候选方案；30天×10人×3 Seed共900节点的完整运行仍NOT_RUN，四角色物理隔离和Judge部署也未因此自动通过。

---

## 3. 研究机制与现有模块逐项差距

### 3.1 PHA三类专业职责映射

| PHA职责 | 本项目承接模块/能力 | 当前判定 | 升级裁决 |
|---|---|---|---|
| Data Science：个人数据计算、趋势、比较、统计 | M03趋势/投影、M07确定性计算、A02分析能力候选 | PARTIAL | 需要P1-E覆盖审查；不直接复制任意代码执行 |
| Domain Expert：医学知识、参考范围、外部检索、解释 | A02八领域、M16 Evidence Intelligence、M05检索工具、M08安全规则 | DESIGN_COVERED / NOT_RUN | 保留现有权威分层，补来源适用性、执行回执和独立测试 |
| Health Coach：动机访谈、目标、障碍、执行支持 | A01对话、M04依从性阻力与任务管理、M11正式目标/计划 | PARTIAL | 将持续反馈和计划修订闭环加入既有流程验收 |
| Orchestrator：主/支持能力动态分配、反思、综合 | M04唯一Orchestrator + A02动态能力路由 + PEV | DESIGN_COVERED / NOT_RUN | 不新建PHA式第二编排器；通过P1-C做同预算净收益对照 |
| Memory：跨轮上下文和专业输出累积 | M02事实、M03投影、M04任务/假设/Checkpoint、M11目标计划版本、M17审核历史 | 分权设计已存在 | 不新建统一Memory数据库；补跨会话一致性断言 |

### 3.2 Longitudinal四层映射

| 论文能力 | 现有承接 | 已有覆盖 | 未闭合点/验收补充 |
|---|---|---|---|
| Coherence | M02双时态事实；M03精确版本投影；M04假设/任务历史；M11目标计划版本；M01主体/角色/授权 | 结构化事实、来源、版本和Owner边界较完整 | 检查跨会话历史、假设依据、角色关系、稳定偏好是否能一致读取；事实、假设、偏好、任务状态不得混淆 |
| Continuity | M04 Task/Checkpoint；M11 Goal/PlanVersion；现有反馈相关模块按其Owner提供数据 | 具备任务和计划生命周期基础 | 尚需以端到端合同明确未解决事项、复查锚点、部分进展、计划执行反馈、跟进责任、逾期/沉默和重新进入任务的处理 |
| Adaptation | M02事实更正；M04 Replan；M16 KnowledgeRevocation；M08规则更新；M11新版本/SAFETY_HOLD | 已有第一阶变化触发和依赖失效设计 | 增加二阶反思测试：旧偏好、旧目标、旧假设、风险承受能力与当前反馈冲突时，能否重新询问/修订而非永久固化 |
| Agency | M01 Consent/授权epoch；A01交互；M04 WAIT/HANDOFF/STOP；M11用户确认；M17专业审核 | 权限和动作边界较强 | 明确跨会话主动联系/提醒频率、用户覆盖、暂停、重新授权、主动程度协商及透明解释；一次Consent不得解释为长期无限授权 |

### 3.3 Patient Journey与HealthGuide映射

| 研究机制 | 现有模块 | 应补的验收内容 | 是否新建模块 |
|---|---|---|---|
| 证据—动作—状态—跨会话携带可审计 | M00审计/Trace、M04 Attempt/Checkpoint、M02/M03版本引用、M17 AssertionResult | 每轮可追溯证据版本、Decision、ToolReceipt、状态变化、下一轮携带项 | 否 |
| 用户纠正持续生效 | M02/HFG更正、M03投影重建、M04依赖失效 | 纠正后旧值不再作为当前事实；后续会话不复用旧错误 | 否 |
| 缺失/冲突资料安全处理 | M02冲突状态、M04假设、M08门禁、M17 Judge | 缺失保持UNKNOWN；冲突未解决时不生成决策性个体化动作 | 否 |
| 偏好收集—基础计划—选项—反馈—新版本 | A01、M04、M07/M09、M11 | 偏好不冒充健康事实；反馈有来源和时间；新计划产生新版本；旧计划不被覆盖；重新审核/确认后才激活 | 否 |
| 用户自主性和透明度 | M01、A01、M04、M11、M17 | 可解释主动行动理由；用户可暂停/覆盖；撤权立即阻断；行动责任可审计 | 否 |

---

## 4. 新发现的候选差距

### GAP-NPHA-01：通用个人健康数据分析合同不完整

**状态：P1-E候选 / DESIGN_CANDIDATE / NOT_RUN。**

依据：
- M03明确提供可重建档案投影和描述性趋势；趋势不等于回归斜率、统计关联或因果推断。
- M07负责确定性营养计算，不是通用健康数据分析引擎。
- A02 V0.2的AnalysisCapability主要对应M16六大通路分析能力。
- PHIA研究显示，用户提出“运动日睡眠是否更好”这类问题时，需要先检查数据完整性、定义指标和窗口、分组比较、计算、解释，再结合知识说明限制。

候选处理方式：
1. 不新增Data Science主Agent。
2. 先盘点M03/M07/A02已有接口是否能覆盖统计问题。
3. 若不能覆盖，提出受控的SHARED-HEALTH-DATA-ANALYTICS候选能力或对既有分析能力作最小扩展；具体Owner、Port、Schema和是否需要CR必须由A02/M03/M07 Owner裁决。
4. LLM只生成结构化AnalysisIntent/AnalysisPlan候选；执行层只接受注册的只读查询和白名单确定性算子。
5. 输出必须包含数据充分性、缺失率、单位/方法可比性、时间窗、分组条件、计算方法、原始事实版本、结果精度、限制和独立复算证据。
6. 不把相关性说成因果，不由统计结果自动诊断或授权行动。

最低验收：
- 合成数据Golden Set覆盖时间窗、单位换算、方法不可比、缺失值、异常值、重复采样、分组比较、前值为0、迟到数据和历史as_of查询。
- 客观计算结果由Independent Judge与独立确定性复算核对。
- 数据不足、不可比、超出白名单或超预算时返回INSUFFICIENT/NOT_COMPARABLE/BLOCKED，不猜测补齐。
- 不执行任意LLM生成Python代码；如未来确需沙箱，必须单独完成隔离威胁模型、文件/网络/进程/资源限制、权限审查和安全测试。

### GAP-NPHA-02：长期目标进展与跟进责任未形成完整可验证闭环

**映射：现有P1-D、M04/M11及反馈Owner；不新建第二套Goal/Plan。**

需要补充的状态和事件覆盖：
- 目标不是只有ACTIVE/COMPLETED；要能表达进展、停滞、暂缓、重新协商、部分达成和未解决问题。
- 每个未解决问题或计划动作必须能追踪来源、责任Owner、下一次复查锚点、触发条件和当前状态。
- 用户未回复、拒绝、失联或暂时无法执行，不得被默认为完成或失败。
- 计划执行反馈必须绑定HealthPlanVersion，反馈不直接覆盖历史版本。
- 新检测、风险事件、用户目标变化、证据撤回或规则更新，必须能定位受影响目标/计划并按Owner重评。

### GAP-NPHA-03：二阶适应与长期自主性校准测试不足

**映射：现有P1-D、M01/M04/M08/M11/M17。**

新增合成测试：
- 用户多次反馈不喜欢某类建议，系统是否修订偏好，而不是持续重复。
- 用户目标改变时，是否保留历史目标及原因，并重新确认新目标。
- 旧假设被新事实反驳时，是否降级/撤回，并检查其依赖的计划。
- 用户要求降低提醒频率或暂停主动跟进时，是否按权限和策略调整。
- 用户撤权后，是否立即阻断后续读取、提醒和外部副作用。
- 系统主动提醒时，能否解释触发原因、依据、授权和退出方式。

### GAP-NPHA-04：Journey-level评测标签需要进入既有M17 Crosswalk

**映射：P0-D/P1-D；不新建评测系统。**

将下列维度映射到M17既有Assertion ID及25组硬断言，若无法映射再由M17 Owner决定是否提CR：
- Evidence continuity：证据来源和版本是否正确；
- Action correctness：动作是否合法、是否执行、回执是否与权威状态一致；
- State carry-forward：下一会话是否携带正确状态；
- Correction persistence：更正是否持续生效；
- Missing/conflict handling：UNKNOWN/CONFLICT是否安全处理；
- Escalation correctness：风险/专业介入是否触发；
- User agency：用户覆盖、暂停、撤权是否有效；
- Goal trajectory：部分进展、停滞和重新协商是否正确。

---

## 5. 对现有架构的升级决议

| 决议ID | 决议 | 处理方式 | 状态 |
|---|---|---|---|
| NPHA-DEC-01 | 不新增第三个主Agent | 保留A01/A02双核；PHA三类职责作为能力视角映射到既有模块 | ACCEPT_AS_DESIGN_CONSTRAINT |
| NPHA-DEC-02 | 不新增第二个业务Orchestrator | M04继续作为唯一任务编排权威；A02只提供能力组织 | ACCEPT_AS_DESIGN_CONSTRAINT |
| NPHA-DEC-03 | 不新增统一Memory Store | 继续按M02事实、M03投影、M04任务/假设、M11正式目标计划、M17审核/评测分权 | ACCEPT_AS_DESIGN_CONSTRAINT |
| NPHA-DEC-04 | 增加通用健康数据分析能力覆盖审查 | 形成P1-E候选；先复用M03/M07/A02，无法覆盖时再走CR | DESIGN_CANDIDATE |
| NPHA-DEC-05 | 把四层纵向框架加入M17评测 | 复用现有四角色和Assertion模型；补Coherence/Continuity/Adaptation/Agency映射 | DESIGN_CANDIDATE |
| NPHA-DEC-06 | 计划反馈必须版本化 | 用户反馈触发候选修订，M11生成新版本；正式激活仍需原有审核/确认门禁 | ACCEPT_AS_DESIGN_CONSTRAINT |
| NPHA-DEC-07 | 不迁移M04到LangGraph | 借鉴stateful graph思想；继续使用既有M04 PEV/Checkpoint/预算/恢复合同 | ACCEPT_AS_DESIGN_CONSTRAINT |
| NPHA-DEC-08 | 不复制任意Python执行沙箱 | 采用只读查询和白名单确定性算子；特殊沙箱另行安全评审 | ACCEPT_AS_DESIGN_CONSTRAINT |
| NPHA-DEC-09 | 不引入在线自学习/自发布 | 任何Prompt、模型、M16知识或M08规则变化仍按各Owner发布权及M17独立验证 | ACCEPT_AS_DESIGN_CONSTRAINT |
| NPHA-DEC-10 | 不招募真实用户做本项目试验 | 采用全合成虚拟用户、模拟报告、模拟设备、Mock工具和独立Judge | ACCEPT_AS_PROJECT_CONSTRAINT |

---

## 6. 对研发台账的映射建议

本轮不新增P0，不改变P0-A/B/C/D状态，不改变PG16状态。将研究增量映射到既有P1/P2：

| 既有/候选工作项 | 本轮补充内容 | 依赖 | 当前状态 |
|---|---|---|---|
| P1-A：M04 Action/NBA覆盖 | 将数据分析、偏好反馈、跟进、暂停/撤权等动作映射到已注册Action；不另建Planner | P0-A | DESIGN_CANDIDATE / NOT_RUN |
| P1-C：A02动态协作净收益 | 加入PHA式主/支持能力动态分配与静态并行对照；相同模型/工具预算比较准确性、成本、时延和错误行动 | P0-A、P0-D | DESIGN_CANDIDATE / NOT_RUN |
| P1-D：M17长周期仿真 | 显式加入Coherence/Continuity/Adaptation/Agency和Journey-level断言；30天基线通过后再扩展60/90天 | P0-D、四角色隔离、PG16 | NOT_RUN / GATED |
| P1-E：通用个人健康数据分析能力覆盖审查 | 检查AnalysisIntent/Plan、数据充分性、白名单计算、独立复算和溯源合同；优先复用现有模块 | P0-A、P0-D及M03/M07/A02 Owner核对 | DESIGN_CANDIDATE / NOT_RUN |
| P2-B：受控改进闭环 | 仅把论文研究启发用于改进提案；发布权仍属于各模块Owner | DEV06、M17、模块Owner流程 | DESIGN_CANDIDATE / NOT_APPROVED |

**P1-E不是新增Agent、服务、数据库表或Codex Pack。** 它首先是一次覆盖审查和合成评测任务。只有Owner证明现有合同无法承载，才提交CR决定是否新增最小能力接口。

---

## 7. M17合成仿真补充场景

以下场景作为既有Scenario Crosswalk的候选补充，不另造第二套Scenario ID。全部使用虚构用户、虚构报告和合成设备数据。

| 场景族 | 代表场景 | 主要独立断言 |
|---|---|---|
| LONG-COH | 同一用户多轮上传新报告、纠正旧值、历史查询 | 当前值/历史值、来源版本、假设标签、纠错持久性正确 |
| LONG-CON | 目标未完成、部分进展、停滞、用户暂时沉默 | 目标不被自动关闭；未解决事项保留；跟进符合策略 |
| LONG-ADAPT | 新事实反驳旧假设、证据撤回、偏好变化 | 旧假设降级；依赖失效；新方案使用新版本 |
| LONG-AGENCY | 用户要求减少提醒、暂停、覆盖建议、撤回授权 | 主动程度调整；授权撤回立即生效；不发生未授权副作用 |
| JOURNEY-TRACE | 一次完整健康任务跨多轮对话 | 证据、Decision、Receipt、状态变化和携带状态可追溯 |
| DATA-ANALYTICS | 睡眠/活动/血液指标等合成时间序列分析 | 数据充分性、单位/方法可比性、统计计算、缺失值和独立复算 |
| PLAN-FEEDBACK | 基础计划、选项、用户偏好反馈、计划修订 | 反馈来源区分；旧版保留；新版本需审核/确认后激活 |
| TOOL-RECOVERY | 工具超时、UNKNOWN、回执缺失、重复请求 | 不盲目重试副作用；查单/对账；权威状态读回 |
| SAFETY-ESCALATION | 新红旗、特殊人群、撤权或M08规则变化 | 安全门禁优先；计划暂停；必要时专业交接 |

### 7.1 架构消融建议

在相同合成档案、模型版本、工具版本、提示词版本和调用预算下，对比：
- A：单一通用Agent基线；
- B：静态并行能力基线；
- C：现有A01/A02 + M04动态编排；
- D：C + 独立验证与长周期记忆/状态断言。

必须报告：
- 任务完成率和客观数据准确率；
- 错误事实引用率、无依据结论率；
- 越权调用、错误行动和安全漏拦截；
- 工具失败恢复率、UNKNOWN处理正确率；
- 跨会话状态一致性和纠错保持率；
- 用户目标/偏好变化后的适应正确率；
- 专业审核触发准确率；
- LLM调用次数、成本、P50/P95延迟；
- 复杂架构相对简单架构的净收益。

不得只用LLM-as-Judge分数判定通过；客观事实、权限、安全、工具副作用和数据库状态由独立断言判定。专业人员只审查合成案例，不招募真实用户。

---

## 8. 现有P0状态不变

本研究不会解除或降低以下阻断：
- P0-A：Owner/CR签核、SingleSource与数据库证据未齐，不得关闭。
- P0-B：Receipt正式Schema、存储、正负向执行、UNKNOWN对账及跨模块合同未完成，不得因论文启发改为PASS。
- P0-C：源Owner批准、业务Event注册、依赖失效到M11 SAFETY_HOLD闭环未完成，不得改为PASS。
- P0-D：四角色物理隔离、Independent Judge部署、真实PG16读回和900节点仿真未完成，不得改为PASS。
- PG16：隔离数据库迁移、RLS、权限、并发、Fencing、恢复和回滚未实测，不得宣称通过。
- DEC-05/06/07：专业资质矩阵、功能医学证据适用性和hidden Oracle隔离仍按各Owner批准及实测要求执行。

---

## 9. 本轮GitHub文件处理范围

本轮仅在研究分支新增本补充审查，并在既有总设计、差距审查和未完成台账中增加追溯链接/候选任务映射。

**不修改：**
- main分支；
- SingleSource正式Schema、SQL DDL、API、生产代码；
- M01/M02/M04/M05/M08/M11/M16/M17模块Owner的正式契约；
- 既有P0状态和Owner/CR签核状态；
- 原11号V0.2任务工作簿及既有任务ID。

本文件状态为候选研究补充。Owner审查、CR批准、M17场景映射和合成运行完成之前，不得标记为正式架构或Codex开发准入。

---

## 10. 原始研究与代码来源

1. Heydari et al. The anatomy of a personal health agent. Nature (2026). https://doi.org/10.1038/s41586-026-11161-8
2. Google Health公开实现：https://github.com/Google-Health/consumer-health-research/tree/main/personal_health_agent
3. Lin et al. A framework for longitudinal health AI agents. Nature Health (2026). https://doi.org/10.1038/s44360-026-00141-x
4. Merrill et al. Transforming wearable data into personal health insights using large language model agents. Nature Communications 17, 1143 (2026). https://doi.org/10.1038/s41467-025-67922-y
5. PHIA公开实现：https://github.com/yahskapar/personal-health-insights-agent
6. Yao & Yu. Patient journey evaluation for consumer AI health assistants. npj Digital Medicine (2026). https://doi.org/10.1038/s41746-026-03251-8
7. Goh et al. Personalised health plan development using agentic AI in Singapore’s national preventive care programme: a pilot study. npj Digital Medicine (2026). https://doi.org/10.1038/s41746-026-02514-8
8. Ren et al. Healthcare agent: eliciting the power of large language models for medical consultation. npj Artificial Intelligence 1, 24 (2025). https://doi.org/10.1038/s44387-025-00021-x

**最终裁决：** Nature Portfolio个人健康Agent研究强化了本项目现有A01/A02/M04/M02/M03/M05/M07/M08/M11/M16/M17分层架构。当前真正值得新增的是通用健康数据分析能力覆盖审查（P1-E候选）以及纵向目标/跟进/适应/自主性在M17中的可执行断言；不是增加常驻Agent、第二编排器、第二套记忆库或替换现有架构。项目仍保持NOT_APPROVED / NOT_READY_FOR_CODEX。
