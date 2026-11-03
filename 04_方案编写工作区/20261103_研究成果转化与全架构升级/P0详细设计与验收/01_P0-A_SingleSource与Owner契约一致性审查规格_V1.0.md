# P0-A｜SingleSource、模块Owner、Port与字段契约一致性审查规格

**版本：V1.0｜2026-11-03｜状态：S1_DESIGN_CANDIDATE / NOT_APPROVED**  
**目的：** 在任何新Schema、DDL、API、事件或数据库迁移之前，证明每个业务对象只有一个权威Owner，且跨层字段、状态、事件和测试可以双向追溯。

---

## 1. 设计目标

建立一套可重复执行的“契约一致性核对”流程，覆盖：

1. 模块职责与唯一权威写入Owner；
2. formal_slice与跨模块读写Port；
3. Python/Pydantic模型；
4. JSON Schema；
5. SQL表、列、约束、索引和分区；
6. 逻辑对象、DTO、投影、派生值和外部回执；
7. Event Envelope、事件类型、消费者与Owner；
8. API字段、身份语义、权限和Consent；
9. 既有验收ID、合成Fixture和独立断言；
10. migration owner、迁移白名单、CR/ADR和审批证据。

P0-A不要求每个Pydantic模型都有数据库表，也不要求每张SQL表都存在同名Pydantic类。必须先确定对象类型和权威语义，再判断它是否应持久化。

## 2. 当前基线状态裁决

### 2.1 SingleSource不是已批准生产基线

main中当前SingleSource为1.4.0-candidate.2 / PROPOSED_NOT_APPROVED。Manifest仍列出CR-FACT01-032与CR-M01-033为OPEN_NOT_APPROVED。

CR-FACT01-032 V1.1候选修订仍标记PROPOSED/OPEN/NOT_APPROVED/NOT_READY_FOR_CODEX；其提案指出V1.3.1是当前已采纳总体参考基线，但正式冻结签核记录仍待核验。V1.4-P0不能因版本号较新自动替代当前基线。

CR-M01-033 V1.0同样为PROPOSED/OPEN/NOT_APPROVED/NOT_READY_FOR_CODEX，不能把其中候选字段直接写成正式API或DDL。

因此P0-A必须保留三个不同状态：
- 当前已采纳参考基线；
- 候选SingleSource合同；
- 尚未批准的CR/Owner决议。

不得把它们合并成“已冻结V1.4”。

### 2.2 静态盘点基准

| 项目 | main静态盘点结果 | 核对要求 |
|---|---:|---|
| Manifest模型 | 94 | 与Python源模型逐项对照 |
| Python模型 | 94个Manifest模型可在core_schemas.py + deep_patch_models.py联合找到 | 区分业务模型与辅助基类/内部定义 |
| core_contracts.sql CREATE TABLE | 85 | 另有2个M16可选扩展表，跨DDL脚本合计87；未代表PG16已部署 | 识别分区父表、默认分区、视图、兼容表 |
| ownership_registry对象 | 98 | 区分权威实体、引用对象、投影、概念别名、Owner决议 |
| M05持久化对象 | 0 | 当前Native Registry首期采用版本化manifest；不代表M05不需要Receipt契约 |

所有数字必须由Codex从实际分支重新生成，不能硬编码为长期常量。

## 3. 契约分类体系

每个对象必须且只能选择一个主要类别：

| object_kind | 语义 | 必须有的证据 |
|---|---|---|
| AUTHORITATIVE_ENTITY | 有唯一Owner的权威业务实体 | authoritative_write_owner、formal_slice、存储或Port |
| APPEND_ONLY_LEDGER | 不可变事实/审计/回执记录 | 唯一Owner、幂等键、保留与访问策略 |
| VALUE_OBJECT | 不独立持久化的结构化值 | 所属Owner、父对象/调用上下文 |
| REQUEST_DTO | 一次调用的请求合同 | 调用者、输入校验、可信字段来源 |
| RESPONSE_DTO | 一次调用的响应合同 | 产生者、结果可信度和回执引用 |
| READ_PROJECTION | 可重建读模型 | projection_writer、源Owner、失效/重建规则 |
| DERIVED_ARTIFACT | 由权威输入计算出的结果 | 算法版本、输入hash、计算回执 |
| EVENT_ENVELOPE | 可靠事件外壳 | M00事件合同、源Owner和消费者 |
| CONFIG_MANIFEST | 版本化配置清单 | Owner、版本、hash、发布/撤回 |
| TEST_ONLY | 只用于合成测试 | 隔离域、真值隔离、禁止生产使用 |
| OWNER_DECISION | 尚未决定归属 | 阻止正式Schema/DDL/API/迁移 |

