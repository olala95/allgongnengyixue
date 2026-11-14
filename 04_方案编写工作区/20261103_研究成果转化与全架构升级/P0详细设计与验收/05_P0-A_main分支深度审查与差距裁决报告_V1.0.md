# P0-A｜main分支SingleSource、Owner、Port与字段契约深度审查报告

**版本：V1.0｜审查日期：2026-11-03｜审查基线：main / 4ef5a09395234a21982a2cdf2730411044ac6700**  
**审查状态：STATIC_REVIEW_COMPLETED / CR_REQUIRED / OWNER_REVIEW_REQUIRED / PG16_NOT_RUN**  
**适用范围：** 仅核对当前GitHub main分支已提交文档、候选SingleSource、Python模型、JSON Schema、SQL DDL、事件目录、测试源码及已有结果文件。  
**重要声明：** 本报告是静态架构审查，不代表数据库已连接、迁移已执行、服务已实现、Owner已签核或临床安全已验证。

---

## 1. 审查结论

当前架构的核心设计方向基本一致：M01负责身份授权，M02负责健康事实，M04负责Agent任务与动态决策，M05负责工具执行，M08负责确定性医疗安全，M11负责正式计划，M16负责知识与证据，M17负责独立技术验证/专业审核，M00负责通用基础设施。

本轮没有发现必须推倒重建A01/A02双核或M00—M17模块体系的证据。真正的风险集中在**候选契约跨文件尚未完全对齐**：

1. SingleSource对象清单、Owner注册表、SQL表、Python模型和Port没有形成完整双向交叉映射。
2. CR-032/CR-033仍开放，部分字段/对象在不同文件中的状态或归属表述不一致。
3. M04与DEV05的任务计划、DAG、Checkpoint、Worker Lease等持久化边界仍缺实际映射。
4. M11计划章节的Capability引用和required_roles字段存在待裁决的基数/字段映射问题。
5. M01 Consent候选DDL与AUTH03旧表兼容门禁的文字要求存在冲突。
6. M16存在新旧检索扩展入口描述不一致。
7. 当前生成器与测试没有覆盖全局Owner/SQL/Port/Event字段映射。

**裁决：P0-A不能判定通过；不应冻结SingleSource 1.4.0-candidate.2，不应生成新的正式DDL或迁移。**  
可继续进行只读盘点、交叉映射、CR准备和合成静态测试。

## 2. 审查方法与证据边界

### 2.1 核对对象

- 00_统一代码契约_SingleSource/contract_manifest.json
- ownership_registry.json
- core_schemas.py、deep_patch_models.py
- core_contracts.schema.json
- core_contracts.sql
- identity_field_crosswalk.json
- deep_patch_field_crosswalk.json
- m03_projection_field_map.json
- generate_contracts.py与SingleSource README
- M01 AUTH03/AUTH04、CR-M01-033、M02 FACT01、CR-FACT01-032
- M04 V1.2、M05 V0.1、M00 DEV05、M11、M16、M17规格
- 现有静态测试源码与测试结果文件

### 2.2 基线清点

| 资产 | main静态结果 | 解释 |
|---|---:|---|
| SingleSource Manifest模型 | 94 | contract_manifest.json |
| JSON Schema $defs | 94 | 与Manifest模型名称集合一致 |
| Python类定义联合数 | 98 | 含4个辅助/基类定义；不是98个公共契约模型 |
| ownership_registry对象 | 98 | 含权威对象、引用对象、投影、别名及待决对象 |
| ownership_registry审批状态 | 98/98 NOT_APPROVED | 所有权字段是候选声明，不代表Owner签核 |
| ownership_registry缺少projection_writer键 | 31 | M07 8、M09 6、M11 11、M17 6；不是显式null |
| core_contracts.sql CREATE TABLE | 85 | 含M00默认分区子表 |
| M16可选扩展脚本新增表 | 2 | m16_retrieval_extensions.sql中的embedding profile与chunk embedding |
| 当前已识别DDL表总量 | 87 | 85个核心DDL表 + 2个独立M16扩展表；不代表PG16已部署 |

### 2.3 现有测试结果的正确解释

