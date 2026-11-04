# P0-A全量Owner与CR签核包 V1.0（候选版）

状态：`READY_FOR_OWNER_REVIEW / NOT_APPROVED`
适用分支：`research/full-agent-technology-transfer-v1`
适用范围：P0-A01—A09、P0A-14、P0A-23—P0A-28及其跨模块依赖
原则：本文件是一次性签核材料，不代替CR系统、模块Owner签名、数据库证据或生产授权。

---

## 1. 本包解决什么问题

本包把P0-A剩余事项合并为一次可执行的决策与验收批次，避免继续零散追加说明。它将事项分成四种：

1. **技术整改已完成**：已有文件、结构或自动化测试证据，可以进入复核。
2. **Owner决议待签**：技术候选已经形成，但权属、语义、保留策略或边界必须由责任Owner确认。
3. **CR/ADR待批准**：涉及正式字段、API、SQL、事件、持久化或跨模块行为，必须完成正式变更审批。
4. **外部环境待实测**：需要独立PG16或既有数据库只读访问，不能由静态检查代替。

任何候选状态都不得因本包创建而自动变为APPROVED。

## 2. 当前可核实的技术基线

P0-A24全局Crosswalk候选清单已建立：

| 清单 | 当前盘点量 | 当前含义 |
|---|---:|---|
| Manifest模型 | 94 | 94个模型均在JSON Schema定义中 |
| 核心模型字段 | 1,111 | 来自94个JSON Schema模型的properties |
| EventEnvelope字段 | 13 | DEV04候选Envelope字段 |
| Owner Registry对象 | 108 | 包含逻辑对象与物理对象登记 |
| 候选SQL表 | 90 | core_contracts.sql、M04扩展、DEV05扩展 |
| Object映射行 | 293 | 模型、Registry、SQL源清单并列保留 |
| Field映射行 | 1,124 | 核心模型字段加EventEnvelope字段 |
| 已识别Port | 8 | 仅为明确扫描的规格源，不代表完整Port清单 |
| Event示例 | 4 | 1个测试事件、3个明确未注册业务事件示例 |

重要限制：

- SQL字段同名只能作为检索线索，不能自动认定语义映射。
- 逻辑对象、JSONB快照、临时模型、读投影和持久化表必须逐项确认。
- Port源清单尚未扫描全部模块，coverage必须保持不完整。
- 生产业务Event尚未完成来源Owner、Schema、消费者、幂等与失效传播合同。
- 当前Crosswalk所有行均保持PENDING_OWNER或PENDING_CR，Owner签名数组为空。

对应机器文件：`00_统一代码契约_SingleSource/p0a_global_contract_crosswalk.json`。

## 3. 九项核心决议一次性签核矩阵

| 编号 | 当前候选结论 | 必须签核的Owner | CR/ADR状态 | 未签核前禁止 |
|---|---|---|---|---|
| A01 Projection Writer | 31条记录已显式登记候选null及处置说明；不是无投影写入者的正式结论 | M07、M09、M11、M17、M00数据架构 | P0-A-01-DEC-01待签 | 不得擅自填正式Writer或改权威Owner |
| A02 身份字段 | 22项CR源字段已逐项形成候选处置，保留可信上下文边界 | M01 AUTH01—AUTH04、M02/HFG、M00、QA、安全隐私 | CR-M01-033待批准 | 不得新增正式字段、授权语义或生产DDL |
| A03 FactSnapshot | FactSnapshot/Item候选归M02/FACT05；TaskSnapshot归M04；PersonStateSnapshot不默认建立 | M02 FACT01/02/04/05、M01、M04、M11、M17、M00、QA、安全隐私 | CR-FACT01-032待批准 | 不得将OWNER_DECISION改成OWNED或创建正式表/API |
| A04 required_roles | 候选由M08规则输出，M17绑定回执并保存不可变审核快照 | M08、M11、M17 | P0-A-04-DEC-01待签；若改正式结构则需CR | 不得把字段重新放回M11或形成双权威 |
| A05 Capability | M11单数引用指向版本化COMPOSITE组合根；MEDINFO/CARE动作按交集授权 | M04、M11、A02 Registry、M08、DOM-MEDINFO、DOM-CARE | P0-A-05-DEC-01待签 | 不得静默合并动作或扩大ScopeGrant |
| A06 M04运行对象 | M04拥有TaskPlanVersion、ActionDecision、ExecutionAttempt、TaskCheckpoint；DAG为不可变快照 | M04、M00 DEV05、数据架构；M05确认Receipt边界 | M04-CR-06待批准 | 不得执行M04扩展DDL或创建重复任务/Checkpoint表 |
| A07 DEV05 Worker | M00拥有WorkerLease/WorkerDLQ；M04拥有AgentTask/Checkpoint正文；Worker只存指针 | M00 DEV05、M04、M05、平台与数据架构 | M00 DEC-03/04及DEV05 ADR待签 | 不得执行Worker扩展DDL或把Event DLQ与Worker DLQ合并 |
| A08 Consent | AUTH03兼容前保持DENY；先取得旧库表结构与Alembic只读基线 | M01 AUTH03、AUTH04、M00迁移、安全隐私、M02/M04/M05 ConsumerGuard | Consent Compatibility CR编号待Owner分配 | 不得CREATE同名表、迁移、自动把旧Grant转成ACTIVE Consent |
| A09 M16检索 | m16_retrieval_extensions.sql为唯一Canonical候选；旧retrieval_extensions.sql硬停止 | M16、M00数据库/迁移、QA | M16-RETRIEVAL-ADR-01待签；结构变更时另提CR | 不得执行任一检索扩展脚本或回退旧Corpus |