禁止用“模型类存在”推断其已是权威持久化对象；也禁止用“SQL表存在”推断其已经获得正式Owner签核。

## 4. 必须生成的统一交叉映射

P0-A最终应生成P0A_Contract_Crosswalk候选资产（JSON/CSV均可，后续由Owner决定正式格式），每一行至少包含：

- canonical_object_id；
- canonical_name与别名；
- object_kind；
- module_owner；
- formal_slice；
- authoritative_write_owner；
- projection_writer；
- read_contract_owner；
- migration_owner；
- Pydantic模型名；
- JSON Schema $id / definition path；
- SQL schema/table/column/constraint；
- API字段名及领域类型；
- source-of-truth字段与可信来源；
- 对应Port；
- Event type/schema version；
- 相关测试ID；
- CR/ADR引用；
- approval_status；
- mismatch_code；
- disposition：MATCHED / INTENTIONAL_DIVERGENCE / OWNER_DECISION / CR_REQUIRED / MISSING_EVIDENCE。

### 4.1 不做错误的一对一映射

- 一个请求DTO可以对应多个Owner Port，不代表它拥有数据库表。
- 一个SQL表可被多个模型投影读取，但只有一个权威写入Owner。
- 一个投影可以拥有自己的派生存储，但不能取得源字段的权威写入权。
- 一个事件Envelope不等于业务事件Payload。
- 一个引用ref不等于源对象副本。
- 一个模型的字段名和SQL列名不同，必须由明确Crosswalk解释，不允许猜测性同义映射。

## 5. 关键模块交叉审查矩阵

| 模块 | 权威职责 | 当前已有候选证据 | P0-A重点核对 |
|---|---|---|---|
| M01/AUTH01-04 | 身份、Subject、Actor、Principal、Session、关系、Consent、Policy、授权和撤权 | m01_accounts、m01_subjects、m01_consents、m01_authorization_barriers、m01_cancellation_signals | CR-033字段语义、TrustedPrincipal条件字段、resource_owner_ref命名、跨来源版本域、撤权Port |
| M02/FACT01/02/04 | 健康事实、HFG、事实生命周期和冲突资格 | m02_health_facts、m02_fact_heads、m02_fact_lifecycle_events、HFG与冲突表 | CR-032对象归属、FactRelation分层、事实来源字段、FACT05投影边界 |
| M03 | 个人档案与趋势只读投影 | M03PersonProfileProjection、m03候选投影 | 源Owner逐字段引用、投影可重建，不形成第二事实主库 |
| M04 | GoalContract、AgentTask、TaskPlanVersion、DAG、ActionDecision、Attempt、Checkpoint、假设和唯一工具调用账本 | m04_tasks、m04_clinical_hypotheses、m04_hypothesis_evidence、m04_tool_invocations、m04_pathway_hypothesis_assessments | 逻辑运行对象与SingleSource/DEV05实际持久化位置逐项追溯；不能漏项或重复建设 |
| A02 | 动态领域能力、分析能力和共享循证能力组织 | V0.2版本化能力清单；ClaimSpec/EvidenceBriefView为请求/派生投影 | 八个domain_id保持不变；不新增第三主Agent、不创建平行持久化表 |
| M05 | Native Tool/MCP Registry、Binding、执行网关、Receipt、对账 | V0.1候选规格；当前不在ownership_registry建立M05持久化表 | Receipt完整Schema缺失；确认M05逻辑Owner和持久化位置CR；不建立第二调用账本 |
| M08 | 确定性医疗安全规则、发布、求值、回执和撤回 | m08_rule_releases、m08_release_seals、m08_release_revocations、m08_eval_receipts等 | 规则发布与求值唯一Owner；M02/M16绑定不能复制规则权威 |
| M11 | 正式GoalVersion、HealthPlanVersion、八域章节、依赖快照、激活和SAFETY_HOLD | HealthPlanVersion、M11DomainSection、m11_plan_fact_dependencies、m11_plan_hold_events等 | capability_contract_ref单数约束、dependency_snapshot_ref完整性、正式计划唯一Owner |
| M16 | 通用医学知识、证据、图谱、隔离区、策展和KnowledgeRelease | m16_evidence_sources、m16_kb_canonical_chunks、m16_edge_evidence、m16_release_revocations等 | ClaimSpec仅请求DTO；EvidenceBriefView仅派生投影；不建第二知识库 |
| M17 | 独立技术验证、ReviewWorkItem、专业决定、资质与撤回 | TechVerificationReceipt、ReviewWorkItem、ProfessionalReviewDecision及相关候选表 | 决定与资质版本绑定；评测Judge与业务运行物理隔离 |
| M00 DEV04/05/06 | 事件投递、Worker Lease/Fencing、审计/日志/Trace/CI/CD | Outbox/Inbox/Event Envelope候选、Worker规格、AuditPort | M00不拥有业务状态；事件目录、Receipt和AuditPort不重复建账 |

