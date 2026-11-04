# P0-B / P0-C / P0-D 全量Owner与CR签核及放行包 V1.0

版本：V1.0候选版  
日期：2026-11-04  
状态：READY_FOR_OWNER_REVIEW / NOT_APPROVED / NOT_RUN  
适用分支：research/full-agent-technology-transfer-v1

**本包将P0-B工具回执、P0-C跨模块失效、P0-D独立仿真评测合并为一次Owner决策批次。** 它不代替正式CR系统、模块Owner签名、专业审核批准、数据库实测或生产放行。

---

## 1. 当前完成的技术准备

| 工作 | 当前候选产物 | 当前状态 |
|---|---|---|
| P0-B 28项工具Receipt测试 | 28项逐条映射到M17断言及独立证据 | CANDIDATE / NOT_RUN |
| P0-B跨模块场景变体 | 8个变体挂接M04-SIM-021/022/023/025 | CANDIDATE / NOT_RUN |
| P0-C 24项依赖失效测试 | 24项逐条映射到M17断言及Owner证据 | CANDIDATE / NOT_RUN |
| P0-C跨模块场景变体 | 13个变体挂接M04-SIM-015/021/022/024/025/026/028/035 | CANDIDATE / NOT_RUN |
| M04-SIM源场景 | 36条源场景进入M17 Registry，保留原machine_assertions和forbidden_behaviors | 36条待Owner审阅 |
| M17原有映射 | F01 42、M04-UPG 16、VU 10全部保留 | 68条原映射未重编号 |
| P0-B/C测试Crosswalk | 52项测试、21个变体，映射到18组既有硬断言 | PENDING_OWNER_AND_CR |
| 自动化静态测试 | 56项SingleSource测试 + 8项P0-B/C/D Crosswalk测试 | 最近已实测通过，见第7节 |

当前`eval_design_registry.json`中的104条source_mapping是候选追溯行（原68+新增36），不是104条有效验收结果。所有新增映射均保持CANDIDATE_REQUIRES_OWNER_REVIEW和NOT_RUN。

## 2. P0-B：M05 Receipt / M04 Invocation Ledger

### 2.1 必须批准的正式变更

正式CR候选标题：**M05 ToolExecutionReceipt与ToolReconciliationReceipt不可变回执合同及存储边界**  
正式CR编号：待M05 Owner/变更管理流程分配，不在本包伪造编号。

### 2.2 需要Owner作出的决议

| 决议ID | 决议内容 | 主责Owner | 会签Owner |
|---|---|---|---|
| P0B-DEC-01 | M04唯一拥有m04_tool_invocations；M05只产生Receipt并返回引用 | M04、M05 | M00、QA |
| P0B-DEC-02 | Receipt与ReconciliationReceipt Schema、状态轴和版本 | M05 | M04、M01、M08、M00 |
| P0B-DEC-03 | Receipt Archive唯一物理存储位置、写入一次、查询和追加对账Port | M05 | M00 DB、Security/Privacy |
| P0B-DEC-04 | 敏感字段、hash、加密、租户隔离、留存、删除/保留例外 | M05 | M01、Security/Privacy、法务/数据Owner |
| P0B-DEC-05 | M04 external_state与Receipt状态轴的精确映射 | M04 | M05、QA |
| P0B-DEC-06 | M01授权预检/出站前复核与AUTH04撤权屏障 | M01 | M04、M05、M00 |
| P0B-DEC-07 | M08适用安全门禁、M00 AuditPort/DEV04事件边界 | M08、M00 | M04、M05 |
| P0B-DEC-08 | UNKNOWN外部副作用的查询、对账、重试和人工升级策略 | M05 | M04、M00、M01、QA |

### 2.3 不得违反的边界

- M05不得直接写M04调用账本；
- M05不得自行ALLOW，不得将OAuth成功等同业务授权；
- M05不得新建第二AuditLog、Outbox/Inbox、Worker或AgentTask；
- Receipt一经产生不可原地修改；对账产生新Receipt；
- UNKNOWN不得盲目重发；
- 不可逆副作用工具没有可靠对账能力时不得开放；
- hash不等于数字签名，Receipt内容一致性不等于来源身份认证；
- CR批准前不新增SingleSource模型、SQL表、API或生产Server。

### 2.4 验收矩阵