### 3.1 A01逐对象签核要求

`projection_writer_decision.json`中31条对象必须逐条作出以下一种决定：

- `CONFIRMED_PROJECTION_WRITER`：填写唯一Writer模块、来源Port和证据；
- `CONFIRMED_NO_PROJECTION`：确认该对象为权威记录，不存在Projection Writer，并说明理由；
- `PENDING_OWNER`：维持阻断，记录待确认事项。

不得将所有null批量签成“无需Writer”。各Owner只签署自己负责的对象。

### 3.2 A02身份字段签核要求

每个CR-M01-033源字段/字段组必须明确：

- Canonical字段及目标模型；
- 是身份主键、内部关联键、可信Provider/Session上下文、派生字段还是历史字段；
- 数据来源Port及可信级别；
- 是否持久化、是否允许进入SQL/API；
- 客户端伪造字段的负向测试；
- 原始Provider Subject ID、Token不得进入持久化数据。

`actor_ref`不得默认等于`account_ref`；付款、监护关系不得自动产生健康数据访问权。

### 3.3 A03 Snapshot签核要求

CR-032必须明确FactSnapshot的唯一Owner、与FactSnapshotItem关系、生命周期、不可变性、事实版本引用、创建时点及与PersonStateSnapshot的差异。任何新增表/API/迁移均需在批准后进入白名单。

### 3.4 A04/A05签核要求

A04确认`required_roles`的唯一语义来源、M08规则版本、评估Receipt、M17快照和失效重建规则。

A05确认COMPOSITE方案或正式改为多引用方案。若选择COMPOSITE，必须确认：
- 组合根版本、Hash、发布与撤销；
- 每个动作唯一绑定组件合同、Owner与ScopeGrant；
- 权限按任务/主体/租户/资源/用途/Policy/有效期的交集计算；
- 重复动作拒绝，除非有正式Canonical Alias；
- 未发布、撤销或授权未知时保持WAIT_RULE/HOLD。

## 4. P0A-14、23—28与全局追溯签核矩阵

| 编号 | 已完成的技术部分 | 尚缺的决议/证据 | 责任方 |
|---|---|---|---|
| P0A-14 | Registry对象名称与Owner结构唯一性静态检查PASS | 如有权属变化，必须走对应CR；保持唯一性回归 | M00、全部模块Owner |
| P0A-23 | 分区父子继承结构检查PASS；已登记m00_outbox_default、m00_audit_log_default | 父表保留周期、归档策略、默认分区拆分策略、RLS继承签核 | M00 DEV04、DEV06、DB/Migration、Security/QA |
| P0A-24 | 293条对象源清单、1,124条字段源清单及候选映射已建立 | SQL语义映射、全量Port源清单、业务Event目录、Owner/CR签核 | M00与所有受影响模块、QA、安全隐私 |
| P0A-25 | 负向测试源码覆盖与当前自动化测试执行 | 继续保持每次变更回归；M05 Receipt测试不得标记已实现 | QA、M05、M04、M00 |
| P0A-26 | 14组Change Impact覆盖P0A-01—28的映射结构PASS | 变更影响Owner签核；M05 Receipt测试仍为NOT_IMPLEMENTED | M00架构/工程、QA、所有受影响Owner |
| P0A-27 | 3个M16 Legacy对象生命周期登记结构PASS | m16_knowledge_chunks、kg_nodes、kg_edges逐对象确认读写、迁移、下线条件 | M16、M00 DB/Migration |
| P0A-28 | DEV04测试事件与生产业务事件隔离检查PASS | 业务事件源Owner、Schema版本、消费者、幂等、撤权/失效传播CR | M00 DEV04及各业务事件源模块 |

