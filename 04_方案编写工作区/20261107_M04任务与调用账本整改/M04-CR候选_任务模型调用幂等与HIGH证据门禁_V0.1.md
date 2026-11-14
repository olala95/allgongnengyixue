# M04 CR 候选：任务模型、调用账本幂等与 HIGH 证据门禁

版本：V0.1｜2026-11-07  
状态：PROPOSED_NOT_APPROVED｜REVIEW_ONLY｜NO_DDL｜NO_PRODUCTION  
目标分支：`codex/m04-task-invocation-contract-20261107`  
父基线：PR #34 候选分支 `codex/local-main-readiness-20261106`  
父基线提交：`334c6bb38f8a35b36941d538f30f7dde27ad407e`（本候选创建时快照；PR #34当前HEAD已推进至`404d77e97ef63585175ce2b543a0637b26de3e1f`；PR #35分支与当前基线已分叉且落后，联合审查前必须更新/重整基线并重新核对全部依赖。本候选引用的5个SingleSource文件Blob SHA已逐项与当前PR #34分支复核一致；其他依赖仍须按当前HEAD重新核对。）

> 本候选只提交给 M04、M02、M05 Owner 审查。它不代表 Owner 已签核，不授权修改 main、生产 DDL、生产 Worker 或真实患者数据。任何实现必须在批准后另行提交可审计代码变更。

## 1. 核对事实

以父基线 SingleSource 为准：

| 文件 | Blob SHA | 核对结论 |
|---|---|---|
| `core_schemas.py` | `689bb4352de902d75cb5538e4b307c087a794373` | 有 ClinicalHypothesis、M04PathwayHypothesisProposal；缺 M04Task、M04ToolInvocation |
| `core_contracts.sql` | `885acc69cf1a899c0455556804a91be925217a1b` | 已有 m04_tasks、m04_tool_invocations、m04_pathway_hypothesis_assessments |
| `core_contracts.schema.json` | `572a87bb73eb72f5a2f9618c9ef442e99fed35bc` | 无 M04Task、M04ToolInvocation 定义 |
| `contract_manifest.json` | `23101d2415677713c722e88b8659684d56f69b81` | models 清单未登记上述两个模型 |
| `ownership_registry.json` | `4a3e13c723640e4afc20b4361d36b6bf1b4d7cd6` | m04_tasks、m04_tool_invocations 均为 M04 唯一候选写入Owner，审批状态 NOT_APPROVED |

### 1.1 已存在、不得重复创建的 SQL 唯一约束

`m04_tool_invocations` 已有：

- `UNIQUE(tenant_id, task_id, turn_id, tool_name, tool_version, canonical_args_hash)`
- `UNIQUE(tenant_id, task_id, turn_id, node_ref, node_call_number)`

因此不得再次添加同样的唯一约束。当前缺口是 `idempotency_key` 本身没有唯一约束，不能阻止同一 task/turn 内同一个业务幂等键被用于不同工具或不同参数。

## 2. 变更 A：补齐 M04Task 与 M04ToolInvocation

### 2.1 M04Task 对齐现有 m04_tasks

拟新增严格 Pydantic DTO，字段逐项对应 SQL：

| Python 字段 | SQL 字段 | 约束 |
|---|---|---|
| tenant_id | tenant_id | UUID |
| subject_person_id | subject_person_id | UUID |
| task_id | task_id | UUID |
| task_version | task_version | integer/bigint，>=1 |
| turn_id | turn_id | UUID |
| complexity_level | complexity_level | L1/L2/L3 |
| runtime_state | runtime_state | 与 SQL 完整枚举一致 |
| max_steps_per_turn | max_steps_per_turn | 1..6，默认 6 |
| steps_used | steps_used | 0..max_steps_per_turn |
| repair_count | repair_count | 0..1 |
| natural_language_question_rounds | natural_language_question_rounds | 0..3 |
| authorization_epoch | authorization_epoch | >=1 |
| checkpoint_ref | checkpoint_ref | 可空 |
| checkpoint_hash | checkpoint_hash | 可空；非空时为 64 位小写 SHA-256 |

附加不变量：checkpoint_ref 与 checkpoint_hash 必须同时为空或同时存在；task identity 不可由 DTO 更新；状态迁移和 task_version CAS 由 M04 Repository/SQL Guard 执行，DTO 校验不代替数据库并发控制。

### 2.2 M04ToolInvocation 对齐现有 m04_tool_invocations

