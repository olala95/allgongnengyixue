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
