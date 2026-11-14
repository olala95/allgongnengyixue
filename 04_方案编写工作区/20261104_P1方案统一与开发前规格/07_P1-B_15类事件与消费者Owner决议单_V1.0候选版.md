# P1-B：15类事件与消费者Owner决议单 V1.0（候选版）

**日期：2026-11-04**  
**状态：EVENT_CONTRACT_CONFLICT_DISCOVERED / OWNER_REVIEW_REQUIRED / NOT_REGISTERED / NOT_RUN**  
**项目阶段：PRE_DEVELOPMENT_SPECIFICATION_ONLY**  
**分支：p1/unified-specifications-v2**  
**数据范围：SYNTHETIC_ONLY**

## 0. 决议包目的

本文件把P0-C的15类候选事件、M00 DEV04事件Envelope/Outbox/Inbox合同、消费者扫描结果和P1-B依赖失效规则放在一起审议。目标不是把15个event_type直接塞进注册表，而是确认每类事件的权威生产者、聚合身份、版本与顺序、payload Schema、消费者Owner、M00订阅、数据库内ACK、M04提交后续处理以及缺失事件的回源方案。

**当前结论：** 15类均是P0-C候选事件，尚未在M00 DEV04业务事件注册表注册。消费者扫描只完成DEV04候选注册表和有限源规格检查，完整仓库Port/Handler/部署配置扫描尚未完成。所有消费者Owner、ReadPort、ACK合同仍未确认。

## 1. 当前真实证据

### 1.1 P0-C候选事件目录

- 候选目录状态：PROPOSED_NOT_REGISTERED。
- 候选数量：15。
- 每项payload字段type_hint均为OWNER_TO_CONFIRM。
- payload_schema_ref/schema_version尚未绑定为正式业务Schema。
- 每项source_transactional_outbox_required候选为true。
- 每项handler_external_network_allowed候选为false。

### 1.2 M00 DEV04候选注册表

文件：03_模块方案/M00_工程底座/DEV04_可靠事件/M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/event-catalog.candidate.yaml

当前只有：
- event_type：m00.test.echo；
- producer：m00-dev04-test-fixture；
- subscriber：m00.test.audit-consumer；
- environment：test-only。

该目录明确声明：业务事件不在当前目录注册；必须先取得Source Owner批准合同与CR。当前production domain event数量为0，production consumer数量为0。

### 1.3 消费者扫描状态

P0-C owner-consumer register当前状态为PARTIAL_SCAN_DEV04_CATALOG_COMPLETE_FULL_REPOSITORY_SCAN_REQUIRED：
- DEV04目录扫描：COMPLETE；
- 业务事件注册：0；
- 测试事件注册：1；
- 测试消费者：1；
- 生产消费者：0；
- 15类候选消费者均为UNVERIFIED_CANDIDATE；
- consumer_owner、read_port、ack_contract均未填写；
- 选定源规格扫描中精确P0-C事件名命中数为0；
- 全仓库Port/Handler/部署配置扫描：NOT_RUN。

不得把“DEV04目录没有业务订阅”表述成“全仓库绝对不存在消费者”；完整扫描仍待完成。

### 1.4 M00 DEV04审批门禁

M00-DEC-04 / CR-M00-DEC-04当前为DRAFT / NOT APPROVED。M00 DEV04还要求：
- G1：DEV03真实放行；
- G2：DEC-03锁/退避签核；
- G3：DEC-04事件Envelope/幂等签核；
- G4：实际数据库迁移链、旧数据和结构预检；
- G5：文件修改白名单批准。

任一门禁未通过，停留在设计/CR阶段；不得执行DDL、注册生产事件或启用真实运行时。M00 DEV04 Inbox Handler只允许数据库内副作用，不允许在Handler事务中调用外部网络、模型或其他模块的网络Port。

## 2. M00 Envelope与SingleSource候选SQL差异

### 2.1 M00 DEV04 Envelope候选字段

必填：event_id、event_type、schema_version、producer、aggregate_type、aggregate_id、aggregate_version、sequence_no、occurred_at、trace_id、payload。

可选：correlation_id、causation_id。