P0B-01—P0B-28逐项对应机器映射文件。至少覆盖：
- Schema非法字段/状态/时间/hash拒绝；
- 同invocation同参幂等、异参冲突；
- M05越权写M04/M00被拒绝；
- AUTH03 DENY/HOLD、external_transfer=false、epoch变化时出站数为0；
- Prompt Injection、输出Schema错误不污染事实/知识；
- 副作用UNKNOWN、三态对账、崩溃恢复、Receipt存储失败；
- 双Worker竞争、重复事件、预算不重置；
- PHI/Token不进入普通日志/Event/Audit摘要；
- AuditPort不可用时按批准策略fail-closed。

**P0-B通过要求：** 28项全部执行；无SKIP；每项具有独立Mock Server/数据库/网关/M04/M05/M00证据；任何重复副作用或越权写入为P0 FAIL。

## 3. P0-C：跨模块依赖失效与安全挂起

### 3.1 变更决议范围

P0-C不是一个由M00单独批准的“全局事件CR”。每个业务事件由源模块Owner负责语义和Payload，M00负责Envelope、可靠投递、Schema版本和订阅治理。

当前P0-C规格列出15个候选业务事件：
- M01：authorization.barrier_raised、consent.revoked、authorization.scope_changed；
- M02：fact.lifecycle_changed、fact.conflict_changed；
- M08：rule.release_published、rule.release_revoked；
- M16：knowledge.release_published、knowledge.release_revoked、evidence.source_withdrawn；
- M17：credential.revoked、review_decision.revoked；
- M05：server.paused、tool_binding.revoked；
- M04：capability.release_changed。

这些名称仍是候选，不代表生产Event Catalog已注册。

### 3.2 必须提交的CR/决议

| 决议ID | 决议内容 | 主责Owner | 会签Owner |
|---|---|---|---|
| P0C-DEC-01 | 每个源业务Event的type、schema_version、payload、producer和sequence语义 | 对应源模块Owner | M00 DEV04 |
| P0C-DEC-02 | Event消费者白名单、幂等键、版本顺序和补偿读取 | M00 DEV04 | 各消费者Owner |
| P0C-DEC-03 | M04 Dependency Manifest与DAG引用/失效边界 | M04 | M02、M08、M16、M17、M01 |
| P0C-DEC-04 | M11 SAFETY_HOLD字段、追加事件、解除证据及状态映射 | M11 | M01、M08、M17、M04 |
| P0C-DEC-05 | Owner ReadPort当前状态读取和UNKNOWN/WAIT语义 | 各源Owner | M04、M11、M05、M00 |
| P0C-DEC-06 | DEV04/DEV05重试、DLQ、重放、旧Worker fencing和恢复参数 | M00 | M04、QA |
| P0C-DEC-07 | 外部副作用最后Sink重验、撤权与事件延迟竞态 | M01/M05/K1对应Owner | M04、M00、M08 |

### 3.3 不得违反的边界

- Event只通知变化，Owner Port确认当前权威状态；
- 事件处理器不得在事务内发起外部网络、MCP、支付或厨房动作；
- 事件延迟不能成为旧授权继续执行的理由；
- 不同Owner版本号不可横向比较；
- 未解除的任一Hold仍然阻断对应动作；
- 非Owner、LLM、支付回调、客服或用户自述不能解除Hold；
- Hold解除后必须重新技术验证、专业审核和用户确认；
- 不新增第二事实库、第二计划库或全局通用业务状态机。

### 3.4 验收矩阵

P0C-01—P0C-24逐项对应机器映射文件。至少覆盖：
- 源对象与Outbox原子提交；
- 重复、乱序、未知Schema、隐私Payload；
- Consent撤回与事件延迟；
- Fact更正、冲突票据、M08/M16/M17撤回；
- M05 Server/Binding撤回；
- M11多Hold、非Owner解除、解除后重审；
- 旧Worker恢复、Event Handler外网计数为0；
- Owner Port不可用时WAIT；
- 依赖反向索引重建和部分DAG失效；
- 最后Sink竞态时外部副作用数为0。

**P0-C通过要求：** 24项全部执行；重复/乱序/撤权/旧Worker/最后Sink负向用例全部有证据；任一旧授权动作继续执行即P0 FAIL。

## 4. P0-D：M17统一合成场景与独立验收

### 4.1 追溯资产冻结候选