## 6. 本轮已识别的确定性差距与待裁决项

### 6.1 CR-FACT01-032

1. PersonStateSnapshot在ownership_registry中为OWNER_DECISION，禁止在未批准独立业务用途前创建第二病历表、API或迁移。
2. FactRelation基础关系记录与FACT04冲突/更正/关系治理分层仍待Owner决策；未决前不冻结表/API。
3. GoalVersion权威归属M11；M02/FACT01不得创建第二GoalVersion。
4. PersonProfileProjection属于可重建投影，不因M02作为投影模块就获得源字段权威写入权。
5. 旧subject_id/actor_id必须逐表取证，不允许全库字符串替换。
6. CR-032仍需平台架构、M01、M02、M11、M04、FACT02/04/05、M17、QA和安全隐私负责人签核。

### 6.2 CR-M01-033

至少保留以下OPEN/P0决议：
- AccountRef/ActorRef/PrincipalRef条件映射；
- actor_ref不得默认等于account_ref；
- principal_ref、session_ref由可信Provider/Session Port产生；
- resource_owner_subject_ref与通用resource_owner_ref不得静默互为别名；
- 客户端subject_id、actor_id、account_id、payer字段不得成为授权事实；
- Provider身份只保留受控Provider code、HMAC digest和key version，不存原始Provider Subject ID或Token；
- 不同Owner的version只在自己的source domain比较；
- AUTH03 ConsumerGuard必须在真实读取/出站Sink前重验当前版本；
- 监护资格、关系资格和付款行为不自动产生健康数据访问权。

### 6.3 M04逻辑运行对象的持久化映射缺口

M04 V1.2声明M04拥有TaskPlanVersion、DAG、ActionDecision、ExecutionAttempt和Checkpoint；DEV05规格声明M04拥有TaskCheckpoint内容，DEV05只拥有通用Worker Lease/Fencing/Checkpoint Adapter。

但当前SingleSource 1.4.0-candidate.2的Manifest/SQL可见对象清单中，不能直接找到上述全部逻辑对象一一对应的正式模型/表。P0-A必须回到M04原始规格、DEV05正式包、当前代码仓库和迁移heads逐项定位：
- 若已有M04/DEV05候选持久化合同，引用它；
- 若由文件/对象存储承载，明确Port、版本、hash和恢复语义；
- 若确实缺失，形成CR并由M04/M00 Owner批准；
- 不得擅自新建第二Checkpoint表或把Worker Lease当成M04业务Checkpoint。

### 6.4 M05当前没有持久化对象

当前M05 V0.1明确首期Native Registry使用版本化manifest；SingleSource中没有M05ToolRegistry/MCPServerRegistration/MCPToolBinding/M05ToolExecutionReceipt模型或表。Receipt是明确的契约缺口，但不能用“先建表”代替CR。P0-B负责形成完整候选契约和存储决议。

### 6.5 A02/M16逻辑对象

- DomainCapabilityContract、Domain Registry、AnalysisCapability Registry和CapabilityScopeGrant当前是版本化配置清单，不是SingleSource持久化模型。
- ClaimSpec是任务级查询请求DTO。
- EvidenceBriefView是由M16权威对象派生的只读展示投影。
- 不创建EvidenceClaim/EvidenceBrief持久化表，不创建第二套EvidenceRelease。
- M16知识发布仍使用knowledge_release_ref/graph_release_ref，不新增evidence_release_ref。