main已有结果文件分别记录：
- contract_test_results.txt：41 tests OK；
- deep_patches_test_results.txt：396 tests OK；
- m07_m09_m11_m17_test_results.txt：304 tests OK；
- m08_test_results.txt：165 tests OK；
- m16_m03_test_results.txt：208 tests OK；
- m17_eval_design_test_results.txt：342 tests OK。

这些结果来自不同测试批次，存在测试集合重叠，不能相加当作独立测试总数。它们证明相应合成合同/参考函数/设计资产检查曾通过；**不证明PG16迁移、Owner字段全量映射、真实Port、事件投递、Worker并发、外部工具执行或业务E2E已通过。**

## 3. P0级发现

### P0-A01｜ownership_registry存在31条记录结构不完整

**证据：** 00_统一代码契约_SingleSource/ownership_registry.json

M07 8条、M09 6条、M11 11条、M17 6条记录没有projection_writer键；其他对象通常显式写入null或具体投影写入者。

**影响：**
- 机器无法区分“确认无投影写入者”和“漏填字段”；
- 不同对象记录结构不一致；
- 下游生成Crosswalk、权限清单或静态校验时可能出现默认值掩盖遗漏。

**建议：**
1. 先由各Owner确认这31项是否确实没有投影写入者；
2. 若无，显式补projection_writer=null；若有，则填唯一投影Writer；
3. 增加JSON Schema/静态测试，要求每条记录都含九个统一字段；
4. 不能因补null而改变权威Owner、formal_slice或迁移权限。

**级别：P0，SingleSource候选合同完整性阻断。**

### P0-A02｜CR-033字段清单与SingleSource身份Crosswalk并未对齐

**证据：**
- CR-M01-033_身份字段规范映射与可信上下文裁决提案_V1.0候选版
- CR-M01-033_跨层字段Crosswalk与合成验收矩阵_V1.0候选版
- identity_field_crosswalk.json

静态逐项比对：
- CR-033字段矩阵：22个字段/字段组；
- SingleSource identity_field_crosswalk：22条映射；
- 字段名称精确重合：8项；
- CR-033中未在JSON中找到精确处置的字段/字段组：14项；
- JSON中未在CR-033字段矩阵中找到精确对应的字段：14项。

8项精确重合为：account_ref、subject_ref、actor_ref、principal_ref、session_ref、asserted_by_actor_ref、recorded_by_actor_ref、submitted_by_actor_ref。

CR-033待处置的14项包括：
- account_id、subject_id；
- resource_owner_subject_ref、resource_owner_ref；
- payer_ref；
- provider_code、provider_subject_digest、provider_key_version；
- guardian_account_ref、claimant_account_ref；
- actor_id (legacy)、subject_id (client/legacy)；
- created_by_account_id；
- policy_release_ref / consent_version / eligibility_version / resource_version字段组。

**影响：** 不能证明AUTH01—AUTH04、M02/HFG的身份字段在API、领域模型、数据库、事件Envelope和可信上下文中使用同一映射。尤其不能据此开始旧actor_id/subject_id迁移。

**建议：** 不要求把所有字段都新增为持久化列；要求每个CR-033字段都在唯一Crosswalk中获得明确处置：CANONICAL_FIELD / INTERNAL_FK / TRUSTED_CONTEXT_ONLY / DERIVED / LEGACY_UNRESOLVED / NOT_APPLICABLE / CR_REQUIRED。每个处置必须有Owner、来源Port、物理映射、信任规则、测试ID和CR状态。

**级别：P0，CR-M01-033关闭阻断。**

### P0-A03｜FactSnapshot在CR-032与ownership_registry中的规范状态不一致

**证据：**
- CR-FACT01-032 V1.1候选修订版[B21 R13]：FactSnapshot/FactSnapshotItem描述为M02 FACT05候选、OWNED (candidate)；
- 同文件后续说明FACT05 Owner仍待签核；
- ownership_registry.json：FactSnapshot的normative_status为OWNER_DECISION，authoritative_write_owner为M02/FACT05 candidate。