### 4.1 P0A-24全局Crosswalk签核要求

每个字段必须由源模块Owner选择以下处置之一：

- `EXACT`：语义与类型完全一致；
- `TRANSFORMED`：有明确、可测试的转换规则；
- `DERIVED`：服务端派生，写明来源与算法；
- `INTENTIONAL_DIVERGENCE`：有意不同，写明理由与边界；
- `OUT_OF_SCOPE`：不进入该层，写明不适用理由；
- `OWNER_DECISION`：仍待Owner决定；
- `CR_REQUIRED`：需正式变更审批。

必须补齐：
1. SQL列到模型字段的语义映射，不得仅按名称匹配；
2. JSONB内部字段的版本与Schema引用；
3. API/Port请求、响应、错误码、可信来源和授权约束；
4. Event Envelope、业务Payload、生产者、消费者、幂等键与版本；
5. 反向映射及未映射字段清单；
6. Owner签核、CR引用和测试证据。

## 5. 必须提交/批准的CR与ADR清单

| CR/ADR | 现状 | 必须形成的批准内容 |
|---|---|---|
| CR-M01-033 | 已有候选矩阵与逐项Reconciliation，OPEN_NOT_APPROVED | 身份字段规范、可信上下文、跨层映射与负向测试 |
| CR-FACT01-032 | 已有候选对象归属决议，OPEN_NOT_APPROVED | FactSnapshot唯一归属、生命周期、引用与迁移边界 |
| P0-A-04-DEC-01 | 候选决议存在 | required_roles唯一来源及M08/M17闭环 |
| P0-A-05-DEC-01 | COMPOSITE候选存在 | 组合根、组件动作、ScopeGrant、版本和撤销机制 |
| M04-CR-06 | 候选决议与扩展SQL存在 | M04五类运行对象的存储、Port、CAS、恢复与回滚 |
| M00 DEC-03/04 | DEV05前置平台决议 | Worker/事件平台边界、幂等、租约与事件Envelope |
| M00-DEV05-ADR-01 | Worker决议候选存在 | WorkerLease/WorkerDLQ Owner、字段、状态、Fencing与测试 |
| M01 AUTH03 Compatibility CR | 编号尚未分配 | 旧表基线、逻辑字段映射、迁移路线、撤权传播、回滚 |
| M16-RETRIEVAL-ADR-01 | Canonical/Legacy候选存在 | 唯一入口、扩展版本、Tokenizer、Embedding、RLS和性能门禁 |
| P0A-23 Partition Decision | 候选JSON存在 | 分区Owner、保留/归档和默认分区策略 |
| P0A-26 Change Impact Decision | 候选JSON存在 | 28项验收映射、变更责任、测试完整性 |
| M00-DEC-04及业务Event CR | DEV04基础事件CR草案存在 | 仅批准Envelope不代表批准业务Event；每个业务Event还需源模块CR |

CR编号未由Owner分配前，本包只使用候选Decision ID，不伪造正式CR编号。

## 6. M04/DEV05边界最终确认表

| 对象 | 唯一Owner | 存储/职责 | 不得发生 |
|---|---|---|---|
| AgentTask | M04 | 复用m04_tasks | M00另建AgentTask |
| GoalContract | M04 | m04_task_plan_versions中的不可变快照 | 映射成M11 GoalVersion |
| TaskPlanVersion | M04 | m04_task_plan_versions | 与HealthPlanVersion混用 |
| PlanNode/DependencyEdge | M04 | plan_graph_snapshot JSONB | 首期无审批即拆表 |
| ActionDecision | M04 | m04_action_decisions | M00写业务决策 |
| ExecutionAttempt | M04 | m04_execution_attempts追加事件流 | 更新旧事件或混同M05 Receipt |
| TaskCheckpoint | M04 | m04_task_checkpoints | M00保存Checkpoint正文 |
| WorkerLease | M00/DEV05 | m00_worker_leases | 代替M04任务状态 |
| WorkerDLQ | M00/DEV05 | m00_worker_dead_letters | 与DEV04 Event DLQ合并 |
| ToolExecutionReceipt | M05 | 外部副作用回执与幂等/UNKNOWN对账 | 由M04或Worker自行伪造成功 |

M04-CR-06与DEV05前置审批未通过前，扩展DDL必须保持HOLD。不能通过设置自定义GUC绕过真实审批证据。