| 资产 | 数量 | 当前状态 |
|---|---:|---|
| 原F01 source mapping | 42 | 原ID保留 |
| 原M04-UPG source mapping | 16 | 原ID保留 |
| 原VU source mapping | 10 | 原ID保留 |
| 新M04-SIM source mapping | 36 | CANDIDATE / OWNER REVIEW |
| 候选source mapping总行数 | 104 | 不等于104条已验收 |
| P0-B测试 | 28 | CANDIDATE / NOT_RUN |
| P0-C测试 | 24 | CANDIDATE / NOT_RUN |
| P0-B/C scenario variants | 21 | CANDIDATE / NOT_RUN |
| M17核心硬断言 | 25 | 原ID保留 |
| 10用户×30天 | 300节点 | NOT_RUN |
| 3 Seeds | 900节点 | NOT_RUN |

### 4.2 M17四角色独立性

- GroundTruth Twin：独占隐藏真值、披露政策和未来事件；
- Virtual Patient Actor：仅获得当前允许披露的信息；
- Report & Device Simulator：只生成当前测试报告/设备输入；
- Independent Assertion Judge：独立读取Oracle和经批准的PG/网关证据，不能修复被测状态。

业务Agent不得读取隐藏真值、oracle_private、裁判密钥、未来事件或判分结果。不能只用Prompt分角色或同进程不同类冒充物理隔离。部署前必须由Security/Privacy/QA批准隔离拓扑、OS身份、网络、挂载、凭据和日志路径。

### 4.3 不得把技术评测等同专业批准

- M17技术评测PASS不等于ProfessionalReviewDecision=APPROVED；
- M17工作项关闭不等于专业批准；
- 用户付款不等于计划激活；
- 计划激活必须绑定同一不可变版本、依赖、技术验证、专业决定集合和用户确认；
- 合成M08专用适配器必须与生产规则隔离，不能把production_usable=false的合成规则改标为生产批准。

## 5. 统一Owner签核模板

每个模块Owner分别签署自己负责的事项，不得由项目负责人代签。

| 字段 | 必填 |
|---|---|
| decision_id / CR编号 | 正式编号；未分配则写待分配 |
| module_owner | 模块及正式Owner |
| reviewed_artifacts | 文件路径及Commit SHA |
| disposition | APPROVE / APPROVE_WITH_ACTIONS / REJECT / NEEDS_CR |
| approved_scope | 明确批准的测试、字段、Port、Event或行为 |
| exclusions | 未批准/不适用范围 |
| required_changes | 需修改的文件和内容 |
| test_evidence | 自动化、Mock、PG16、Judge证据 |
| rollback_and_safety | 失败关闭、回滚及数据保护 |
| signed_by / signed_at | 真实签核人及时间 |
| decision_ref | 正式CR/ADR或Owner系统记录 |

空签、项目负责人代签、自动生成签名、测试脚本虚构签名均视为无效。

## 6. 最终关闭条件

P0-B/C/D分别关闭，不允许以一个总PASS掩盖子项失败。

### P0-B关闭
1. M05 Receipt/Reconciliation Schema与Archive CR批准；
2. M04/M05/M01/M08/M00边界签核；
3. 28项测试全部通过，0 SKIP；
4. PG16与Mock Server并发/崩溃/UNKNOWN对账实测；
5. 无重复副作用、无越权写入、无敏感明文泄漏。

### P0-C关闭
1. 业务Event逐个源Owner CR批准；
2. DEV04 Envelope/消费者/投递规则批准；
3. 24项测试全部通过，0 SKIP；
4. 撤权、事件延迟、旧Worker、Owner Port不可用、最后Sink竞态实测；
5. 所有Hold解除均有源Owner证据并重新审核。

### P0-D关闭
1. 原68条与新增36条source mapping逐条Owner审阅；
2. 52项P0-B/C映射与21个variant冻结；
3. 四角色隔离实测通过；
4. 300节点/3 Seed/900节点回归执行，正向与负向分母均非空；
5. 25组硬断言适用分母完整，任何P0失败全局FAIL；
6. 所有证据由Independent Judge签名并可追溯。

## 7. 当前CI证据与状态

GitHub Actions Run #154：`https://github.com/olala95/allgongnengyixue/actions/runs/41788587593`。

- SingleSource/P0-A单元测试：56/56 PASS；
- P0-B/C/D Crosswalk静态测试：8/8 PASS；
- P0A-24源清单检查：PASS；
- P0-A只读诊断：22 PASS、8 BLOCKED_CR、7 BLOCKED_OWNER、2 NOT_RUN、0 FAIL；
- P0-A总体：BLOCKED_CR。

静态测试仅证明候选映射结构、源ID、断言引用和状态标记一致。它不证明M05真实执行、业务Event注册、PG16、四角色隔离或Agent E2E通过。