| Python 字段 | SQL 字段 | 约束 |
|---|---|---|
| tenant_id | tenant_id | UUID |
| subject_person_id | subject_person_id | UUID |
| invocation_id | invocation_id | UUID |
| task_id | task_id | UUID |
| turn_id | turn_id | UUID |
| node_ref | node_ref | 非空 OpaqueValue |
| tool_name | tool_name | 非空 OpaqueValue |
| tool_version | tool_version | 非空 OpaqueValue |
| canonical_args_hash | canonical_args_hash | 64 位小写 SHA-256 |
| node_call_number | node_call_number | 1..3 |
| idempotency_key | idempotency_key | 非空 OpaqueValue |
| receipt_ref | receipt_ref | 可空；M05 通用 Receipt 引用 |
| external_state | external_state | NOT_EXECUTED/IN_FLIGHT/SUCCEEDED/FAILED/UNKNOWN |

禁止把调用参数正文、健康数据或 Prompt 写入该账本；只存规范化参数哈希与最小回执引用。

### 2.3 JSON Schema 与 Manifest

- 由 `core_schemas.py` 唯一生成 `core_contracts.schema.json`，禁止手工编辑生成物。
- `contract_manifest.json.models` 增加 M04Task、M04ToolInvocation。
- 更新全局 Crosswalk 中模型对象、逐字段映射和 inventory_summary。
- 更新 Manifest 对应文件的 bytes/SHA-256。
- 保持 SingleSource 状态 `PROPOSED_NOT_APPROVED`；不因字段齐全变更为 APPROVED。
- 执行 `validate_p0a_python_schema_alignment.py`，不得通过跳过 Crosswalk 或降低校验要求获得 PASS。

## 3. 变更 B：补齐幂等键唯一性

### 3.1 最小 SQL 变更候选

在 `m04_tool_invocations` 上新增：

```sql
ALTER TABLE fm_v14.m04_tool_invocations
  ADD CONSTRAINT m04_tool_invocations_idempotency_unique
  UNIQUE (tenant_id, task_id, turn_id, idempotency_key);
```

该约束与已有 canonical_args_hash 唯一约束互补：

- 同参数、同工具重复调用：由现有 canonical args 唯一约束阻止重复账本记录。
- 同一幂等键被改用于不同工具或不同参数：由新增约束阻止。
- 不同 task 或 turn 可有独立的M04本地调用键作用域；但如果它们是在重试同一笔外部业务意图，必须沿用同一稳定operation intent身份，不能因新task/turn而自动产生新外部副作用。
- 发生唯一冲突时，Repository 必须读取原记录并逐项比较 task/turn/tool/version/args hash；完全相同才返回原 invocation，任何差异都返回 IDEMPOTENCY_KEY_REUSE_CONFLICT。
- 不能把唯一约束冲突当成成功回执；外部副作用仍必须由 M05 Receipt 与 UNKNOWN 对账决定。

批准前须由 M04 与 M05 Owner 确认幂等键的真实作用域、重放行为及现有调用方兼容性。

### 3.2 M04本地幂等与M05外部副作用幂等必须分层

本节与PR #34的[P0-B签核提案第4.1.1节](../20261103_研究成果转化与全架构升级/P0详细设计与验收/21_P0-B_M05Receipt正式合同决议提案与Owner签核表_V1.0.md)及M05主规格第9.1.2节对齐；两层合同均为PROPOSED_NOT_APPROVED。

- 本节3.1的`UNIQUE(tenant_id, task_id, turn_id, idempotency_key)`只约束M04任务/轮次内Invocation身份，不证明M05外部副作用已执行、未执行或已去重。
- M04 `idempotency_key`同键同内容应返回原Invocation；同键异主体、工具、版本或参数Hash必须返回冲突，不启动M05调用。不同task/turn可以拥有独立本地key；但同一外部业务意图跨task/turn恢复时，必须携带相同的稳定operation intent身份。
- M05应有独立的稳定`external_operation_key`。推荐由tenant、稳定Provider/Tool Binding命名空间及`operation_intent_ref`派生；`authorization_ref`、`authorization_epoch`、动态`scope_fingerprint`是每次调用的授权证据，不得参与外部操作身份重生成。M05候选Receipt现有`idempotency_key`命名须由P0B-05决议明确为外部键或拆分字段，不能与M04同名字段默认视为同一作用域。
- 当前M04 SQL/DTO未证明已有跨task/turn的`operation_intent_ref`。M04/M05 Owner须决定复用可跨task/turn沿用的稳定意图键，或在既有Invocation/Task逻辑DTO中增加opaque `operation_intent_ref`；这不授权新增第二Invocation表。决议前，前序UNKNOWN未对账时不得用新task/new key重做同一潜在副作用，必须HOLD并回查原Receipt。
- authorization_epoch变化时，M01重新Guard并拒绝未经许可的新副作用；原UNKNOWN只能在单独获批的只读Reconciliation purpose/Port下查询，且始终沿用原external_operation_key。无法保证Provider幂等或可靠查询的不可逆工具不得自动重试。