additionalProperties=false。payload为最多30属性的对象，事件注册表必须绑定各自payload_schema。

### 2.2 SingleSource core_contracts.sql候选事件结构

候选m00_event_identity含tenant_id、event_id、producer、payload_hash、occurred_at。

候选m00_outbox还含tenant_id、aggregate_ref、aggregate_version、event_type、schema_version、producer、aggregate_type、aggregate_id、sequence_no、trace_id、correlation_id、causation_id、payload。

这些是候选数据库存储字段，不得未经M00 Owner裁决直接加入M00 Envelope。tenant_id必须来自可信数据库/租户上下文，不允许由事件Payload或普通客户端字段决定。

### 2.3 现有候选事件触发器冲突

core_contracts.sql候选函数fm_v14.fact_emit_event()在m02_health_facts插入后调用emit_local_event，发出event_type=m02.health_fact.accepted；其payload只包含object_ref、aggregate_version、reason_code，且候选表CHECK只允许object_ref、aggregate_version、cancellation_epoch、reason_code。

但：
- M00 DEV04 event-catalog.candidate.yaml没有注册m02.health_fact.accepted；
- P0-C 15类候选事件中使用m02.fact.lifecycle_changed，并没有m02.health_fact.accepted；
- P0-C其他事件需要consent_ref、authorization_epoch、fact_version_ref、conflict_ticket_ref、release_ref、credential_ref等不同payload字段；
- 当前core_contracts.sql候选emit_local_event把sequence_no直接设为aggregate_version，未证明同一aggregate同一版本多事件时仍有严格连续、唯一sequence。

这不是已部署生产问题的断言，而是两份候选合同之间的冲突，必须由M00/M02 Owner通过CR/ADR统一；不得静默保留或自行改名。

## 3. 15类候选事件与消费者Owner决议矩阵

表中消费者只是P0-C扫描目标，不是已注册订阅。

| # | event_type | Source Owner / 权威源 | 候选消费者扫描目标 | 必须裁决 |
|---:|---|---|---|---|
| 1 | m01.authorization.barrier_raised | M01/AUTH04；m01_authorization_barriers、cancellation_signals | M02/M03 ReadPorts、M04 Task Runtime、M05 Last-Sink Guard、M11 Plan Runtime、M17 Review Runtime | 每个消费者Owner、Guard/Barrier读取方式、ACK及未ACK时Fail-Closed |
| 2 | m01.consent.revoked | M01/AUTH03/AUTH04；m01_consents、撤权传播 | M02/M03、M04、M05、M11、M17 | Consent版本与Epoch映射、撤权屏障和消费者ACK |
| 3 | m01.authorization.scope_changed | M01/AUTH02/AUTH03；关系/资格/策略/Scope变化 | M02/M03、M04、M05、M11、M17 | scope fingerprint、Epoch和资源范围变更的权威版本 |
| 4 | m02.fact.lifecycle_changed | M02/FACT01/FACT02；m02_fact_lifecycle_events、fact_heads | M03 Projection/Trend、M04 Dependency Runtime、M11、M17 | fact_ref/fact_version_ref、lifecycle_action和sequence生成 |
| 5 | m02.fact.conflict_changed | M02/FACT04；conflict_tickets/members/decisions | M03、M04、M11、M17 | conflict_ticket版本、受影响fact集合、打开/解决的语义 |
| 6 | m08.rule.release_published | M08；m08_rule_releases/seals | M04 Rule Router、M11、M17 | 发布事件是否触发重评，是否只影响要求最新Release的依赖 |
| 7 | m08.rule.release_revoked | M08；m08_release_revocations | M04 In-flight Task Runtime、M11、M17 | 撤回高水位、旧RuleReceipt阻断和消费者ACK |
| 8 | m16.knowledge.release_published | M16；m16_knowledge_releases/release_seals | M04 Evidence Retrieval、M11、M17 | 新Release发布不自动使所有旧依赖失效，须按策略判断 |
| 9 | m16.knowledge.release_revoked | M16；m16_release_revocations | M04 Retrieval Cache/Task Runtime、M11、M17 | 精确Release撤回、缓存失效和依赖闭包 |
| 10 | m16.evidence.source_withdrawn | M16；evidence_sources/curation/revocation | M04 Evidence Retrieval、M11、M17 | source_version与affected_release_refs映射 |
| 11 | m17.credential.revoked | M17；m17_credential_revocations | M11 Professional Review、M04 Task Runtime、M05 Professional Tool Guard | 凭证范围、有效时间和正在执行的专业审核/工具调用 |
| 12 | m17.review_decision.revoked | M17；m17_decision_revocations | M11 Plan Release/Execution、M04 Dependent Task Runtime、User-facing Status Projection | ReviewDecision与HealthPlanVersion精确绑定和撤回传播 |
| 13 | m05.server.paused | M05；Server Registry manifest | M04 Tool Router/Task Runtime、M00 Service Registry/Operations | Server暂停对在途Tool Invocation的阻断和恢复 |
| 14 | m05.tool_binding.revoked | M05；ToolBinding manifest | M04 Tool Router/Task Runtime、M00 Tool Registry/Audit | Binding版本、缓存失效和调用前Last-Sink Guard |
| 15 | m04.capability.release_changed | M04 Registry Owner；Domain/Analysis Capability manifest | M04 Planner/Runtime Cache、M11 Capability-dependent Plan、M17 Capability Review Evidence | 能力Release/ScopeGrant变更与当前PlanNode重审 |