**影响：** 同一个对象同时出现“候选已归属M02”和“Owner决策未完成”两种状态。实现者可能把候选Owner当成已冻结权属。

**建议：**
- M02/FACT05 Owner明确选择OWNER_DECISION或OWNED_CANDIDATE；
- 同步CR-032、ownership_registry、Manifest、FactSnapshot Port及M17测试；
- 未签核前不创建正式FactSnapshot表/API/迁移。
  
**级别：P0，CR-032关闭阻断。**

### P0-A04｜M11DomainSection存在Python模型与SQL字段差异

**证据：**
- core_schemas.py的M11DomainSection字段：domain_code、applicability、capability_contract_ref、action_refs、reason_code；
- core_contracts.schema.json对应定义没有required_roles；
- core_contracts.sql的m11_plan_domain_sections另有required_roles text[] NOT NULL；
- M17 ReviewWorkItem模型也有required_roles，M17负责实际审核队列和资质匹配。

**影响：**
- SQL字段没有对应的M11DomainSection公共/内部Schema字段；
- 尚不清楚该字段是M08规则产生的计划快照、M11持有的计划属性，还是M17审核工作项的派生副本；
- 若两个表保存同一语义，可能出现两份角色要求不一致。

**建议：**
1. 明确required_roles的语义Owner和来源；
2. 如果是M08输出快照，记录M08 receipt/version来源及不可变规则；
3. 如果是M11计划章节字段，补充M11模型/Schema和测试；
4. 如果只属于M17工作项，评估从M11表移除的CR；
5. 明确M11保存快照与M17工作项复制之间的版本一致性规则。

**级别：P0，M11/M17合同冻结阻断。**

### P0-A05｜M11单数Capability引用不能直接承载MEDINFO与CARE两个独立能力

**证据：**
- M11DomainSection.capability_contract_ref为单个OpaqueValue；
- SQL列capability_contract_ref为单个text；
- A02已有DOM-MEDINFO、DOM-CARE两个Domain Capability候选映射到M11 MEDICAL_COLLABORATION。

**影响：** 若直接把两份独立能力动作拼进一个章节，M11无法表达各自来源、ScopeGrant、动作集合和版本；若覆盖其中一个，另一来源丢失。

**建议只允许二选一：**
1. M11 Owner批准一个组合CapabilityContract，明确来源引用、动作去重、ScopeGrant、责任边界和版本；或
2. 提交CR支持多Capability引用，更新M11模型、JSON Schema、SQL、API、Crosswalk和测试。

未批准前不得把两个能力的动作静默合并。GASTROINTESTINAL/LIFE_STAGE没有已注册动作时也不得由LLM补造。

**级别：P0，M11章节契约冻结阻断。**

### P0-A06｜M04任务运行对象尚无完整持久化映射

**证据：**
- M04 V1.2将TaskPlanVersion、PlanNode/DAG、ActionDecision、ExecutionAttempt、TaskCheckpoint列为M04运行对象；
- DEV05任务书明确M04是TaskCheckpoint内容和业务语义唯一Owner；
- 当前SingleSource仅有m04_tasks、m04_clinical_hypotheses、m04_hypothesis_evidence、m04_tool_invocations、m04_pathway_hypothesis_assessments等候选对象；
- m04_tasks只有checkpoint_ref、checkpoint_hash指针，没有可定位的TaskCheckpoint内容Schema/Store；
- 当前Manifest没有TaskPlanVersion、PlanNode、ActionDecision、ExecutionAttempt、TaskCheckpoint对应的正式模型集合；
- M04-CR-06仍待批准。

**影响：** 不能确定任务计划/DAG/Attempt/Checkpoint到底存在哪里、如何CAS、如何恢复、如何与Worker Lease和M04 task_version绑定。不能把DEV05 Lease当作M04业务Checkpoint，也不能临时创建第二套任务表。

**建议：**
- M04 Owner提交CR-06，逐对象选择：SingleSource表、M04专属对象存储、或经批准的其他持久化Port；
- 为每个对象明确唯一Owner、schema/version/hash、幂等键、CAS、读写Port、保留策略、迁移Owner和测试；
- DEV05只保存Lease/Fencing/Worker DLQ及Checkpoint引用指针，不拥有Checkpoint正文或AgentTask状态。