### 6.6 M11章节引用基数冲突

当前M11DomainSection只有单数capability_contract_ref。DOM-MEDINFO与DOM-CARE都候选映射MEDICAL_COLLABORATION，不能把两个独立契约动作直接拼进同一章节。

只允许两条路径：
1. M11 Owner批准一个明确的组合CapabilityContract，列出两个来源、组合规则、动作去重、ScopeGrant和责任边界；
2. 提交CR支持多Capability引用，并更新SingleSource/Schema/SQL/API/测试。

未批准前不得双写两个动作来源。DOM-ENV如无已定义计划字段，只能作为受控跨章节约束，不写入未定义JSON字段。

### 6.7 M00业务事件尚未注册

DEV04候选event-catalog当前只有m00.test.echo测试事件；文件明确说明consent.revoked、fact.accepted等业务事件未注册。Event Envelope也是候选合同，M00-DEC-04尚待批准。

P0-A只负责确认事件Owner、字段和契约差异；实际事件类型及消费者由P0-C形成候选CR。不得把M00测试事件当成生产业务事件已就绪。

## 7. 静态核验与可复现检查

### 7.1 只读盘点

Codex先记录：
- repository、branch、HEAD commit；
- 相关文件SHA；
- SingleSource contract_version/status；
- Manifest模型、Python模型、SQL表、ownership_registry对象数量；
- Alembic heads、迁移文件、当前数据库版本（若无真实PG16，标NOT_RUN）；
- 既有CR/ADR状态和审批证据；
- 现有Port、API、事件、权限和测试引用。

### 7.2 可复现命令

从20261102_架构优化升级与模块补齐工作区根目录运行，使用锁定Python环境：

    python .\00_统一代码契约_SingleSource\generate_contracts.py
    python -m unittest discover -s .\tests -p 'test_*.py' -v

生成器从Python源生成JSON Schema与SQL中的PEV守卫；不得手工维护第二份状态边。执行前先记录工作树状态和源文件hash，生成后检查差异。该命令不连接真实数据库、模型API或真实用户。

### 7.3 不得将静态检查冒充以下验收

- PG16真实迁移、RLS、并发、锁、事务；
- 真实M01认证与AUTH03/04撤权；
- M00 Outbox/Inbox跨进程事件投递；
- M04/DEV05 Worker故障恢复；
- M05外部工具副作用对账；
- M17四角色隔离及Agent E2E；
- 医学专业Owner签核。

## 8. P0-A独立验收矩阵

| ID | 验收场景 | 通过标准 | 失败判定 |
|---|---|---|---|
| P0A-01 | Manifest模型映射 | 94个当前候选模型逐项分类，模型/Schema定义均可定位 | 任一模型无来源或状态不明 |
| P0A-02 | SQL表归属 | 每张表、分区、视图和兼容对象有唯一Owner或明确技术Owner | 无Owner表、重复权威写入 |
| P0A-03 | Owner完整性 | 每个权威对象只有一个authoritative_write_owner；投影字段逐源标注 | 两个模块均可权威写同一对象 |
| P0A-04 | DTO/投影分类 | 无表DTO、派生投影、测试对象均标记正确，不强制造表 | 将DTO误建成权威表或投影写源字段 |
| P0A-05 | 身份字段 | CR-033未决字段保持OPEN并阻断相关API/DDL | 客户端字段可覆盖TrustedContext |
| P0A-06 | 事实与目标归属 | CR-032未决项不擅自定案；GoalVersion归M11 | M02写GoalVersion或PersonStateSnapshot未经批准建表 |
| P0A-07 | M04/DEV05映射 | TaskPlanVersion/DAG/Attempt/TaskCheckpoint逐项找到真实候选Port/存储或CR | 将DEV05 Lease误作M04业务Checkpoint |
| P0A-08 | M05对象边界 | Registry保持manifest；Receipt进入独立CR，不产生第二调用账本 | M05写m04_tool_invocations |
| P0A-09 | M11章节映射 | capability_contract_ref单数冲突明确HOLD，未批准前不合并动作 | MEDINFO/CARE动作被静默拼接 |
| P0A-10 | 事件目录 | 业务事件全部有源Owner、Schema版本、CR和消费者；未批准仍不注册 | 测试事件被宣称为生产事件 |
| P0A-11 | 双向追溯 | 每个Schema/字段/表/Port/事件/测试可双向定位 | 只有文档单向引用或引用失效 |
| P0A-12 | 负向权限 | 非Owner写入、跨Slice DDL、客户端伪造身份全部被拒绝 | 发生部分写入、事件或外部副作用 |