### 3.1 Payload字段候选（尚未批准）

| event_type | 当前候选payload字段 |
|---|---|
| m01.authorization.barrier_raised | subject_ref, authorization_epoch, barrier_ref, scope_fingerprint, effective_at |
| m01.consent.revoked | consent_ref, consent_version, authorization_epoch, purpose_scope |
| m01.authorization.scope_changed | source_ref, source_version, authorization_epoch, scope_fingerprint |
| m02.fact.lifecycle_changed | fact_ref, fact_version_ref, lifecycle_action, decision_eligible, source_hash |
| m02.fact.conflict_changed | conflict_ticket_ref, ticket_version, state, affected_fact_refs |
| m08.rule.release_published | release_ref, manifest_hash, release_version |
| m08.rule.release_revoked | release_ref, revocation_ref, rule_high_watermark |
| m16.knowledge.release_published | knowledge_release_ref, graph_release_ref, manifest_hash |
| m16.knowledge.release_revoked | release_ref, revocation_ref, source_refs |
| m16.evidence.source_withdrawn | source_ref, source_version, affected_release_refs |
| m17.credential.revoked | credential_ref, credential_version, scope, effective_at |
| m17.review_decision.revoked | decision_ref, decision_version, plan_version_ref, revocation_ref |
| m05.server.paused | server_ref, server_version, reason_code, effective_at |
| m05.tool_binding.revoked | tool_binding_ref, binding_version, revocation_ref |
| m04.capability.release_changed | capability_ref, capability_version, release_hash, status |

所有字段类型仍是OWNER_TO_CONFIRM。每种event_type必须有独立Schema版本、required字段、类型、格式、最大长度、允许字段、拒绝字段和兼容策略；不能只依赖Envelope payload对象最大30属性。

## 4. 每类事件正式注册前的强制签核

每个event_type必须逐项补齐：

1. Source Owner与具体producer服务/模块；
2. 权威对象类型、aggregate_type、aggregate_id；
3. aggregate_version生成方；
4. sequence_no生成方与严格递增/连续语义；
5. event_type、schema_version、event级payload_schema_ref；
6. payload字段类型、允许值、隐私分类和最大长度；
7. source transaction与Outbox原子性；
8. 消费者名称、consumer Owner、实际Handler路径；
9. 每个消费者依赖的Owner ReadPort/Receipt；
10. M00 Inbox Receipt、ACK含义和失败/重试/DLQ策略；
11. 消费者订阅启用游标及历史backfill策略；
12. 事件撤回/补偿/重放语义；
13. M01/M02/M04/M05/M08/M11/M16/M17等相关Owner签核；
14. 对应CR/ADR编号、审批人、批准日期与PG16证据。

缺少任一项：状态保持PENDING_OWNER_APPROVAL，不允许进入M00生产allowlist。

## 5. M00 Handler与M04 PEV的异步交接边界