**级别：P0，M04/DEV05正式编码阻断。**

### P0-A07｜DEV05候选Worker对象未进入SingleSource Owner注册

**证据：**
- DEV05候选规格提出m00_worker_leases和m00_worker_dead_letters；
- 当前ownership_registry的M00记录只有DEV04 Event Identity/Outbox/Inbox和DEV06 Audit Log；
- 当前SingleSource SQL没有上述DEV05表；
- DEV05文件明确其仍需M00-DEC-03、M00-DEC-04、M04-CR-06等前置审批。

**影响：** Worker Lease、Fencing、Worker DLQ与DEV04 Event DLQ边界虽在文档中描述，但未进入统一Owner/迁移/权限注册表。

**建议：** 在DEV05 CR批准后，将Lease、Worker DLQ及相关索引/状态/权限加入SingleSource和ownership_registry；明确Worker Lease的M00 Owner、M04 WorkProvider/CheckpointStorePort边界。不得在M00创建m00_task_checkpoints、m00_execution_attempts或m00_agent_tasks。

**级别：P0，DEV05实现前置阻断。**

### P0-A08｜AUTH03 Consent兼容门禁与SingleSource候选DDL存在冲突

**证据：**
- AUTH03任务书要求先核对Slice0既有m01_consents、m01_subject_grants真实结构，批准兼容路线；其候选条款要求在兼容CR批准前不定义Consent物理主表的可执行CREATE；
- 当前core_contracts.sql已含CREATE TABLE m01_consents；
- 当前ownership_registry登记m01_consents，但没有m01_subject_grants对象；
- AUTH03候选ConsentRecord语义还包括确认者/代表资格、证明引用/哈希、法律依据、告知版本等，而当前SQL候选表主要是grantee、purpose、scope、version、status、policy/eligibility引用和有效期。

**影响：** 候选新库DDL与旧库兼容要求可能被误当成同一迁移方案；也无法证明ConsentRecord逻辑契约与物理列完整映射。

**建议：**
1. 明确core_contracts.sql中的m01_consents仅为隔离合成Schema示例，还是未来正式候选物理结构；
2. 将旧库m01_consents/m01_subject_grants真实结构、Alembic heads、数据兼容与迁移路线独立盘点；
3. 在CR批准前禁止对任何既有库执行此CREATE或迁移；
4. 明确Consent证明/确认/法律依据等字段由哪一对象/Store/Port保存，不得遗漏或重复。

**级别：P0，M01身份授权与迁移阻断。**

### P0-A09｜M16检索扩展入口在README与M16规格中不一致

**证据：**
- SingleSource Manifest同时列出retrieval_extensions.sql与m16_retrieval_extensions.sql；
- SingleSource README称retrieval_extensions.sql为检索扩展独立门禁；
- M16规格明确m16_retrieval_extensions.sql是新正式表的隔离索引入口，旧retrieval_extensions.sql只对应旧候选表，不应把两者同时当作新检索入口；
- m16_retrieval_extensions.sql创建m16_embedding_profiles和m16_chunk_embeddings，旧脚本对m16_knowledge_chunks增加embedding列并创建旧索引。

**影响：** 执行者可能选择错误脚本，在旧候选表与新Canonical Chunk结构之间形成双套检索入口或索引路径。

**建议：**
- 在Manifest给SQL文件增加execution_status：CANONICAL / LEGACY_REFERENCE_ONLY / BUILD_FRAGMENT / OPTIONAL_EXTENSION；
- README明确新合成环境只按M16 Owner批准的Canonical路径执行；
- 旧脚本保留作历史参考，但默认不可执行；
- 由M16 Owner核对旧表、Canonical表、RAG Eligible View和embedding profile的唯一关系；
- 执行前必须有隔离PG16、扩展版本、namespace、模型版本和维度门禁。

**级别：P0，M16扩展部署/检索合同阻断。**

## 4. P1级发现与需要明确的边界

### P1-A10｜默认分区表没有独立Owner条目