新增合成验收：同一operation_intent_ref跨task/turn与Worker重启保持相同外部键；同键异hash拒绝；新epoch不生成新外部键；原UNKNOWN只对账不重发；明确的新用户意图才分配新operation_intent_ref。上述均未执行，状态NOT_RUN。
## 3.3 M03/M04/M05跨模块上下文与稳定业务操作身份

本节与PR #34的[M03跨模块合同第10节](../../03_模块方案/M03_纵向患者状态与个人档案/06_M03纵向患者状态模型与个人档案读投影工程规格_V1.0候选版.md)、[M05主规格第9.1.2—9.1.3节](../../03_模块方案/M05_工具治理与MCP接入/01_M05统一工具治理与MCP接入工程规格_V0.1.md)及[P0-B签核提案第4.1.1节](../20261103_研究成果转化与全架构升级/P0详细设计与验收/21_P0-B_M05Receipt正式合同决议提案与Owner签核表_V1.0.md)对齐。以下均为联合候选合同，不代表Owner批准。

### A. M03输入边界

- M04可按当前M01 Guard读取M03 `PersonProfileProjection`和`MemoryView`，作为受限用户背景/任务上下文；不得将其当成M02健康事实主库、M02 FACT05任务事实快照、M01授权凭证或M11正式计划。
- 临床事实和高影响证据必须回到M02授权Read Port及精确`fact_version_ref`；需要固定任务输入时使用M02 FACT05 FactSnapshot候选。HIGH门禁仍依赖M02 VERIFIED ObservationGroup、规则版本和M08安全门禁，不能从M03摘要、偏好或投影推导观察组数。
- M04拥有DecisionContext、Working Memory、预算、DAG、ExecutionAttempt与Checkpoint。Checkpoint可记录最小M03/M02来源引用、版本向量和Hash，不复制整份MemoryView、PersonProfileProjection或健康事实正文。恢复时回源并重新Guard。
- 非临床跨任务偏好Owner/确认Port尚未批准；M04只可在当前任务临时上下文中按明确有效期使用。临床偏好/过敏/药物/症状等健康陈述转M02/HFG。M03不默认拥有第二份Preference/Memory主记录。
- M03来源或投影变化事件只有在P0-C正式注册、Owner与消费者签核后才能用于生产失效通知；事件只触发M04依赖重算，不直接修改M04任务状态或预算。未注册前，恢复/关键动作仍须主动读取源Owner并重新Guard。

### B. M04业务意图身份与M05外部键

**当前缺口：** 根级`m04_tasks`和`m04_tool_invocations`均未显示一个可跨Task/Turn持久沿用的`operation_intent_ref`。M04候选`idempotency_key`唯一约束只在`tenant/task/turn`范围，不能独立保证同一业务意图跨新Task仍复用外部操作身份。