### 5.1 M00 Inbox事务只做什么

- 校验Envelope、Schema、订阅和aggregate sequence；
- 使用(consumer_name,event_id) Receipt去重；
- 运行数据库内的Consumer Handler；
- 原子提交该Handler数据库副作用、Receipt、cursor和Delivery状态；
- 不调用M02/M03/M05/M07/M08/M11/M16网络Port；
- 不运行LLM，不做长耗时分析，不执行外部副作用。

### 5.2 M04在提交后做什么

M04需要在M00 Inbox事务提交后，可靠取得“待失效/待对账”的事件信号，再由M04 PEV/Worker调用Owner ReadPort核验权威版本，执行依赖匹配、DAG后代闭包、局部重审和Checkpoint恢复。

当前M04-CR-06候选对象只有AgentTask、TaskPlanVersion、PlanGraphSnapshot、ActionDecision、ExecutionAttempt、TaskCheckpoint等，没有明确的M04业务事件接收/待处理交接对象。M00 Inbox Receipt仅证明M00消费者数据库事务处理成功，不等于M04依赖重审完成。

M04 Owner必须裁决：
- 复用何种M04现有对象/事务Outbox形成可靠handoff；
- 是否需要CR增加M04拥有的最小事件接收/待处理引用对象；
- 如何避免M00 Inbox已PROCESSED但M04尚未开始处理时丢失业务信号；
- M04 Worker如何幂等领取、恢复、对账、死信和重放；
- 何时可以ACK M00事件，ACK究竟代表“已持久化接收”还是“依赖重审已完成”。

未裁决前不得注册真实M04事件消费者，也不得在M00 Handler中直接调用Owner Port。

## 6. P1-B缺失事件源决议

当前15类目录没有明确覆盖：
- M07 OperatorRelease变化/CalculationReceipt撤回或失效；
- M11 GoalVersion/HealthPlanVersion变化/撤回；
- M05 ReconciliationReceipt从UNKNOWN转已执行/未执行；
- M03 mapping_release_ref/投影版本变化；
- M04 TaskPlanVersion/Checkpoint变化（内部事件与跨模块事件的边界）。

每一项必须在“新增业务事件”与“恢复/执行前Owner ReadPort主动核验”之间由Owner选择。不得为填满目录随意新增event_type。若选择主动回源，必须明确触发时机、ReadPort、版本对比、超时、不可用时HOLD/WAIT和证据回执。

## 7. P1-B Owner决议清单

| ID | Owner | 决议内容 |
|---|---|---|
| P1B-OD-03 | M00/M01/M02/M04/M05/M08/M11/M16/M17 | M00 Envelope、SingleSource m00_outbox存储列、tenant上下文及payload Schema的统一映射；处理m02.health_fact.accepted候选触发器冲突 |
| P1B-OD-04 | 15类事件各Source Owner、M00 | aggregate_type/id、aggregate_version、sequence_no的生成、严格递增、同版本多事件和跨租户隔离语义 |
| P1B-OD-05 | 15类事件Source Owner、全部候选Consumer Owner、M00 | 每个订阅的consumer_name、实际Handler、ReadPort、ACK语义、重试、DLQ、backfill和签核 |
| P1B-OD-06 | M04/M00 | M00数据库内Handler到M04 PEV/Worker的持久化handoff、ACK时点、恢复和幂等合同 |
| P1B-OD-07 | M07/M11/M05/M03/M04/M00 | 四类外部事件源缺口及M04内部事件的事件通知/主动回源选择 |
| P1B-OD-08 | 每类Source Owner、M00、安全/隐私 | 15类事件payload字段类型、Schema版本、allowlist、隐私字段拒绝和向后兼容 |
| P1B-OD-09 | M04及全部Dependency Source Owner | DependencyEdge的字段Schema、source_version类型、dependency_kind覆盖、fingerprint规范化算法和失效策略映射 |
| P1B-OD-10 | M00/M02/M04 | SingleSource候选m02.health_fact.accepted触发器与M00 event allowlist/P0-C m02.fact.lifecycle_changed的冲突处理 |
| P1B-OD-11 | M00 DEV04/M00 DEV03/DB Owner | G1-G5、M00-DEC-03/04、真实迁移基线、事件注册表及生产启用门禁 |