core_contracts.sql创建：
- m00_outbox_default PARTITION OF m00_outbox
- m00_audit_log_default PARTITION OF m00_audit_log

ownership_registry登记了父表m00_outbox/M00-DEV04和m00_audit_log/M00-DEV06，但没有两个默认分区子表记录。

这可能是合理的父表Owner继承，而不是新的业务Owner。建议在Registry规则中明确：分区子表继承父表的authoritative_write_owner、migration_owner、RLS与保留策略；静态校验验证父子关系。不要因此建立第二Owner。

### P1-A11｜M02/FACT05投影与M03用户读投影需要稳定区分

CR-032中的PersonProfileProjection是M02/FACT05候选投影；SingleSource还定义M03PersonProfileProjection和M03投影字段映射。两者可以是不同层级，但必须使用不同canonical_object_id，明确：
- M02/FACT05负责用途/范围/版本绑定的事实快照或投影；
- M03负责可重建的用户档案/趋势读投影；
- M03不能写M02事实或M11目标/计划；
- 每个字段都必须保留源Owner、source_ref/version、Guard和失效重建规则。

m03_projection_field_map.json目前列出11个字段，并明确仍有display_name、contact、GuardianQualification精确旧列、沟通偏好和PersonStateSnapshot等未决项。未映射字段不得进入规范性投影。

### P1-A12｜M16旧对象的Legacy/Canonical生命周期没有在Owner Registry中充分表达

ownership_registry仍将m16_knowledge_chunks、kg_nodes、kg_edges登记为M16/KNOW的OWNED_CANDIDATE；同时也登记新Canonical对象m16_kb_canonical_chunks、m16_kg_nodes、m16_kg_edges以及只读投影。

需要由M16 Owner明确旧对象究竟是活动写入对象、只读兼容对象、归档对象还是迁移输入；不能仅靠名字含legacy推断。Registry应表达旧对象的写入是否冻结、允许读取的角色、迁移结束条件和下线条件。

### P1-A13｜GoalVersion等逻辑对象与物理表对象的normative_status需要统一解释

ownership_registry同时存在：
- GoalVersion（M11，REFERENCE_ONLY）；
- m11_goal_versions（M11，OWNED_CANDIDATE）；
- CR-032又明确GoalVersion唯一归M11。

这可能是逻辑引用对象与物理权威表的两层命名，但REFERENCE_ONLY容易被误解为“该业务对象不由M11拥有”。建议为逻辑对象和物理持久化对象分配不同canonical_object_id，并明确REFERENCE_ONLY是“本模块引用他人对象”还是“该行仅作为别名/引用”。

### P1-A14｜M01 AUTH04传播对象尚未与DEV04 Envelope及SingleSource形成完整映射

AUTH04候选规格提出PropagationRun/DeliveryReceipt等传播记录；当前ownership_registry主要登记authorization_barriers和cancellation_signals，DEV04事件目录仍只有测试事件。正式传播对象、事件、消费者ACK和撤权高水位必须通过M01/M00联合CR映射，不能把DEV04测试事件当作业务撤权链已完成。

## 5. 工具链与测试覆盖差距

### 5.1 当前生成器的真实职责

generate_contracts.py目前：
- 从core_schemas.py生成JSON Schema；
- 从Python PEV_EDGES生成并替换SQL中的PEV守卫区块。

它**没有**执行：
- Manifest模型集合与Python类集合全量核对；
- ownership_registry统一字段/Owner唯一性校验；
- SQL表、分区、视图与Owner交叉映射；
- Python模型字段与SQL列字段级Crosswalk；
- Port/API/Event Schema引用完整性；
- CR批准状态与migration白名单校验；
- M04/DEV05/M05/M11/M16跨模块对象映射。

README也说明SQL与Python存在物理列、服务端字段和Port差异，需要field_crosswalk与检查报告核对。因此不能把现有生成器描述成已经完成全局SingleSource一致性验证。

### 5.2 当前测试覆盖边界