## 7. Consent与M16安全签核

### 7.1 Consent

- `m01_consents`和`m01_subject_grants`真实旧表结构、约束、索引、触发器、RLS、权限、数据状态分布及Alembic heads必须由授权只读账户采集。
- 不得把Legacy Grant自动解释为ACTIVE Consent。
- 兼容CR未批准前，`has_scope`保持恒DENY。
- 不得创建同名物理表、添加外键或执行迁移。
- AUTH04撤权epoch、事件、消费者ACK及旧Worker失效必须有可验证证据。

### 7.2 M16

- `m16_retrieval_extensions.sql`为唯一Canonical候选；`retrieval_extensions.sql`保持硬停止。
- M16 Owner必须逐项确认旧对象`m16_knowledge_chunks`、`kg_nodes`、`kg_edges`的关系、读写、迁移与下线条件。
- M16/M00确认pgvector、pg_search/ParadeDB版本、中文Tokenizer、Embedding模型版本与维度、索引命名空间、RLS、发布/撤销过滤。
- 召回、Precision、P95、租户隔离和回滚均须在合成PG16环境实测。

## 8. Owner签核记录模板

每个模块Owner必须单独提交，不得由项目总负责人代替其他模块Owner签名。

| 字段 | 填写内容 |
|---|---|
| decision_id / CR编号 | 精确引用本包对应编号 |
| module_owner | 模块及正式Owner身份 |
| reviewed_artifacts | 已审阅文件路径与Commit SHA |
| disposition | APPROVE / APPROVE_WITH_ACTIONS / REJECT / NEEDS_CR |
| approved_scope | 明确批准的对象、字段、Port、Event或行为 |
| exclusions | 明确未批准和不适用范围 |
| required_changes | 需要修改的文件与字段 |
| test_evidence | 自动化、合成PG16或只读基线证据 |
| rollback_and_safety | 失败关闭、回滚及数据保护说明 |
| signed_by / signed_at | 真实签核人及时间 |
| decision_ref | Owner系统或正式CR记录链接/编号 |

未填写的签核字段不得自动补全。`APPROVE_WITH_ACTIONS`必须附带动作Owner、截止条件和阻断级别。

## 9. P0-A最终关闭条件

以下条件必须全部满足：

1. A01—A09每项有正式处置结果；
2. P0A-14、23—28均有对应Owner决议；
3. P0A-24 Object/Field/Port/Event双向Crosswalk源清单完整，所有未映射项有正式处置；
4. 所有必要CR/ADR批准，非CR事项有Owner签署的不适用理由；
5. Registry、Python、JSON Schema、SQL、Port、Event、Manifest与测试映射一致；
6. 校验器与正向/负向测试全部通过，0 FAIL；
7. 独立、可丢弃的PG16环境完成适用DDL、RLS、权限、并发、Fencing、恢复和回滚验收；
8. AUTH03既有库只读基线完成，Consent兼容路线经批准；
9. M16扩展依赖、检索质量、租户隔离与回滚完成实测；
10. 所有证据可追溯到Commit、CI Run、测试报告或正式签核记录。

**只有上述全部满足，才允许把P0-A状态改为CLOSED。** 测试作业SUCCESS、单元测试通过或本签核包存在，都不等于P0-A关闭。

## 10. 当前执行边界

本包已把可决策事项、Owner名单、CR入口、禁止事项和验收条件集中整理。它不伪造签名、不分配未经Owner确认的CR编号、不访问或修改既有数据库，也不执行候选DDL。

下一步只需要相关Owner在本包中对应位置签核，或由其正式提出CR修订；签核证据进入仓库后，自动校验器才能把相应阻断转为PASS。

## 11. P0A-24 Python/JSON Schema结构字段对齐证据（Run #194）

新增只读AST审计器与5项回归测试：
- 94/94 Manifest模型存在Python类并与JSON Schema字段集合精确一致；
- 1,111/1,111 Python字段与Schema properties结构对齐；
- EventEnvelope 13字段仍保持CR_REQUIRED/PENDING_CR；
- SQL目标仍为sql:OWNER_REVIEW，不允许按同名字段自动认定语义相同；
- 删除Schema字段或把SQL目标伪装成EXACT均触发FAIL。

CI：[Run #194](https://github.com/olala95/allgongnengyixue/actions/runs/41790439990)，74/74单元测试通过。该证据只关闭Python↔Schema结构对齐子项，不替代SQL语义、Port/Event映射、Owner/CR和PG16验收。