所有决议均未签核；不虚构CR编号。

## 8. P1-B新增验收

| ID | 检查内容 | 正向 | 负向 |
|---|---|---|---|
| P1B-EVT-01 | Envelope映射 | 已批准事件完整通过Schema | 缺字段、额外字段、未知版本拒绝 |
| P1B-EVT-02 | 业务事件allowlist | 只有Owner/CR批准事件可发布 | P0-C候选事件未经注册时拒绝 |
| P1B-EVT-03 | Producer身份 | Source Owner可信Producer发布 | 伪造producer拒绝 |
| P1B-EVT-04 | 聚合版本/顺序 | 连续sequence_no按聚合消费 | gap等待、stale不执行、aggregate_version不能冒充sequence_no |
| P1B-EVT-05 | 同版本多事件 | 同aggregate_version多事件有独立合法sequence_no | sequence冲突拒绝 |
| P1B-EVT-06 | Payload隐私 | 最小引用和控制元数据通过 | 健康明文、报告全文、OCR、Prompt、Token拒绝 |
| P1B-EVT-07 | Consumer注册 | 已签核consumer按静态注册表收到事件 | 未签核/未注册consumer不得执行 |
| P1B-EVT-08 | Handler边界 | 数据库副作用、Receipt、cursor原子提交 | Handler尝试外部网络调用必须被架构门禁阻断 |
| P1B-EVT-09 | M04异步交接 | Inbox提交后M04 durable handoff可恢复 | Inbox PROCESSED但M04信号丢失必须被故障注入发现 |
| P1B-EVT-10 | Owner回源 | M04按Receipt/ReadPort取得最新权威版本 | 事件payload被当成事实或回执本体拒绝 |
| P1B-EVT-11 | 撤权屏障 | M01 barrier/consent事件使相关读取/出站DENY | 旧Epoch、旧Receipt、缓存不能继续放行 |
| P1B-EVT-12 | 15类事件消费者全量签核 | 每个消费者Owner/ReadPort/ACK有证据 | 任一字段空缺不得标记已注册 |

上述12项为新增合同验收候选，不改变原P1-B 10个参考场景/14个参考测试的历史分母。M00 DEV04自身28项验收仍需独立满足其G0-G5和PG16门禁。

## 9. 当前结论

- P1-B原10/10参考场景、14/14参考测试结果保持PASS_REFERENCE_ONLY，不追溯改写。
- P0-C 15类事件仍PROPOSED_NOT_REGISTERED。
- M00 DEV04当前业务事件注册0，测试事件1；M00-DEC-04仍DRAFT/NOT_APPROVED。
- 生产消费者注册0；15类消费者均未完成Owner/ReadPort/ACK核验。
- 全仓库Port/Handler/部署配置扫描NOT_RUN。
- M04真实依赖管理运行时NOT_IMPLEMENTED；M04-CR-06仍PROPOSED_NOT_APPROVED。
- 本文件仅为事件和消费者决议准备包，不是M00事件注册批准、M04真实依赖管理完成证明或Codex开发许可。


## 10. 事件到DependencyEdge失效策略映射（Owner审议候选）

DependencyEdge候选Schema另见：04_方案编写工作区/20261104_P1方案统一与开发前规格/09_P1-B_DependencyEdge_JSONSchema_V1.0候选版.json。该JSON Schema尚未获得M04 Owner批准，不是已冻结Schema。