- test_core_contracts.py验证Pydantic行为、Router、PEV、预算、调用哈希、TTL、T1激活等，但不读取ownership_registry或Manifest进行Owner检查。
- test_deep_patches.py验证部分模型、算法和SQL片段，不做全量字段Crosswalk。
- test_m16_m03_contracts.py中的test_field_crosswalk_matches_python只验证M03的11项投影字段映射与M03_FIELD_SOURCES一致，不是全局SQL/Owner/Port Crosswalk。
- 当前M17评测设计测试也不替代P0-A对象权属测试。

**已新增只读校验器V0.1：** `04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/validate_contract_crosswalk.py`，并新增18项单元测试与GitHub Actions工作流。V0.1读取Manifest、Registry、CR-033原始XLSX、CR-032/AUTH03/DEV05原始DOCX、Pydantic/JSON Schema、SQL及M04/M11/M16相关规格，输出机器可读差异报告；只读运行，不自动改写Owner、DDL或字段映射。

最新已核验CI运行18/18测试通过；静态诊断报告整体为FAIL，准确暴露现有契约差异。V0.1只覆盖首轮P0-A01至P0-A09静态检查；全量Port/Event Crosswalk、分区继承、迁移白名单、变更影响分析及P0A-13至28完整验收仍未实现/未运行，不能视为全局验收完成。

## 6. P0-A修复/裁决顺序

| 顺序 | 工作 | 需要参与Owner | 放行结果 |
|---|---|---|---|
| A0 | 重新固定main commit、文件hash、Alembic heads和DDL文件清单 | M00/架构 | 基线报告 |
| A1 | 补齐ownership_registry结构字段及分区继承规则 | M00及所有对象Owner | Registry结构一致 |
| A2 | 对齐CR-032对象状态：FactSnapshot、FactRelation、PersonStateSnapshot、GoalVersion | M02/FACT01/02/04/05、M11、M04 | CR-032字段级裁决 |
| A3 | 对齐CR-033 22个字段/字段组与SingleSource Crosswalk | M01 AUTH01—04、M02、M00 | CR-033字段级裁决 |
| A4 | 冻结M04 TaskPlan/DAG/Attempt/Checkpoint持久化Port | M04、M00 DEV05、M05 | M04-CR-06 |
| A5 | 冻结DEV05 Lease/Worker DLQ对象与M00 Owner/迁移映射 | M00 DEV05、M04 | DEV05 CR/ADR |
| A6 | 裁决M11DomainSection.required_roles与Capability基数 | M11、M17、M08、A02 | M11 CR |
| A7 | 裁决AUTH03 Consent物理表与旧表兼容 | M01 AUTH03、M00、数据Owner | Consent compatibility CR |
| A8 | 裁决M16新旧检索扩展入口及Legacy表生命周期 | M16、M00、M17 | M16 extension CR/manifest |
| A9 | 建立全局Contract Crosswalk Validator和负向静态测试 | M00、QA、各模块Owner | V0.1已交付；完整全局静态验收仍待补齐 |

A2/A3/A4/A6/A7/A8未批准前，不得把候选字段或候选表写入正式数据库迁移。

## 7. P0-A新增/强化验收矩阵

以下P0A-13至P0A-28验收场景仍为设计项/NOT_RUN。V0.1另有18项单元测试已在GitHub Actions执行并通过；这18项不替代本矩阵全部验收：