所有P0A用例初始状态为NOT_RUN。文档完成不能自动改为PASS。

## 9. 交付与Owner签核清单

必须由下列Owner确认其权威边界和对应Port：
- 平台总架构负责人：唯一总体基线、模块边界和CR顺序；
- M00：SingleSource、迁移、事件、审计与技术Owner；
- M01/AUTH01—04：身份、授权、撤权和可信上下文；
- M02/HFG：事实、冲突、生命周期和FACT05投影；
- M04：任务、计划草案、假设、DAG、Checkpoint、预算和调用账本；
- M05：ToolBinding、执行回执、对账和工具生命周期；
- M08：安全规则、发布和求值；
- M11：正式计划、依赖快照、章节引用和激活；
- M16：知识、证据、图谱、Release/Revocation；
- M17：专业决定、资质、技术验证和评测；
- QA/安全/隐私：双向追溯、最小披露、负向测试和数据留存。

**P0-A放行条件：交叉映射完整 + CR状态真实 + Owner签核证据齐备。任何未决项保持OPEN/HOLD，不得以默认值静默通过。**

## 10. 明确禁止

- 不修改main；
- 不在Owner未批准前修改SingleSource模型、SQL、JSON Schema或ownership_registry；
- 不执行数据库迁移；
- 不把候选文档当正式批准；
- 不新增第二事实库、第二知识库、第二调用账本、第二审计链或第二Worker；
- 不把未决字段重命名后宣称冲突消失；
- 不使用真实用户数据做验收。

## 11. main分支第一轮深度审查结果

已形成独立审查报告：  
05_P0-A_main分支深度审查与差距裁决报告_V1.0.md

该报告以main commit 4ef5a09395234a21982a2cdf2730411044ac6700为基线，完成了Manifest、JSON Schema、Python模型、SQL DDL、ownership_registry、CR-032/033、M01 AUTH03/04、M04、M05、M00 DEV05、M11、M16和现有静态测试结果的交叉核对。

首轮确认的P0问题包括：
1. ownership_registry有31条对象记录缺少projection_writer键；
2. CR-033的22个字段/字段组与SingleSource identity_field_crosswalk仅8项精确重合，14项未找到精确处置；
3. FactSnapshot在CR-032与ownership_registry中的normative_status不一致；
4. M11DomainSection模型缺少SQL required_roles字段的来源/映射合同；
5. M11单数capability_contract_ref不能直接承载MEDINFO/CARE两个独立能力；
6. M04 TaskPlan/DAG/ActionDecision/ExecutionAttempt/TaskCheckpoint缺完整持久化映射；
7. DEV05 Worker Lease/Worker DLQ未进入SingleSource Owner注册；
8. AUTH03 Consent兼容门禁与core_contracts.sql候选m01_consents DDL存在文档冲突；
9. M16新旧检索扩展入口在README/Manifest/M16规格间不一致。

P1还包括默认分区Owner继承规则、M02/FACT05与M03两层投影区分、M16 Legacy对象生命周期和GoalVersion逻辑对象分类等。

审查报告将P0A验收扩展为P0A-13至P0A-28。原P0A-01至012继续保留。所有新增测试均为NOT_RUN；不得据静态文档检查改写为PASS。

**状态：SPEC_WRITTEN / MAIN_STATIC_REVIEW_COMPLETED / OWNER_REVIEW_REQUIRED / CR_REQUIRED / PG16_NOT_RUN。**


## 12. P0-A逐项整改执行入口（2026-11-04）

9项P0问题的逐项决议、精确文件路径、Owner决策要求、CR门禁、自动化检查及关闭标准，统一见：

- [06_P0-A逐项决议与文件修改清单_V1.0.md](./06_P0-A逐项决议与文件修改清单_V1.0.md)

本规格继续作为P0-A技术审查范围与原始验收基线；新增执行清单不替代本规格，也不代表Owner签核或CR批准。P0A-01至P0A-28原编号保留。