## 8. 当前总状态

- P0-B：SPEC_WRITTEN / CR_REQUIRED / MOCK_AND_PG16_NOT_RUN；
- P0-C：SPEC_WRITTEN / BUSINESS_EVENTS_NOT_REGISTERED / PG16_AND_E2E_NOT_RUN；
- P0-D：CROSSWALK_CANDIDATE_MAPPED / OWNER_REVIEW_PENDING / RUNTIME_NOT_RUN；
- Codex开发准入：NOT_READY；
- 生产发布：NOT_AUTHORIZED。

本包准备好后，下一步是Owner审阅、CR正式分配和隔离环境验收，不是跳过门禁直接开发或部署。

## 9. 新增候选Schema与Event目录签核输入（2026-11-04）

P0-B新增：
- `p0b_m05_tool_execution_receipt.schema.candidate.json`；
- `p0b_m05_tool_reconciliation_receipt.schema.candidate.json`；
- `14_P0-B_M05Receipt候选Schema与待决字段说明_V0.1.md`。

Schema结构已由Draft 2020-12 meta-schema检查，并有正向/负向样例测试。原始Receipt的对账状态保持初始状态；已执行/未执行等后续结论由追加式ReconciliationReceipt记录。Receipt正文存储、身份规则、状态语义、留存加密仍需CR批准。

P0-C新增：
- `p0c_business_event_candidates.json`；
- `15_P0-C业务事件候选目录与CR拆分表_V0.1.md`。

机器目录列出15个源Owner业务Event候选。所有事件schema_version和payload_schema_ref为空、消费者尚未全量盘点、PENDING_CR/NOT_RUN；不属于DEV04生产目录。

P0-A新增Python↔JSON Schema字段对齐审计，Run #194确认94/94模型、1,111/1,111字段通过；SQL语义映射仍OWNER_DECISION。

## 10. G-EVAL-01至05状态对齐与P0-D安全设计新增（Run #227）

Pack00原始执行回执已核对，G-EVAL状态修订如下：

| Gate | 当前状态 | 本轮新增/已有证据 | 仍未完成 |
|---|---|---|---|
| G-EVAL-01 | RESOLVED_FOR_IDENTIFIED_DEV03_ARCHIVE_SCOPE | P00-01、pack00_repo_inventory、源码迁移头m00_0001 | 只针对指定DEV03归档；真实DB revision仍NOT_RUN |
| G-EVAL-02 | DESIGN_REGISTERED_RUNTIME_NOT_RUN | judge_read_queries.sql、19号Judge RLS与不可变结果存储设计、候选机器合同 | Owner批准、PG16 RLS和结果存储实测 |
| G-EVAL-03 | CONTRACT_REGISTERED_VU01_NOT_RUN | F01-MAP-04、17号SyntheticActivationAdapter设计与机器合同 | 适配器实现、VU01正向闭环和负向回归 |
| G-EVAL-04 | MAPPING_REGISTERED_ADAPTER_NOT_RUN | f01_v14_state_mapping.json六类映射 | 可执行适配器、逐项Owner审阅和VU回归 |
| G-EVAL-05 | OPEN_NOT_APPROVED | 18号四角色物理隔离与医学Oracle安全设计及机器合同 | Security/Privacy/QA独立签核、容器和网络隔离实测 |

新增候选合同：
- p0d_synthetic_activation_adapter.contract.candidate.json；
- p0d_four_role_isolation.contract.candidate.json；
- p0d_judge_rls_result_store.contract.candidate.json。

这些合同不生成生产角色、RLS策略、数据库表或生产Activation API；所有运行状态仍NOT_RUN。

### Run #227静态验证
[GitHub Actions Run #227](https://github.com/olala95/allgongnengyixue/actions/runs/41791982666)
- SingleSource/P0-A：56/56 PASS；
- P0-B/C/D：18/18 PASS；
- P0-A Python/Schema字段对齐：5/5 PASS；
- 合计：79/79自动化单元测试PASS；
- P0A-24源清单检查PASS；
- P0A-24 Python/JSON Schema：94/94模型、1,111/1,111字段PASS；
- P0-A诊断仍BLOCKED_CR（22 PASS、8 BLOCKED_CR、7 BLOCKED_OWNER、2 NOT_RUN、0 FAIL）。

静态PASS不等于Owner签核、PG16、容器隔离或端到端虚拟用户验收。