1. **M04生成并拥有`operation_intent_ref`。** 在M04把用户请求归一为一个明确的业务副作用意图、准备创建ActionIntent/PlanNode时生成opaque引用；同一意图的重规划、Task/Turn续接、Worker重启、模型切换和传输重试必须沿用原引用。只有明确独立的新业务意图才生成新引用。
2. **持久化落点待CR。** 当前SQL/DTO尚无该字段。M04 Owner应优先把它纳入既有Task intake / ActionIntent / PlanNode的逻辑合同和持久化上下文；精确列/字段位置、迁移及Manifest映射须在M04 CR中另行裁决。不得用task_id、turn_id、node_ref或trace_id冒充；不得因此新增第二Invocation表。没有可靠原引用时HOLD，不猜测为新意图。
3. **M04本地调用键保持局部作用域。** `idempotency_key`仍绑定tenant/task/turn及主体、工具Binding、版本、参数Hash和调用节点；新Task/Turn可拥有新的本地Invocation键，但同一外部业务意图必须继续携带相同`operation_intent_ref`。
4. **M05生成稳定外部键。** M05按`tenant + subject + provider_operation_namespace + operation_intent_ref`生成或分配`external_operation_key`。`provider_operation_namespace`应标识稳定Provider账户/租户空间和逻辑操作类型，不随ToolBinding、Adapter、MCP协议或代码版本变化。M05首次生成后必须在经批准的Receipt Archive/去重存储中持久化实际键；密钥轮换不得改变已存在的外部键。
5. **授权与幂等分离。** `authorization_ref`、`authorization_epoch`、`scope_fingerprint`、task/turn、Worker/lease、trace及tool/adapter版本不参与外部键重生成。每次新副作用仍须M01当前Guard；epoch/scope变化时DENY/HOLD，不得换新键绕过原UNKNOWN。原UNKNOWN只允许在单独获批的只读Reconciliation purpose/Port下使用原键查询。
6. **Receipt责任边界。** M05签发不可变ToolExecutionReceipt及追加式ReconciliationReceipt；M04只在自己的Invocation/Checkpoint中持有`receipt_ref`和受控状态投影，不复制Receipt正文；M05不得写M04调用账本。`external_operation_ref`是Provider返回引用，不是`external_operation_key`。

### C. 必须新增到联合验收的向量（NOT_RUN）

| ID | 场景 | 预期 |
|---|---|---|
| M04-M03-01 | M04从M03读取MemoryView/ProfileProjection | 仅作为只读上下文；临床事实回到M02；当前M01 Guard有效 |
| M04-M03-02 | M03来源变化/撤权/偏好撤回 | 事件仅触发依赖重算；M04恢复时重新Guard和回源，不复制旧内容 |
| M04-M05-01 | 同一operation_intent_ref跨Task/Turn/Worker重启 | M05始终复用同一external_operation_key |
| M04-M05-02 | 同一外部键、canonical_args_hash不同 | 冲突拒绝；不产生第二次副作用 |
| M04-M05-03 | authorization_epoch或scope变化 | 外部键不变；新副作用先经M01 Guard，未授权则HOLD |
| M04-M05-04 | 外部操作已执行但Receipt写入失败 | 恢复后用原外部键先对账，不重发副作用 |
| M04-M05-05 | Provider/账户/操作语义发生实质变化 | 不静默生成新命名空间重发；HOLD并要求Owner裁决 |

**本节不授权修改SingleSource SQL/Python/JSON Schema/Manifest，不授权新增物理表或生产Receipt Archive。** M04/M05/M01/M00/Security/Privacy Owner联合批准并形成CR前，`operation_intent_ref`字段映射、P0B-05外部键方案和所有新增验收均保持PROPOSED_NOT_APPROVED / NOT_RUN。
## 4. 变更 C：HIGH 观察组计数不得由调用方自报

### 4.1 当前缺陷

`M04PathwayHypothesisProposal.independent_observation_groups` 当前是调用方提交的正整数。Python 仅检查计数不超过不同 fact_version 数；SQL 仅检查大于 0，并允许 HIGH 在计数不少于 2 且异常程度为 SIGNIFICANT 时通过。

这些约束不能证明不同 fact_version 来自不同标本或采集事件。同一标本多指标、同一报告重复上传可能被错误计为独立观察组。

### 4.2 过渡期安全行为

在 M02 ObservationGroup/Member 权威关系、M02 ReadPort、分组规则版本与核验回执尚未获得 Owner/CR 批准并完成 PG16 验收前：

1. 外部 Draft 不接受 `independent_observation_groups` 作为可信证据。
2. 未取得 M02 VERIFIED ObservationGroup 结果时，组数按 UNKNOWN/NOT_EVALUATED 处理，不能把 fact_version 数量当观察组数。
3. HIGH 必须 fail closed；不得由 LLM、调用方或 M04 DTO 自报计数放行。
4. 不在 M04 建第二套 ObservationGroup 表；分组权威属于 M02。
5. 未来启用 HIGH 前，Final Assessment 必须绑定 M02 的 subject、grouping_rule_version、grouping_rule_sha256、ObservationGroup refs 和验证状态，并由受控服务重算 distinct group 数。

**待 Owner 决定的实现方式：** 将 Draft/Final Assessment 拆成两个 DTO；或保留单 DTO 但由内部构造器生成派生字段。不得仅把外部整数改成可选字段后就声称可信度问题已解决。