| event_type | 候选dependency_kind | 候选invalidation_policy | 重要限制 |
|---|---|---|---|
| m01.authorization.barrier_raised | AUTHORIZATION_EPOCH | HOLD | 当前敏感读取/出站立即DENY；不能等待普通重审完成 |
| m01.consent.revoked | AUTHORIZATION_EPOCH | HOLD | 旧Epoch/Receipt不能继续使用；历史记录保留 |
| m01.authorization.scope_changed | AUTHORIZATION_EPOCH | HOLD + RECHECK | 只影响被缩减/变更的Scope，不全局清除无关事实 |
| m02.fact.lifecycle_changed | FACT | RECHECK / RECOMPUTE / HOLD | 按lifecycle_action、decision_eligible和精确fact_version决定；撤回/不再决策合格时先HOLD |
| m02.fact.conflict_changed | FACT_CONFLICT | HOLD；解决后RECHECK | 冲突打开/重开立即阻断；解决不自动恢复旧结论 |
| m08.rule.release_published | RULE_RELEASE | RECHECK（仅LATEST_REQUIRED依赖） | 新Release发布不自动使所有固定旧Release的计划失效 |
| m08.rule.release_revoked | RULE_RELEASE | HOLD / WAIT_RULE | 被撤回Release不能继续支持新行动 |
| m16.knowledge.release_published | KNOWLEDGE_RELEASE | RECHECK（仅LATEST_REQUIRED依赖） | 不全局失效；固定版本且仍有效的证据可按原策略保留 |
| m16.knowledge.release_revoked | KNOWLEDGE_RELEASE | HOLD / REPLAN | 旧Release不能支持新行动，需重新检索/评估 |
| m16.evidence.source_withdrawn | SOURCE_STATUS | HOLD / RECHECK | 精确撤回来源及其下游证据路径失效 |
| m17.credential.revoked | SOURCE_STATUS或EXTERNAL_RECEIPT（待Owner裁决） | HOLD | 依赖该凭证的专业审核/工具范围失效 |
| m17.review_decision.revoked | EXTERNAL_RECEIPT或SOURCE_STATUS（待Owner裁决） | HOLD / REPLAN | 受影响ReviewDecision和正式计划需重审 |
| m05.server.paused | SOURCE_STATUS | HOLD / WAIT_EXTERNAL | 依赖该Server的工具调用停止；外部UNKNOWN仍须M05对账 |
| m05.tool_binding.revoked | SOURCE_STATUS | HOLD / REPLAN | 绑定撤回后禁止新调用，替代能力必须重新Scope审核 |
| m04.capability.release_changed | SOURCE_STATUS | RECHECK / HOLD | Release/ScopeGrant变化后重新核验ActionBinding和授权 |
| M07计算回执变化（事件源待定） | CALCULATION_RECEIPT | RECOMPUTE / HOLD | 旧Receipt撤回或输入版本改变时精确重算 |
| M11正式计划版本变化（事件源待定） | PLAN_VERSION | REPLAN / HOLD | 只重审依赖旧HealthPlanVersion的节点 |
| M05 UNKNOWN对账完成（事件源待定） | EXTERNAL_RECEIPT | RECONCILE | 以M05权威ReconciliationReceipt决定已执行/未执行，不盲重试 |
| M03投影映射Release变化（事件源待定） | SOURCE_STATUS | RECHECK | 由M03/M02 Owner决定事件通知或读取时版本核验 |

### 10.1 失效策略执行顺序

- 安全/撤权事件：先阻断新读取、工具调用、恢复和出站，再异步重审依赖。
- 事实冲突/撤回：先HOLD受影响节点，再由M02 Owner读取当前权威版本；不能因收到“冲突已解决”事件就直接恢复旧Hypothesis。
- Release published：仅在依赖策略明确要求LATEST_REQUIRED时触发重检；已固定且仍有效的Release不得因有新版本发布而全局失效。
- Release revoked/source withdrawn：对精确引用该Release/source的依赖失效。
- 外部UNKNOWN：M04只能请求M05对账；M05未给出权威ReconciliationReceipt前不得新建副作用重试。
- 任何Owner回源不可用、Receipt无法验证、sequence gap或当前Epoch无法确认：HOLD/WAIT，不用事件Payload或缓存推断当前状态。

### 10.2 DependencyEdge版本比较原则

M04不得用字符串字典序比较不同Owner的source_version_ref。M04只做精确引用匹配、聚合sequence_no检查和失效闭包；当前版本、Release是否撤回、资格是否仍成立由Source Owner ReadPort/Receipt确认。dependency_fingerprint与TaskPlanVersion.dependency_sha256必须使用经M04 Owner批准的规范化算法；当前JSON Schema只给出候选字段和SHA-256格式，不代表算法已批准。