| ID | 验收场景 | 通过标准 |
|---|---|---|
| P0A-13 | Registry记录结构 | 98条对象记录全部具备统一字段；null与缺失严格区分 |
| P0A-14 | Owner唯一性 | 权威对象唯一写入Owner；投影字段逐源追溯 |
| P0A-15 | CR-033字段覆盖 | 22个字段/字段组逐项映射或明确排除原因；无未处置字段 |
| P0A-16 | CR-032状态一致性 | FactSnapshot/FactRelation/PersonStateSnapshot/GoalVersion跨文件状态一致 |
| P0A-17 | M11模型/SQL映射 | required_roles有明确来源、Owner、模型字段或明确server-only处置 |
| P0A-18 | M11 Capability基数 | MEDINFO/CARE采用批准组合合同或批准多引用Schema；无静默拼接 |
| P0A-19 | M04持久化 | TaskPlanVersion、PlanNode、ActionDecision、ExecutionAttempt、TaskCheckpoint逐项定位到批准Port/Store |
| P0A-20 | DEV05持久化 | Worker Lease、Worker DLQ、Fencing、Checkpoint pointer有唯一Owner及迁移/权限映射 |
| P0A-21 | AUTH03 Consent兼容 | 旧表结构、候选DDL、ConsentRecord字段和迁移路线获得CR批准 |
| P0A-22 | M16扩展脚本 | 只允许唯一Canonical脚本进入部署流程；Legacy脚本不可误执行 |
| P0A-23 | 分区Owner继承 | 两个默认分区的Owner、RLS、迁移、保留规则由父表继承且可静态验证 |
| P0A-24 | 全局字段Crosswalk | 所有公共模型、持久化对象、SQL列、Port/Event字段可双向定位或有显式差异状态 |
| P0A-25 | 生成器负向验证 | 人为删除Owner字段、改错SQL列、加入未批准CR或重复权威Owner时，静态检查失败 |
| P0A-26 | 变更影响分析 | Schema/SQL/Port/Event/Owner任一变更能定位受影响模块、测试、CR和迁移 |
| P0A-27 | M16 Legacy边界 | Legacy与Canonical对象读写权限、迁移/下线状态明确，无第二知识权威 |
| P0A-28 | 业务事件依赖映射 | 事件源Owner、M00 Event Catalog、消费者和依赖失效测试均有批准引用 |

P0A-01至012继续保留，不以新增编号覆盖原用例。所有测试均应在隔离合成仓库/数据库环境执行；PG16部分未运行时不得宣称通过。

## 8. 明确禁止的“快捷修复”

1. 不把31条缺失projection_writer字段直接批量填成某个模块，必须先由Owner确认。
2. 不把CR-033的14个缺失字段直接全部新增为数据库列；先判断是可信上下文、内部FK、Port字段、派生字段还是历史字段。
3. 不把FactSnapshot状态从OWNER_DECISION直接改成OWNED；必须CR签核。
4. 不把required_roles简单复制进M11 Pydantic模型而不确定来源Owner。
5. 不把DOM-MEDINFO和DOM-CARE两个能力直接拼进一个字符串或数组。
6. 不在未批准CR-06前新建第二Checkpoint/Task表。
7. 不在旧库直接执行候选CREATE TABLE m01_consents。
8. 不同时把retrieval_extensions.sql与m16_retrieval_extensions.sql当作新检索入口。
9. 不为两个分区子表新建业务Owner。
10. 不将静态测试PASS解释为PG16、集成或临床安全PASS。

## 9. 最终放行裁决

**当前P0-A状态：HOLD / CR_REQUIRED / NOT_READY_FOR_CODEX_IMPLEMENTATION。**

允许：
- 只读仓库核对；
- 完成Canonical Object Crosswalk；
- 修订候选文档；
- 生成CR草案；
- 完全合成数据的静态合同测试；
- 对生成器增加只读验证能力。

不允许：
- 修改main；
- 合并未审批Schema/DDL；
- 执行生产或既有数据库迁移；
- 接入真实身份Provider、真实患者资料或生产MCP；
- 把未批准对象视为正式Owner合同；
- 将NOT_RUN/SKIP/BLOCKED改写为PASS。

**P0-A只有在CR-032/033及相关模块CR获得正式签核、Owner Crosswalk完整、静态验证器通过、PG16隔离验收完成后，才可建议进入P0-B/P0-C的正式契约冻结。**


## 10. P0-A逐项整改执行入口（2026-11-04）

本报告记录首轮main静态审查证据和9项P0差距，不作为逐项修改的唯一执行台账。整改决议、可直接修改范围、Owner待决事项、CR门禁、目标文件及关闭证据统一见：

- [06_P0-A逐项决议与文件修改清单_V1.0.md](./06_P0-A逐项决议与文件修改清单_V1.0.md)

本报告中的审查发现不因新增清单而自动关闭；所有未运行测试继续保持NOT_RUN，所有未批准Owner/CR继续保持OPEN或HOLD。