## 5. 验收矩阵

| ID | 类别 | 测试 | 预期 |
|---|---|---|---|
| M04-DTO-01 | 正向 | M04Task 合法 L1/L2/L3 状态及预算边界 | PASS |
| M04-DTO-02 | 负向 | 非法 runtime_state | 拒绝 |
| M04-DTO-03 | 负向 | steps_used > max_steps_per_turn | 拒绝 |
| M04-DTO-04 | 负向 | checkpoint_ref 与 checkpoint_hash 只提供一个 | 拒绝 |
| M04-DTO-05 | 正向 | M04ToolInvocation 合法字段与 UNKNOWN 状态 | PASS |
| M04-DTO-06 | 负向 | 非 64 位小写 canonical_args_hash | 拒绝 |
| M04-DTO-07 | 负向 | node_call_number 为 0 或 4 | 拒绝 |
| M04-IDEM-01 | 并发 | 同 task/turn/idempotency_key + 同工具/版本/参数并发提交 | 仅一个逻辑 invocation |
| M04-IDEM-02 | 负向 | 同 task/turn/key 但不同 canonical_args_hash | IDEMPOTENCY_KEY_REUSE_CONFLICT |
| M04-IDEM-03 | 负向 | 同 task/turn/key 但不同 tool_name/tool_version | IDEMPOTENCY_KEY_REUSE_CONFLICT |
| M04-IDEM-04 | 正向 | 不同 task 或不同 turn 使用相同 key | 按批准的作用域独立 |
| M04-IDEM-05 | 并发 | 两事务同时提交同一 key | 唯一约束保证只存在一条账本记录 |
| M04-HIGH-01 | 负向 | 调用方自报 independent_observation_groups=2，实际无 M02 组回执 | 不得 HIGH |
| M04-HIGH-02 | 负向 | 同一 specimen 的多指标/多 assay | distinct group 仍为 1 |
| M04-HIGH-03 | 负向 | 同一报告重复上传/OCR 重跑 | 不增加组数 |
| M04-HIGH-04 | 负向 | UNKNOWN/UNVERIFIED/NOT_EVALUATED 分组状态 | 不得 HIGH |
| M04-HIGH-05 | 正向 | 两个独立且已 VERIFIED 的 M02 ObservationGroup，并满足其他全部门禁 | 仅允许进入后续独立验证，不自动形成医疗结论 |
| M04-HIGH-06 | 负向 | M02 grouping rule/version/hash 不匹配 | 不得 HIGH |

### 5.1 必须分层记录的验证

- Python DTO 单元测试。
- Python ↔ JSON Schema 静态对齐。
- SQL DDL 编译及约束验证。
- PG16 独立合成库正向、负向和并发测试。
- M02 ObservationGroup ReadPort 集成测试。
- M05 Receipt/UNKNOWN 对账测试。
- 独立 Judge 对 HIGH 证据链重算。

没有真实运行日志的测试保持 NOT_RUN。Python 测试通过不能替代 PG16 或并发验收。

## 6. 实施顺序与审批门禁

1. M04 Owner：确认 M04Task/M04ToolInvocation 字段、状态、预算与 CAS 语义。
2. M05 Owner：确认 idempotency_key 作用域、冲突返回与 Receipt/UNKNOWN 行为。
3. M02 Owner：确认 ObservationGroup/Member 的权威字段、规则版本、HMAC与 ReadPort。
4. M04/M02 Owner：确认 HIGH fail-closed 过渡策略和未来启用条件。
5. 获得正式 CR 决议后，才修改 SingleSource Python/SQL/Schema/Manifest/Crosswalk。
6. 在全新 `fm_v14_synthetic_*` PG16 数据库执行真实 DDL、权限、并发和回滚验收。
7. 更新证据后再判断是否可进入后续 PR；本候选不授权合并 main。

## 7. 当前结论

- M04Task/M04ToolInvocation：字段映射明确，待补 Python/JSON Schema 与自动化测试。
- idempotency_key：存在真实约束缺口，待 M04/M05 Owner 决定并批准最小唯一约束。
- HIGH 观察组计数：属于数据可信度 P0；在 M02 可验证来源链未完成前必须 fail closed。
- M04-CR-06：仍为 OPEN_NOT_APPROVED；本候选不扩展其持久化表。
- PG16：本轮未执行，全部相关数据库验收为 NOT_RUN。
