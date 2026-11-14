# M02 / M04 / M16 / M17 Python–SQL 字段交叉核对与变更提案

> **文档性质：REVIEW_ONLY / NON-AUTHORITATIVE / CR_NOT_APPROVED**
>
> 本文是字段交叉核对、Before/After 映射、Schema/Registry/Manifest 变更提案和验收合同。它不是 SingleSource，不授权数据库迁移、生产编码、合并 main 或替任何模块 Owner 签核。

## 0. 基线、范围与证据状态

### 0.1 唯一核对基线

- Repository：`olala95/allgongnengyixue`
- Baseline branch：`cleanup/20261105-singlesource-physical-consolidation`
- Baseline commit：`47433af0c0d7610f1176c55b8cd6d9ec4d6df024`
- PR #21：`engineering/20261105-m02-m04-m16-m17-contracts` 已同步cleanup base `47433af0c0d7610f1176c55b8cd6d9ec4d6df024`；本次字段复核分支保持Draft。cleanup相对先前审计祖先新增的提交更新了CI workflow、全量文件索引和Judge隔离Runbook；相关SingleSource Blob SHA已逐项固定在下表。
- 本文所有 Before 字段、DDL、函数和权限均以该 cleanup tip 的 `00_权威合同_SingleSource/` 为准。不得把 P1/R03 旧分支的 SQL、字段映射或测试文件覆盖到此基线。

### 0.2 本次读取的权威候选文件

| 文件 | cleanup Git blob SHA | 字节数 |
|---|---|---:|
| `core_schemas.py` | `476dbdf8fbb4c967eb50750eeb5a0d6594300052` | 89,464 |
| `deep_patch_models.py` | `9b7ca9d61f50c56b4bdeffad9e41f0a152eff0f9` | 15,449 |
| `core_contracts.sql` | `9780e05fb799fe2633c1335a1864c13984c9d669` | 169,220 |
| `core_contracts.schema.json` | `ceb14224431c40e665dd8c03223696c9833626ac` | 273,042 |
| `ownership_registry.json` | `fa192869c6358d1cf28e81db3a54b6f4dbd9c4e7` | 38,595 |
| `contract_manifest.json` | `35bc3c5645f771d68e813037d102cc3c54d28f32` | 8,835 |
| `m16_recursive_path_contract.sql` | `24632aa2173701be3b61edb22212a73a9c0a2919` | 10,251 |
| `m16_m03_reference.py` | `2d9f877c1a274f3ef06fb86addb40de68c6e63f4` | 16,056 |
| `m16_retrieval_extensions.sql` | `c59d47607984ffd8b39435d7324e841fb69d31da` | 4,607 |
| `m16_synthetic_pathway_seed.json` | `deb12b4cc2dac9ff22f8528e59e31ab50cc3a7e5` | 246,856 |

### 0.3 审批及执行状态

- 当前 `ownership_registry.json.status=PROPOSED_NOT_APPROVED`。
- 当前 M16、M17 module additions 均为 `S1_NOT_APPROVED`，`production_enabled=false`。
- R03-CR-01 / Issue #18、R03-CR-04 / Issue #19、R03-CR-07 / Issue #20 均未批准。
- PR #17（cleanup 物理归位）及 PR #21 均未合并。
- 本次只读检查了 core_schemas.py、deep_patch_models.py、SQL、Schema、Registry、Manifest、已有测试和私有 Judge 仓库目录/README/Manifest；没有读取、复制或公开私有 Oracle 内容及其指纹。
- 没有执行 PG16。当前执行环境没有 `psql`、`postgres` 或 Docker；cleanup 仓库也没有 PG16 Actions 工作流，只有 SingleSource layout/link 检查工作流。

---

## 1. 核对结论与必须先纠正的基线误差

1. **M02**：`FactVersion` 与 `m02_health_facts` 大部分同名字段一致；缺少 `source_context_kind`。当前没有可核验的 ObservationGroup/Member 规范化关系。
2. **M04**：`independent_observation_groups` 当前由调用方/Python DTO 提供，SQL 仅检查大于 0；它不能证明独立来源。路径边以 UUID 数组保存，缺少 graph Release 复合绑定。
3. **M16**：cleanup SQL 已经是有界 PL/pgSQL FIFO BFS，不应再按旧方案重建递归 CTE。当前 Python 和 SQL 的 frontier 均按整个待处理队列计数，不是“每层分别计数”。SQL 仍缺 Python 已有的 request/result/path SHA 输出。
4. **M16 合成门禁**：cleanup 当前 `m16_release_active` 并非纯生产门禁；它含有合成分支，而且同时被 RAG、图谱投影、节点/边 RLS 和 Embedding 门禁复用。CR-07 原“active 只允许 production”前提与当前 SQL 不符，必须先修订 CR。
5. **M17**：技术回执、审核工作项、专业决定模型与 SQL 有若干字段/约束不对齐；M17 当前缺少读取 M04 假设链、M16 历史图谱及 M05 通用 Receipt 的受控 ReviewPort。
6. **测试**：现有 Python 测试不能代替 SQL 真实验收。当前 M16 PG16 脚本主要是负向断言，没有真实正向 BFS；M17 PG16 脚本主要检查权限/触发器存在，没有完整的正向审核流程和并发验收。

---

## 2. M02 字段映射

### 2.1 `FactVersion` → `m02_health_facts`

| Python 字段 | cleanup SQL 对应 | Before | After |
|---|---|---|---|
| `contract_kind` | 无独立列 | Pydantic discriminator | 保留为 Schema discriminator，不新增数据库列 |
| `record_kind` | `record_kind` | 一致，SQL 固定 FACT | 不变 |
| `tenant_id` | `tenant_id` | 一致 | 不变 |
| `subject_person_id` | `subject_person_id` | 一致 | 不变 |
| `fact_id` | `fact_id` | 一致 | 不变 |
| `fact_version_id` | `fact_version_id` | 一致 | 不变 |
| `version_no` | `version_no` | 一致 | 不变 |
| `fact_type` | `fact_type` | 一致 | 不变 |
| `metric_code` | `metric_code` | 一致 | 不变 |
| `source_ref` | `source_ref` | 一致 | 不变 |
| `source_context_ref` | `source_context_ref` | 一致但仅 OpaqueValue | 保留；不得单凭非空认定来源身份已验证 |
| `source_tier` | `source_tier` | 一致 | 不变 |
| `source_origin` | `source_origin` | 一致 | 不变 |
| `ingestion_method` | `ingestion_method` | 一致 | 不变 |
| `source_check_state` | `source_check_state` | 一致 | 不变 |
| `asserted_by_actor_ref` | `asserted_by_actor_ref` | 一致 | 不变 |
| `recorded_by_actor_ref` | `recorded_by_actor_ref` | 一致 | 不变 |
| `submitted_by_actor_ref` | `submitted_by_actor_ref` | 一致 | 不变 |
| `professional_review_ref` | `professional_review_ref` | 一致 | 不变 |
| `effective_time` | `effective_time` | 一致 | 不变 |
| `effective_date` | `effective_date` | 一致 | 不变 |
| `effective_time_precision` | `effective_time_precision` | 一致 | 不变 |
| `effective_period` | `effective_period` | 一致 | 不变 |
| `recorded_time` | `recorded_time` | 一致，SQL 有默认值 | 不变 |
| `valid_from` | `valid_from` | 一致 | 不变 |
| `valid_until` | `valid_until` | 一致 | 不变 |
| `ttl_policy_ref` | `ttl_policy_ref` | 一致 | 不变 |
| `raw_value` | `raw_value` | 一致 | 不变 |
| `raw_unit` | `raw_unit` | 一致 | 不变 |
| `normalized_value` | `normalized_value` | 一致 | 不变 |
| `normalized_unit` | `normalized_unit` | 一致 | 不变 |
| `unit_dictionary_version` | `unit_dictionary_version` | 一致 | 不变 |
| `missing_reason` | `missing_reason` | 一致 | 不变 |
| `hfg_decision_ref` | `hfg_decision_ref` | 一致 | 不变 |
| `payload_schema_ref` | `payload_schema_ref` | 一致 | 不变 |
| `panel_group_ref` | `panel_group_ref` | 一致；FK 指向 `m02_panel_groups` | 不变；明确它只表达检测面板/曲线 |
| `assay_method_code` | `assay_method_code` | 一致 | 不变 |
| `lab_ref_low` | `lab_ref_low` | 一致 | 不变 |
| `lab_ref_high` | `lab_ref_high` | 一致 | 不变 |
| `functional_opt_low` | `functional_opt_low` | 一致 | 不变 |
| `functional_opt_high` | `functional_opt_high` | 一致 | 不变 |
| `abnormal_flag` | `abnormal_flag` | 一致 | 不变 |
| `structured_payload_json` | `structured_payload_json` | 一致 | 不变 |
| `physiological_context` | `physiological_context` | 一致 | 不变 |
| `tier2b_confirmation` | `tier2b_confirmation` | 一致 | 不变 |
| `observation_granularity` | `observation_granularity` | 一致 | 不变 |
| `aggregation_receipt_ref` | `aggregation_receipt_ref` | 一致 | 不变 |

SQL-only 字段必须明确分类，不能误加进 FactVersion 输入：

| SQL 字段 | 当前用途 | 处理 |
|---|---|---|
| `expected_version` | 写入时 CAS 版本预期 | 保留在 M02 写命令/写入 Port，不加入不可变 FactVersion |
| `source_weight` | 根据 source_tier 生成的 STORED 列 | 保留数据库派生；Python 参考权重与 SQL 做黄金向量一致性测试 |
| `decision_outcome` | 固定 ACCEPTED 并参与 HFG 复合 FK | 保留数据库不变量，不作为调用方字段 |
| `payload` | 数据库兼容/事件信封，默认含 record_kind | 明确与 structured_payload_json 的关系；不得形成第二份可独立修改的事实正文 |

**新增字段：**

| 字段 | Before | After |
|---|---|---|
| `source_context_kind` | Python/SQL/Schema 均不存在；来源类型隐含在 OpaqueValue | 三端增加同一枚举：REPORT_FIELD、SPECIMEN、COLLECTION_EVENT、DEVICE_SESSION、SELF_REPORTED_EVENT、OTHER_VERIFIED、UNKNOWN；默认 UNKNOWN |
| ObservationGroup 关系 | 只有 source_context_ref、panel_group_ref，不能证明来源/采集事件可区分 | 新增 M02 内部 ObservationGroup/Member；不把 group 身份塞进 FactVersion，也不把 PanelGroup 改作 ObservationGroup |

### 2.2 ObservationGroup / Member 候选 SQL 与字段合同

若 M02 Owner 不能证明现有 `source_context_ref` 已具备稳定唯一、可版本化、可撤回、可重放的来源身份，才新增以下两表：

**`m02_observation_groups`（M02 唯一写入 Owner）**

- `tenant_id`
- `subject_person_id`
- `observation_group_ref`
- `grouping_rule_version`
- `grouping_rule_sha256`
- `grouping_basis`：COLLECTION_EVENT_REF / SPECIMEN_REF / VERIFIED_SOURCE_CONTEXT
- `source_identity_hmac`
- `source_identity_key_version`
- `verified_by_actor_ref`
- `verified_at`
- `created_at`

键合同：

- PK：`(tenant_id, subject_person_id, observation_group_ref, grouping_rule_version)`
- UNIQUE：`(tenant_id, subject_person_id, grouping_rule_version, grouping_basis, source_identity_key_version, source_identity_hmac)`
- 同一 tenant + grouping_rule_version 必须绑定唯一 grouping_rule_sha256 与 source_identity_key_version；在同一事务 advisory lock 内验证后再插入。
- HMAC 输入必须包含 tenant、subject、grouping_basis、规范化来源身份；密钥由 M02 受控服务/KMS 管理，PostgreSQL 不持有密钥。
- HMAC 不进入公共 CoreContract、API、LLM Prompt、普通日志、公开 Issue 或 M17 Judge 输入。

**`m02_observation_group_members`（M02 唯一写入 Owner）**

- `tenant_id`
- `subject_person_id`
- `observation_group_ref`
- `grouping_rule_version`
- `fact_version_id`
- `assigned_by_actor_ref`
- `assigned_at`

键合同：

- FK 绑定 group 的 tenant + subject + group_ref + rule_version。
- FK 绑定 `m02_health_facts(tenant_id,fact_version_id,subject_person_id)`。
- UNIQUE `(tenant_id,subject_person_id,grouping_rule_version,fact_version_id)`，同一规则版本下一个 fact_version 只能属于一个组。
- 两表均 append-only、RLS、M02 写入；M04/M17 仅通过 subject-scoped 最小列 ReadPort 读取。

### 2.3 M02 正向、负向、并发测试

| ID | 类型 | 输入/动作 | 通过标准 |
|---|---|---|---|
| M02-P01 | 正向 | 同一标本多个指标、多个 assay | 只形成一个 ObservationGroup |
| M02-P02 | 正向 | 两个可核验的不同采集事件 | 形成两个不同组 |
| M02-P03 | 正向 | 同一报告含多个标本且每个标本身份可核验 | 按标本/采集事件分组，不按报告分组 |
| M02-P04 | 正向 | 同一组成员跨报告出现 | 组身份稳定，事实来源仍分别追溯 |
| M02-N01 | 负向 | 同一标本不同指标/不同 assay 被计成多组 | Judge 重算失败 |
| M02-N02 | 负向 | 同一报告重复上传/OCR 重跑 | 不增加组数 |
| M02-N03 | 负向 | 仅有 REPORT_FIELD 或 UNKNOWN，没有可核验 specimen/event | UNVERIFIED，不得计入 HIGH |
| M02-N04 | 负向 | 同一 fact_version 在同一 rule_version 加入两个组 | UNIQUE/FK 拒绝 |
| M02-N05 | 负向 | 跨 tenant/subject 引用 group/member | FK/RLS 拒绝 |
| M02-N06 | 负向 | M04/M17/普通角色读取 source_identity_hmac | 权限拒绝 |
| M02-C01 | 并发 | 两事务同时插入相同 tenant/subject/rule/HMAC | 唯一组仅创建一次，另一事务命中同组或得到可审计冲突 |
| M02-C02 | 并发 | 两事务将同一 fact_version 分配给不同 group | 最终仅一个成员关系成功 |
| M02-C03 | 并发 | 同一 rule_version 同时提交不同 rule_sha/key_version | 锁内校验只允许一个版本合同 |
| M02-C04 | 并发 | HMAC key 轮换期间并发分组 | 新旧 key 版本按显式迁移规则处理，不静默重复建组 |

---

## 3. M04 字段映射

### 3.1 `ClinicalHypothesis` → `m04_clinical_hypotheses` + `m04_hypothesis_evidence`

| Python 字段 | SQL 对应 | Before / After |
|---|---|---|
| `contract_kind` | 无独立列 | 保留为 Schema discriminator |
| `record_kind` | parent.record_kind | 一致，固定 HYPOTHESIS |
| `tenant_id` | parent.tenant_id | 一致 |
| `subject_person_id` | parent.subject_person_id | 一致 |
| `hypothesis_id` | parent.hypothesis_id | 一致 |
| `task_id` | parent.task_id | 一致 |
| `hypothesis_version` | parent.hypothesis_version | 一致 |
| `hypothesis_code` | parent.hypothesis_code | 一致 |
| `evidence_version_refs` | `m04_hypothesis_evidence.fact_version_id` | Python 数组映射为规范化关联行；不在 parent 表增加数组 |
| `knowledge_release_refs` | parent.knowledge_release_refs | 一致；SQL 已检查 cardinality > 0 |
| `rule_release_ref` | parent.rule_release_ref | 一致 |
| `status` | parent.status | 一致 |
| `created_at` | parent.created_at | 一致，SQL 默认 clock_timestamp |

### 3.2 `M04PathwayHypothesisProposal` → `m04_pathway_hypothesis_assessments`

| Python 字段 | cleanup SQL 对应 | Before | After |
|---|---|---|---|
| `contract_kind` | 无独立列 | discriminator | 不变 |
| 继承的 tenant/subject/hypothesis/version | assessment 复合主键及 parent FK | 一致 | 不变 |
| 继承的 `task_id`、`hypothesis_code`、`status`、`created_at` | `m04_clinical_hypotheses` | 分表保存 | 不变 |
| `evidence_version_refs` | `m04_hypothesis_evidence` | 关系表保存 | 不变 |
| `knowledge_release_refs` | parent 数组；assessment 当前只有单数 `knowledge_release_ref` | 语义不完整 | 新增明确选定的 `knowledge_release_ref`，必须属于 parent.knowledge_release_refs |
| `pathway_code` | assessment.pathway_code | 一致 | 不变 |
| `graph_path_edge_refs` | assessment.graph_path_edge_refs uuid[] | 无 graph Release 复合 FK，顺序/连续性不可由数组本身证明 | 从权威 Proposal 输入中移除；改由规范化路径边关系表派生 |
| `retrieval_receipt_ref` | assessment.retrieval_receipt_ref | 一致，但与 M05 通用 Receipt 容易混淆 | 明确为 M16 领域检索结果引用；M05 通用 Receipt 仍由调用账本 receipt_ref 指向 |
| `m07_ratio_receipt_refs` | assessment.m07_ratio_receipt_refs | 一致 | 不变，逐项验证 subject/release/receipt |
| `m08_rule_eval_receipt_ref` | assessment.m08_rule_eval_receipt_ref | 一致 | 不变，绑定精确 M08 Receipt |
| `evidence_tier` | assessment.evidence_tier | 一致 | 不变 |
| `grade_level` | assessment.grade_level | 一致 | 不变 |
| `independent_observation_groups` | assessment.independent_observation_groups | Python `Field(ge=1)`；SQL `CHECK(>0)`；当前两端均拒绝0且都信任外部计数 | 移除调用方写入；由M02 group/member关系派生；若保留输出字段则Python/SQL均允许0，HIGH仍要求VERIFIED且distinct组数≥2 |
| `abnormality_severity` | assessment.abnormality_severity | 一致 | 不变 |
| `confidence_band` | assessment.confidence_band | 一致；HIGH 只检查计数和 SIGNIFICANT | HIGH 还必须要求 VERIFIED 分组状态、distinct M02 group 数 ≥2、完整证据与反证、M16 双 Release/完整路径、M08 门禁 |
| `intervention_target` | assessment.intervention_target | 一致 | 不变；仍不构成行动授权 |
| `alternative_explanation_refs` | assessment.alternative_explanation_refs | 一致 | 不变，保留非空约束 |
| `is_diagnosis` | assessment.is_diagnosis | 一致，固定 false | 不变 |

### 3.3 M04 新增字段与关系

Final Proposal（只能由 M04 受控服务构造）新增：

- `knowledge_release_ref`：当前评估实际使用的知识 Release；必须属于 parent.knowledge_release_refs。
- `graph_release_ref`：本次路径评估使用的图谱 Release。
- `path_query_invocation_id`：指向 M04 调用账本中的 M16_PATH_QUERY 调用。
- `selected_path_indexes`：选择的 M16PathQueryResult 路径序号。
- `observation_group_rule_version`
- `observation_group_rule_sha256`
- `observation_group_verification_state`：VERIFIED / UNVERIFIED / NOT_EVALUATED
- `observation_group_refs`：M02 已验证 ObservationGroup 引用集合
- `independent_observation_groups`：仅作派生/兼容输出，必须等于 M02 关系重算结果。

Draft DTO 不允许 LLM 提交上述 Release、路径调用、观察组计数/引用作为已验证事实。Final Proposal 必须经 M02/M16/M05 受控 Port 重建。

新增规范化关联：

**`m04_pathway_assessment_observation_groups`**

- tenant_id、subject_person_id、hypothesis_id、hypothesis_version
- observation_group_ref、grouping_rule_version
- PK：`(tenant_id,hypothesis_id,hypothesis_version,observation_group_ref)`
- FK：assessment 主体及 M02 observation_groups 的 tenant/subject/group/rule_version。

**`m04_pathway_assessment_edges`**

- tenant_id、subject_person_id、hypothesis_id、hypothesis_version
- graph_release_ref、path_index、edge_position、edge_id
- PK：`(tenant_id,hypothesis_id,hypothesis_version,path_index,edge_position)`
- FK：assessment 的 tenant/subject/hypothesis/version/graph_release_ref；以及 `m16_kg_edges(tenant_id,release_ref,edge_id)`，其中 graph_release_ref = release_ref。
- 由 M04 写入，M16 边表仍由 M16 写入；受控事务/延迟约束检查同一路径边顺序、节点连续性、release 一致性。
- 不新建第二套 M16 图数据库，也不在 M04 表中复制边正文。

### 3.4 M04 Task 与调用账本 Python 缺口

cleanup SQL 有 `m04_tasks` 和 `m04_tool_invocations`，但当前 `core_schemas.py` 没有对应的 M04Task、M04ToolInvocation Python 模型。

M04Task SQL 字段为：

- tenant_id、subject_person_id、task_id、task_version、turn_id
- complexity_level、runtime_state
- max_steps_per_turn、steps_used、repair_count、natural_language_question_rounds
- authorization_epoch、checkpoint_ref、checkpoint_hash

After：新增 M04Task typed model，逐项对齐状态枚举、步数/修复/追问预算、授权 epoch 和 checkpoint 引用；task_version 与 runtime_state 的并发更新必须使用 CAS/状态机约束。

M04ToolInvocation SQL 字段为：

- tenant_id、subject_person_id、invocation_id
- task_id、turn_id、node_ref
- tool_name、tool_version
- canonical_args_hash
- node_call_number
- idempotency_key
- receipt_ref
- external_state

After：增加严格 DTO 与 SQL 对齐；保持当前 SQL 的唯一键、node_call_number 预算和 UNKNOWN 状态语义。不得另建第二套 Attempt/Receipt 表；M04-CR-06 ExecutionAttempt/Checkpoint 是否归入本基线仍须由 M04/M00 Owner 确认。

### 3.5 M04 正向、负向、并发测试

| ID | 类型 | 输入/动作 | 通过标准 |
|---|---|---|---|
| M04-P01 | 正向 | 0 个已验证观察组的机制候选 | 可保留 MECHANISM_ONLY/LOW，不得 HIGH |
| M04-P02 | 正向 | 2 个不同且已验证的 M02 观察组，异常 SIGNIFICANT，其他门禁满足 | 仅通过 HIGH 的观察组必要条件；仍需全部其他门禁 |
| M04-P03 | 正向 | 正确 knowledge_release_ref + graph_release_ref + path invocation + M05 Receipt | 关联链完整且哈希一致 |
| M04-P04 | 正向 | 路径边按 path_index/edge_position 写入且连续 | 受控事务通过 |
| M04-N01 | 负向 | LLM 自报 independent_observation_groups=2，但只有 1 个 M02 group | 拒绝 HIGH |
| M04-N02 | 负向 | group 状态 UNVERIFIED/NOT_EVALUATED | 拒绝 HIGH |
| M04-N03 | 负向 | 同一标本多个指标/assay 被算作多个组 | Judge 重算失败 |
| M04-N04 | 负向 | path edge 属于另一 graph_release_ref | FK/服务验证拒绝 |
| M04-N05 | 负向 | 路径边顺序、节点连续性、path_index 不一致 | 拒绝持久化/独立 Judge FAIL |
| M04-N06 | 负向 | M16 结果 TRUNCATED/TIMEOUT/WAIT_RELEASE 或 request/result hash 不匹配 | 不得 HIGH，不得持久化为完整路径证据 |
| M04-N07 | 负向 | M05 通用 Receipt ref 与 M16 领域 result ref 混用 | DTO/Port 拒绝 |
| M04-C01 | 并发 | 两事务同时创建同一 hypothesis/version assessment | PK/CAS 保证只产生一个有效版本 |
| M04-C02 | 并发 | 同一 invocation 并发重复提交相同 idempotency_key | 当前 SQL 无 idempotency_key UNIQUE，基线需先暴露重复写入风险；批准并实施唯一约束/幂等 Port 后才可只产生一个逻辑调用 |
| M04-C03 | 并发 | M02 分组规则升级与 M04 assessment 写入同时发生 | assessment 只能绑定一个确定 rule_version；旧版本不被覆盖 |
| M04-C04 | 并发 | M16 Release 撤回与 M04 assessment 写入并发 | 按受控快照/事务语义阻止使用失效 Release，并追加重评估事件 |

---

## 4. M16 字段与 SQL 函数映射

### 4.1 有物理表的模型

| Python 模型/字段 | SQL 对应 | Before / After |
|---|---|---|
| `M16KnowledgeRelease.tenant_id` | m16_knowledge_releases.tenant_id | 一致 |
| `release_ref` | release_ref | 一致 |
| `release_version` | release_version | 一致 |
| `baseline_release_ref` | baseline_release_ref | 一致 |
| `environment_scope` | environment_scope | 一致 |
| `approval_status` | approval_status | 一致 |
| `enabled` | enabled | 一致 |
| `manifest_sha256` | manifest_sha256 | 一致 |
| `manifest_artifact_ref` | manifest_artifact_ref | 一致 |
| `expert_approval_refs` | expert_approval_refs | 一致 |
| `signature_ref` | signature_ref | 一致 |
| `valid_from` / `valid_until` | valid_from / valid_until | 一致 |
| SQL-only `created_at` | created_at DEFAULT clock_timestamp | 数据库审计元数据；不强行加入创建请求 DTO，若需读取则另设只读 Read DTO |
| `M16KGNode` tenant/release/node/canonical_code/node_type/label/pathway_codes/metric_code/evidence_source_ref/caution/clinical_use | m16_kg_nodes 同名列 | 字段对应；Python 把 clinical_use 固定为 MECHANISTIC_CONTEXT_ONLY，SQL 当前只有 DEFAULT，没有同等 CHECK，After 增加 CHECK |
| `M16KGEdge` tenant/release/edge/from/to/relation/pathway/enzyme/evidence/tier/grade/semantics/condition/M08 binding/clinical_causality_claim | m16_kg_edges 同名列 | 一致；保留 SQL 的复合 FK 和 clinical_causality_claim=false |
| `M16CanonicalChunk` tenant/release/chunk/source/source_version/content/content_sha256/excerpt_locator/study_design/evidence_tier/grade_level/population_scope_codes/exclusion_scope_codes/claim_scope_code/jurisdiction/language/curation_decision_ref/non_personal_content | m16_kb_canonical_chunks 同名列 | 字段对应；SQL-only search_id 为 GENERATED IDENTITY，不进入 Python 输入 |
| `M16QuarantineEntry.quarantine_id` | m16_kb_staging_quarantine.quarantine_id | 一致 |
| `source_url` | source_url | 一致 |
| `content_sha256` | content_sha256 | 一致 |
| `retrieval_policy_ref` | retrieval_policy_ref | 一致 |
| `scrubber_receipt_ref` | scrubber_receipt_ref | 一致 |
| `fetched_at` | fetched_at | 一致 |
| `status` | status | 一致，固定 PENDING_EXPERT_CURATION |
| `eligible_for_rag` | eligible_for_rag | 一致，固定 false |
| `executable_instructions_allowed` | executable_instructions_allowed | 一致，固定 false |
| Python 缺少 `tenant_id` | SQL tenant_id NOT NULL | After：补入 Python 模型 |
| Python 缺少 `source_external_id` | SQL source_external_id | After：明确为可选非患者来源元数据，补入模型或声明为 DB-only metadata |
| Python 缺少 `sanitized_content_ref` | SQL sanitized_content_ref NOT NULL | After：补入 Python 模型；引用清洗后的隔离内容，不暴露原始内容给运行时 |
| SQL-only `search_id` | quarantine 表无此列 | 不新增；当前 SQL 没有 quarantine embedding/index，保持隔离 |

### 4.2 DTO-only 模型及其 SQL 实现缺口

| Python 模型 | Python 字段 | 当前 SQL 对应 | After |
|---|---|---|---|
| `M16PathQuery` | release_ref、start_node_code、pathway_code、direction、allowed_relations、max_depth、max_rows、max_frontier、max_expansions、statement_timeout_ms、include_action_constraints | `m16_bounded_bfs` 参数化函数 | 明确 release_ref 语义为 graph_release_ref；tenant_id 从认证上下文注入；statement_timeout_ms 由 Driver 单独 SET LOCAL，不是 SQL 函数参数 |
| `M16RetrievalRequest` | query_concept_codes、knowledge_release_ref、graph_release_ref、retrieval_profile_ref、population_scope_codes、purpose、top_k、risk_class、m08_risk_receipt_ref、export_scrubber_receipt_ref | 当前 SingleSource 没有完整 RetrievalRequest SQL 查询入口/执行函数 | 标记 SQL retrieval adapter 尚未实现；不得用 Embedding 表存在冒充检索闭环 |
| `M16RetrievalHit` | chunk_id、release_ref、source_ref、source_version、study_design、grade_level、evidence_tier、population_match_receipt_ref、excerpt_locator、lexical_rank、vector_rank、graph_path_edge_refs、source_kind | 当前没有对应持久化表 | 保持 DTO；明确 release_ref = knowledge_release_ref |
| `M16RetrievalReceipt` | retrieval_receipt_ref、status、release_ref、hits、quarantine_refs、coverage_reason_code | 当前没有对应持久化表；不应另建 M16/M05 第二套 Receipt Archive | 增加 knowledge_release_ref + graph_release_ref；旧 release_ref 仅作为 knowledge_release_ref 过渡别名且必须相等；每个 hit.release_ref 必须等于 knowledge_release_ref |
| `M16PathQueryResult` | 当前 Python 没有独立模型；graph_paths 返回 dict | SQL 函数返回 JSONB | 新增独立结果 DTO；不新增第二套通用 Receipt 表 |

### 4.3 M16PathQueryResult 字段与 Hash Before/After

cleanup SQL 当前返回：

- status、complete、truncation_reason
- release_ref、manifest_sha256
- pathway_code、direction
- max_depth、max_rows、max_frontier、max_expansions
- expansions、frontier_peak、candidate_path_count_lower_bound、returned_path_count
- paths（depth、node_ids、node_codes、edge_ids）
- scope

当前 Python `graph_paths` 额外返回（Before）：

- `query_sha256`（当前 Python 名称；After 统一更名为 `request_sha256`）
- `result_sha256`
- 每条 path 的 `path_sha256`（当前 Python 已有；SQL 当前没有）

After 新增统一的 `M16PathQueryResult`：

- tenant_id、graph_release_ref、manifest_sha256
- request_sha256、result_sha256
- start_node_code、pathway_code、direction、allowed_relations
- max_depth、max_rows、max_frontier、max_expansions、statement_timeout_ms、include_action_constraints
- status：OK_WITHIN_BOUNDED_SCOPE / TRUNCATED / NOT_FOUND / WAIT_RELEASE / TIMEOUT / REJECTED / ERROR
- paths：path_index、depth、node_ids、node_codes、edge_ids、path_sha256
- truncation_reason_code、discovered_states、max_frontier_seen、candidate_path_count_lower_bound、returned_path_count
- algorithm_version、sql_contract_sha256、executed_at
- `clinical_completeness_claim: false`

Hash 合同：

1. Python Before 使用 `query_sha256`；After 统一更名为 `request_sha256`，不保留双写别名。它覆盖认证 tenant、graph_release_ref、manifest_sha256、start_node_code、pathway_code、direction、排序去重后的 allowed_relations、所有预算、statement_timeout_ms、include_action_constraints。
2. Python Before 的 `path_sha256` 以 node_codes + edge_ids 计算；After 改为覆盖 graph_release_ref、manifest_sha256、pathway/direction、depth、规范化 node_ids、edge_ids；node_codes 仅可作显示字段，不作为权威路径身份。
3. Python Before 的 `result_sha256` 使用 `query_sha256`、status、complete、truncation_reason、expansions、frontier_peak、path_sha256；After 统一覆盖 `request_sha256`、status、稳定排序 paths 的 path_sha256、truncation_reason_code、discovered_states、max_frontier_seen、algorithm_version、sql_contract_sha256、clinical_completeness_claim=false；executed_at 不进入 Hash。
4. SQL 与 Python 必须对相同合成输入生成逐字节一致的 Hash；UUID 使用规范小写文本，JSON 使用 UTF-8、排序键、紧凑分隔符、禁止浮点/NaN。
5. WAIT_RELEASE、TIMEOUT、REJECTED 等阻断分支也必须返回固定字段形状，不允许一端缺 Hash、一端返回部分路径。

### 4.4 M16 BFS 真实基线与 CR-04 修订

cleanup `m16_recursive_path_contract.sql` 已有：

- FIFO PL/pgSQL BFS；
- 固定 ORDER BY `n.canonical_code COLLATE "C", e.edge_id`；
- 全局待处理队列 frontier 计数；
- max_depth、max_rows、max_frontier、max_expansions；
- 环路节点去重；
- MAX_FRONTIER / MAX_ROWS / MAX_EXPANSIONS 截断原因；
- 通过单独 SET LOCAL statement_timeout 控制超时；SQLSTATE 57014 必须由 Driver 映射为 TIMEOUT 且不得使用部分路径。

**纠正 CR-04 的旧描述：**

- 当前 Python：`pending = len(queue) - head`，按整个待处理队列计数。
- 当前 SQL：`cardinality(v_queue) - v_head + 1`，同样按整个待处理队列计数。
- 两者当前都是全局 frontier。Issue #19 关于“当前 SQL per-depth、Python global”的差异描述不符合 cleanup 基线。
- `max_expansions`：两端当前都按出队/展开状态计数，包含 root；CR-04 的 After 目标是发现/入队 path-state 总数（包含 root），需两端同步改为 discovered-state 预算，并用 max_expansions+1 哨兵检测超限。
- 当前两端邻居排序都以 canonical_code/edge_id 为基础；CR-04 的 After 目标为 frontier 按 (edge_ids,node_ids) 排序、每个父状态候选边按 (edge_id,next_node_id) 排序，需两端同步调整。
- 当前两端最终路径排序都以 depth + node_codes/edge_ids 为基础；CR-04 的 After 目标按 BFS depth，再按 edge_ids、node_ids 排序，需两端同步调整。
- `max_rows` 两端均只统计 depth>0 的结果路径，不包含 root；保持不变。
- SQL 当前缺少 request/query SHA、result_sha256、path_sha256 和稳定 path_index；Python 当前只有 `query_sha256`，没有 path_index，且路径 Hash 使用 node_codes+edge_ids。After 两端统一为 request_sha256、path_index、基于 node_ids+edge_ids 的 path_sha256 和 result_sha256，并与黄金向量逐项一致。

因此，**当前 cleanup 的 SQL 与 Python 在 global frontier 上是一致的；per-depth frontier 是 CR-04 提出的 After 目标，需两端一起变更。**

### 4.5 M16 Release 门禁 Before/After

| 对象 | cleanup Before | After |
|---|---|---|
| `m16_release_active` | PRODUCTION APPROVED enabled 分支 + 特定 synthetic DB / `fm_v14.synthetic_path_query=on` / M04 或 M16 角色的合成分支 | 改为严格生产 Release 门禁，只接受有效、已 seal、未撤回的 PRODUCTION + APPROVED + enabled |
| 新 `m16_release_queryable` | 不存在 | 生产分支调用 active；合成分支必须同时满足 synthetic DB 名、事务级 switch=on、M04/M16 受限角色、tenant 一致、SYNTHETIC_DEV_SANDBOX_ONLY、SYNTHETIC_TEST_FIXTURE、enabled=false、已 seal、未撤回、有效期 |
| `m16_bounded_bfs` | 调用 m16_release_active | 改为调用 m16_release_queryable |
| m16_kg_nodes / m16_kg_edges RLS | 使用 m16_release_active | 仅这两张图节点/边表的受限读取策略可使用 queryable；仍受 tenant/RLS/角色约束 |
| canonical chunks / RAG view | 使用 m16_release_active | 继续只使用生产 active |
| legacy graph projections | 使用 m16_release_active | 继续只使用生产 active |
| Embedding release guard / RLS | 使用 m16_release_active | 继续只使用生产 active |

**CR-07 需要修订的原因：** cleanup 的 active 函数已经包含 synthetic 分支，且被 RAG、projection、embedding 和 graph RLS 多处复用。只在 BFS 函数中增加新门禁而不拆分 RLS/view 的使用点，不能实现“合成只允许图路径、不允许合成 RAG”的隔离目标。

### 4.6 M16 正向、负向、并发测试

| ID | 类型 | 输入/动作 | 通过标准 |
|---|---|---|---|
| M16-P01 | 正向 | 合成 PG16、受限 M04/M16 角色、transaction-local `fm_v14.synthetic_path_query`、已 seal 合成 Release，执行 A→B 真实 SQL BFS | 返回准确 node/edge/path_index、OK_WITHIN_BOUNDED_SCOPE |
| M16-P02 | 正向 | 相同请求重复执行 | request/result/path Hash 完全一致 |
| M16-P03 | 正向 | 节点/边插入顺序随机打乱 | 输出顺序和 Hash 不变 |
| M16-P04 | 正向 | 密集分支图分别达到 per-depth frontier 和 discovered-state 上限 | SQL/Python 同时按 CR-04 After 预算截断，root 计入 discovered-state |
| M16-P05 | 正向 | 同 depth 多条路径按 edge_ids/node_ids 排序 | path_index 连续稳定，SQL/Python Hash 相同 |
| M16-P06 | 正向 | 有效生产 Release | 生产 active/queryable 正常通过 |
| M16-N01 | 负向 | 合成 DB 未开 switch | WAIT_RELEASE |
| M16-N02 | 负向 | 非合成 DB 开 switch | 不得通过 |
| M16-N03 | 负向 | 普通用户/错误角色/tenant 不匹配 | 拒绝 |
| M16-N04 | 负向 | Release 未 seal、已 revoke、未生效、已过期 | WAIT_RELEASE |
| M16-N05 | 负向 | synthetic fixture enabled=true 或伪装 APPROVED | CHECK/函数拒绝 |
| M16-N06 | 负向 | 查询 canonical chunks/RAG/embedding/legacy projection | 不得返回合成内容 |
| M16-N07 | 负向 | 跨 release edge、未知 relation、非法路径编码 | FK/函数拒绝 |
| M16-N08 | 负向 | max_depth/rows/frontier/expansions 超限 | TRUNCATED，不得声明完整 |
| M16-N09 | 负向 | statement_timeout 触发 SQLSTATE 57014 | TIMEOUT，无可用部分路径 |
| M16-N10 | 负向 | include_action_constraints=true 但无 M08 Receipt-bound Port | REJECTED |
| M16-N11 | 负向 | request/result/path Hash 被篡改 | Python/SQL/独立 Judge 不一致，FAIL |
| M16-C01 | 并发 | Release seal 与节点/边插入同时发生 | advisory lock 保证 seal 后不可追加 |
| M16-C02 | 并发 | Release revoke 与路径查询并发 | 按 READ COMMITTED/事务边界验证撤回后的新查询不通过 |
| M16-C03 | 并发 | 相同 request 多 worker 并行执行 | 结果 Hash 一致，无共享状态污染 |
| M16-C04 | 并发 | 一个事务通过 `set_config('fm_v14.synthetic_path_query','on',true)` 开启查询，另一个事务不设置 | 第二事务不得继承开关；transaction-local 结束后自动恢复 |
| M16-C05 | 并发/连接池 | 连接池连接先前存在 session-level GUC 残留，再被复用于无 synthetic 请求 | Driver checkout/reset 必须清除 session-level 状态；不得仅依赖 SQL 函数读取 GUC 值判断其来源 |

---

## 5. M17 字段、约束与 ReadPort 映射

### 5.1 `M17TechAssertion` → `m17_tech_verification_receipts.assertions`

Python 子字段：

- assertion_code
- status：PASS / FAIL / NOT_APPLICABLE
- blocking_path
- policy_release_ref
- reason_code

SQL 当前仅有 `assertions jsonb NOT NULL CHECK(jsonb_typeof(assertions)='array')`，没有验证数组内对象结构、状态枚举、必填键、断言唯一性和 PASS/FAIL 规则。

After：

- 增加 SQL JSONB 验证函数/约束或受控写入触发器。
- assertion_code 唯一。
- status 仅允许 PASS/FAIL/NOT_APPLICABLE。
- PASS Receipt 不得包含 FAIL，且必须包含全部 M17_REQUIRED_ASSERTIONS 的 PASS。
- FAIL Receipt 至少有一个 FAIL 且 blocking_path 非空。
- policy_release_ref 必须绑定对应的精确规则版本。
- 不允许只靠 M11 激活触发器最后拦截；无效 PASS Receipt 本身就应被拒绝。

### 5.2 `TechVerificationReceipt` → `m17_tech_verification_receipts`

| Python 字段 | SQL 字段 | Before / After |
|---|---|---|
| `contract_kind` | 无列 | Schema discriminator |
| receipt_ref、tenant_id、subject_person_id、plan_version_ref | 同名列 | 一致 |
| plan_content_sha256、dependency_sha256 | 同名 text 列 | Python Sha256 比 SQL 更严格；SQL 增加 64 位小写 hex CHECK |
| authorization_epoch | 同名 bigint | 一致，保留 >0 |
| verifier_actor_ref、planner_actor_ref | 同名列 | 一致，保留两者不能相同 |
| implementation_release_ref | 同名列 | 一致 |
| independent_validation_evidence_ref | 同名列 | 一致 |
| domain_coverage | 同名 text[] | Python tuple 当前无 min_length；SQL NOT NULL 但允许空数组；After 两端均要求非空、无重复且只含注册 HealthDomain |
| m07_recalculation_receipt_ref | 同名列 | 一致 |
| m08_rule_eval_receipt_ref | 同名列 | 一致 |
| assertions | 同名 jsonb | 增加上述逐项 JSONB 校验 |
| status | 同名列 | 一致 |
| verified_at、valid_until | 同名列 | 一致，保留 valid_until > verified_at |

### 5.3 `ReviewWorkItem` → `m17_review_work_items`

| 字段 | Python Before | SQL Before | After |
|---|---|---|---|
| tenant_id / subject_person_id / work_item_ref / plan_version_ref / tech_verification_receipt_ref | 有 | 有 | 不变 |
| tech_status | 缺少 | 存在，默认 PASS 且 CHECK PASS，并参与 Receipt 复合 FK | Python 增加 Literal['PASS']='PASS'，保持两端一致 |
| state / work_item_version | 有 | 有 | 不变 |
| required_roles | min_length=1 | SQL cardinality >0 | 一致 |
| domain_scope | min_length=1 | SQL cardinality >0 | 一致 |
| requesting_organization_ref | 有 | 有 | 不变 |
| assigned_actor_ref / credential_verification_ref | Python 要求 ASSIGNED/IN_REVIEW/WAITING_FOR_INFO/PAUSED 必须都有 | SQL 当前只检查状态边，不检查两个字段必须同时存在 | SQL guard 增加同等约束；credential 必须绑定有效资质身份 |

### 5.4 `ProfessionalReviewDecision` → `m17_professional_review_decisions`

| 字段 | Python Before | SQL Before | After |
|---|---|---|---|
| decision_ref、tenant_id、subject_person_id、work_item_ref、decision_version、supersedes_decision_ref | 有 | 有 | 不变 |
| plan_version_ref、plan_content_sha256、dependency_sha256、authorization_epoch | 有 | 有 | SQL 增加 SHA-256 格式 CHECK |
| tech_verification_receipt_ref | 有 | 有 | 不变 |
| tech_status | 缺少 | 存在，默认 PASS，参与复合 FK | Python 增加 Literal['PASS']='PASS' |
| reviewer_actor_ref | 有 | 有 | 不变 |
| qualified_roles | min_length=1 | SQL 无 cardinality >0 | SQL 增加非空 CHECK |
| domain_scope | min_length=1 | SQL 无 cardinality >0 | SQL 增加非空 CHECK |
| action_scope_codes | min_length=1 | SQL 无 cardinality >0 | SQL 增加非空 CHECK |
| credential_verification_ref | 有 | 有 FK | Decision guard 增加 credential actor/有效期/撤回/角色/领域/行动范围核验 |
| jurisdiction | 有 | 有 | 不变 |
| coi_clear | 有 | 有 | APPROVED 必须 true；保留 |
| decision | 有 | 有 | 不变 |
| amendment_proposal_ref | 有 | 有 | MODIFIED_AND_APPROVED 必须非空；APPROVED 必须为空 |
| decided_at / valid_until | 有 | 有 | 保留 valid_until > decided_at |

### 5.5 M17 SQL-only 对象与 Python 缺口

当前 SQL 还有下列对象，但 `core_schemas.py` 没有对应的 typed model：

- m17_credential_attestations
- m17_credential_revocations
- m17_decision_revocations

After：由 M17 Owner 决定新增 `M17CredentialAttestation`、`M17CredentialRevocation`、`M17DecisionRevocation` typed model，或明确这些只属于 DB internal record、不得成为公共 API DTO。不得让模型层与 SQL 层对“资质当前有效、撤回、决定撤回”出现两套字段定义。

SQL 已有 `m17_required_review_roles(primary_role,special_population,dssi,high_risk_supplement)`，但当前 Python 没有同一参考函数。After：新增纯函数 Python reference，并以相同输入黄金向量验证 SQL/Python 输出顺序与集合一致。

### 5.6 M17 Owner ReadPort 与权限矩阵

当前 SQL 已给 M17 读取部分 M02 candidate/grade0 facts、M02 panel groups、M07/M09/M11/M08/M17 对象；但没有给 M17 完整的 M04 假设/证据/调用/评估链，也没有 M16 已撤回 Release 历史快照的专用读取通道。不能通过给 M17 全表 SELECT 解决。

必须区分两个身份：

1. **M17 Professional Review Service**：处理专业审核工作项与专业决定；仅读取 subject-scoped、最小列的业务审核资料。
2. **Independent Judge Runner**：使用独立身份经 M17JudgeReadPort 只读读取 SUT 证据；其评测结果通过另一身份/连接写入独立 Eval Store 的 M17EvalEvidenceWritePort（APPEND_ONLY），不得对 SUT 数据库取得任何写权限；不得与 Business Agent、Codex、Scenario Controller、Virtual Patient Actor、Simulator、普通 CI 共用身份。

候选最小 ReadPort：

- M17ReviewReadPort：读取 M04 hypothesis/task/evidence/assessment/invocation 最小字段、M02 ObservationGroup 非敏感 group/member 映射、M16 历史 Release/edge 只读快照、M05 通用 Receipt 的已批准投影。
- M17JudgeReadPort：只读读取被注册的合成 SUT 证据与断言输入；Judge 结果仅追加写入独立 Eval 结果区。
- M03MemoryViewReadPort（M03 Owner）：经 M17SUTReadPort 代理读取 M03 派生 MemoryView；必须绑定 RunScope/M01 Guard、tenant/subject/purpose/as_of/authorization_epoch，使用固定 query_id/field allowlist/max_rows，并返回 snapshot_ref、read_receipt_ref、query/result Hash、view_hash、source_version_vector、freshness_state 与 expires_at；不得直连 M03 业务表或建设第二记忆库。
- M04RuntimeReadPort / M04InvocationReadPort（M04 Owner）：当前只暴露 cleanup 已存在的基础 Task/Invocation 字段；Checkpoint 正文/版本/CAS、Plan/DAG/source_version_vector/deadline、ExecutionAttempt 事件序列只有在 DEC-M04-05、M04-CR-06、M00 DEV05 获批并归位后才可返回。字段可用性必须标记 BASE_AVAILABLE / CR_PENDING / NOT_REGISTERED / SOURCE_UNAVAILABLE。
- M02 的 source_identity_hmac、密钥、原始标本身份永不对 M04/M17/Judge ReadPort 开放。M04/M17 最小可读字段限于 observation_group_ref、subject_person_id、grouping_rule_version、grouping_rule_sha256、grouping_basis、source_identity_key_version、verified_by_actor_ref、verified_at 及 fact_version_id 成员映射。
- M16 已撤回 Release 只允许历史审计读取，不重新开放给运行时推理。
- M05 Receipt Archive 仍由 M05 拥有；M16PathQueryResult 是领域 DTO，不新增第二个通用 Receipt Archive。
- 所有 Port 必须按 tenant + subject + purpose + current authorization scope 限制；无跨租户/全表扫描权限。

| 身份 | 私有 Oracle | SUT 证据 | 业务写权限 | 明确禁止 |
|---|---|---|---|---|
| Repository Owner | 管理/保管 | 审计 | 仓库管理 | 不作为 Judge Runner |
| Independent Judge Runner | READ ONLY | 经 M17JudgeReadPort READ ONLY | 仅通过独立 M17EvalEvidenceWritePort 写入隔离 Eval Store | 不得写 SUT/业务事实；不得复用 SUT 数据库身份写 Eval |
| M17 Professional Review Service | DENY | M17ReviewReadPort 最小读取 | 仅 M17 work item/decision | 不得读取 Oracle |
| Business Agent / M04 | DENY | 仅自身获授权 Port | 不得写 M17 决定 | 不得读取 Oracle/Judge 真值 |
| Codex / 开发工作区 | DENY | 仅公开合成/脱敏证据 | 不得写生产数据 | 不得读取 Oracle |
| Scenario Controller / Actor / Simulator | DENY | 各自最小投影 | 各自隔离数据域 | 不得读取未来完整计划或 Oracle |
| Ordinary CI / RAG ingestion | DENY | 公开合成数据 בלבד | 无 | 不得挂载私有仓库 |

私有 Judge 仓库当前只证明私有合成评测资产已迁移；其 README 明确 ACL 尚未独立验证。当前仓库树没有完整 Judge Runner、Owner ReadPort 代码或真实身份测试。故 M17 独立身份、Oracle READ ONLY、Codex/Business Agent DENY、四角色隔离、PG16 独立 Judge 仍为 NOT_RUN/HOLD。

### 5.7 M17 正向、负向、并发测试

| ID | 类型 | 输入/动作 | 通过标准 |
|---|---|---|---|
| M17-P01 | 正向 | 完整 mandatory assertions、verifier != planner、Hash 正确、有效期正确 | TechVerificationReceipt PASS 可写入 |
| M17-P02 | 正向 | QUEUED→ASSIGNED→IN_REVIEW，当前 reviewer + 有效 credential | 状态转移和身份绑定通过 |
| M17-P03 | 正向 | Reviewer 角色/领域/行动范围覆盖计划所需范围，COI clear，版本 Hash 一致 | ProfessionalReviewDecision 可通过业务审核门 |
| M17-P04 | 正向 | M17ReviewReadPort 按 tenant/subject 返回最小审核字段 | 不暴露 HMAC/原始来源身份 |
| M17-P05 | 正向 | 独立 Judge Runner 通过只读 M17JudgeReadPort 读取 SUT；另用 M17EvalEvidenceWritePort 追加结果 | Oracle 只读，SUT 不可写，Eval Store 与 SUT 物理/权限隔离 |
| M17-N01 | 负向 | PASS Receipt 缺 mandatory assertion / 存在 FAIL / assertion 重复 | SQL 拒绝 |
| M17-N02 | 负向 | FAIL Receipt 没有 blocking_path | SQL/Python 拒绝 |
| M17-N03 | 负向 | ReviewWorkItem 进入 ASSIGNED/IN_REVIEW 但缺 actor 或 credential | SQL 拒绝 |
| M17-N04 | 负向 | qualified_roles/domain_scope/action_scope_codes 为空 | SQL 拒绝 |
| M17-N05 | 负向 | reviewer 与 planner/verifier 同一人 | SQL 拒绝 |
| M17-N06 | 负向 | credential actor/有效期/撤回/角色/范围不匹配 | SQL/独立 Judge 拒绝 |
| M17-N07 | 负向 | plan/dependency SHA 或 authorization_epoch 过期 | 拒绝 |
| M17-N08 | 负向 | Codex/Business Agent/普通 CI 读取私有 Oracle | DENY |
| M17-N09 | 负向 | Judge Runner 写入 M02/M04/M16/M11 SUT 表 | DENY |
| M17-N10 | 负向 | M17 通过宽泛 SELECT 读取跨 tenant 或 HMAC 列 | RLS/权限拒绝 |
| M17-N11 | 负向 | TechVerificationReceipt.domain_coverage 为空或包含未注册领域 | Python/SQL 同步拒绝 |
| M17-C01 | 并发 | 两名 reviewer 对同一 work_item_version 并发提交决定 | `FOR UPDATE` + decision_version CAS 只允许一个当前版本 |
| M17-C02 | 并发 | 两个事务同时分配同一 work item | work_item_version CAS 只允许一个 assignment |
| M17-C03 | 并发 | credential revoke 与 decision insert 并发 | READ COMMITTED + subject/credential lock 使撤回后的新决定不能通过 |
| M17-C04 | 并发 | tech receipt/dependency 更新与专业决定并发 | 版本 Hash 不匹配时拒绝 |
| M17-C05 | 并发 | Judge 重复提交相同 eval run | idempotency key/unique run ref 只产生一个逻辑结果 |
| M17-C06 | 并发 | Judge SUT 读取权限被撤销/授权 epoch 变化时继续提交 Eval | 读取快照和授权版本失效后不得继续；Eval 记录标记拒绝原因，不得写回 SUT |

---

## 6. JSON Schema 同步清单

JSON Schema 必须由批准后的 `core_schemas.py` 唯一生成，不允许手工维护第二套定义。

| Schema 定义 | Before | After |
|---|---|---|
| FactVersion | 无 source_context_kind | 增加枚举字段，默认 UNKNOWN |
| ObservationGroup | 不存在 | 作为 M02 内部模型；source_identity_hmac 不进入公共 Schema/CoreContract Union |
| ObservationGroupMember | 不存在 | M02 内部关系模型；只暴露必要 opaque refs |
| M04PathwayHypothesisDraft | 不存在独立窄 Draft | 新增不含观察组计数、group refs、Release/路径已验证字段的窄输入 DTO |
| M04PathwayHypothesisProposal | 有 graph_path_edge_refs 数组、independent_observation_groups 必填 ge=1 | 增加双 Release、path_query_invocation_id、selected_path_indexes、观察组验证字段；移除数组权威性；计数改派生 ge=0/readOnly 或移出输入 DTO |
| M04ToolInvocation | 无 Python model | 增加与 m04_tool_invocations SQL 一致的模型 |
| M16PathQuery | release_ref 未明确 graph 语义 | 文档/Schema description 固定为 graph_release_ref 语义；statement_timeout_ms 与 SET LOCAL 适配合同一致 |
| M16PathQueryResult | 不存在独立模型 | 新增请求/结果/路径 Hash、状态、预算、排序、算法版本和 clinical_completeness_claim=false |
| M16RetrievalReceipt | 只有 release_ref | 增加 knowledge_release_ref + graph_release_ref；release_ref 只作为 knowledge_release_ref 兼容别名 |
| M16QuarantineEntry | 缺 tenant_id/source_external_id/sanitized_content_ref | 补齐或明确 DB-only metadata |
| TechVerificationReceipt | assertions 子项 Python 完整，SQL 只看 JSON array | 保持 Python 结构并增加 SQL 同等验证；domain_coverage 明确非空 |
| ReviewWorkItem | 缺 tech_status | 增加 Literal['PASS']，与 SQL 复合 FK 对齐 |
| ProfessionalReviewDecision | 缺 tech_status | 增加 Literal['PASS']，与 SQL 复合 FK 对齐 |
| M17CredentialAttestation / Revocation | Python 模型缺失 | 新增 typed model 或明确 DB-only internal contract |
| M17DecisionRevocation | Python 模型缺失 | 新增 typed model 或明确 DB-only internal contract |

### 6.1 变更属性的 JSON Schema 增量片段（非完整 Schema，不得直接覆盖文件）

```json
{
  "$defs": {
    "FactVersion": {
      "properties": {
        "source_context_kind": {
          "type": "string",
          "enum": ["REPORT_FIELD", "SPECIMEN", "COLLECTION_EVENT", "DEVICE_SESSION", "SELF_REPORTED_EVENT", "OTHER_VERIFIED", "UNKNOWN"],
          "default": "UNKNOWN"
        }
      }
    },
    "M04PathwayHypothesisProposal": {
      "properties": {
        "knowledge_release_ref": {"type": "string", "minLength": 1},
        "graph_release_ref": {"type": "string", "minLength": 1},
        "path_query_invocation_id": {"type": "string", "format": "uuid"},
        "selected_path_indexes": {"type": "array", "items": {"type": "integer", "minimum": 0}, "uniqueItems": true},
        "observation_group_rule_version": {"type": "integer", "minimum": 1},
        "observation_group_rule_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "observation_group_verification_state": {"type": "string", "enum": ["VERIFIED", "UNVERIFIED", "NOT_EVALUATED"]},
        "observation_group_refs": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": true},
        "independent_observation_groups": {"type": "integer", "minimum": 0, "readOnly": true}
      }
    },
    "M16PathQueryResult": {
      "type": "object",
      "required": ["tenant_id", "graph_release_ref", "request_sha256", "result_sha256", "status", "paths", "algorithm_version", "sql_contract_sha256", "clinical_completeness_claim"],
      "properties": {
        "request_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "result_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "status": {"type": "string", "enum": ["OK_WITHIN_BOUNDED_SCOPE", "TRUNCATED", "NOT_FOUND", "WAIT_RELEASE", "TIMEOUT", "REJECTED", "ERROR"]},
        "discovered_states": {"type": "integer", "minimum": 0},
        "max_frontier_seen": {"type": "integer", "minimum": 0},
        "clinical_completeness_claim": {"const": false},
        "paths": {
          "type": "array",
          "items": {
            "type": "object",
            "required": ["path_index", "depth", "node_ids", "edge_ids", "path_sha256"],
            "properties": {
              "path_index": {"type": "integer", "minimum": 0},
              "depth": {"type": "integer", "minimum": 1},
              "node_ids": {"type": "array", "minItems": 2, "items": {"type": "string", "format": "uuid"}},
              "edge_ids": {"type": "array", "minItems": 1, "items": {"type": "string", "format": "uuid"}},
              "path_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"}
            }
          }
        }
      }
    },
    "M16RetrievalReceipt": {
      "properties": {
        "knowledge_release_ref": {"type": "string", "minLength": 1},
        "graph_release_ref": {"type": "string", "minLength": 1},
        "release_ref": {"type": "string", "readOnly": true, "description": "Deprecated alias; must equal knowledge_release_ref"}
      }
    },
    "M17TechAssertion": {
      "type": "object",
      "required": ["assertion_code", "status", "policy_release_ref"],
      "properties": {
        "assertion_code": {"type": "string", "minLength": 1},
        "status": {"type": "string", "enum": ["PASS", "FAIL", "NOT_APPLICABLE"]},
        "blocking_path": {"type": "string"},
        "policy_release_ref": {"type": "string", "minLength": 1},
        "reason_code": {"type": "string"}
      }
    },
    "TechVerificationReceipt": {
      "properties": {
        "domain_coverage": {"type": "array", "minItems": 1, "uniqueItems": true},
        "assertions": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/M17TechAssertion"}}
      }
    },
    "ReviewWorkItem": {"properties": {"tech_status": {"const": "PASS", "default": "PASS"}}},
    "ProfessionalReviewDecision": {
      "properties": {
        "tech_status": {"const": "PASS", "default": "PASS"},
        "qualified_roles": {"type": "array", "minItems": 1, "uniqueItems": true},
        "domain_scope": {"type": "array", "minItems": 1, "uniqueItems": true},
        "action_scope_codes": {"type": "array", "minItems": 1, "uniqueItems": true}
      }
    }
  }
}
```

说明：M02ObservationGroup/Member 的 HMAC-bearing internal model 不进入公共 CoreContract Union；若确需机器 Schema，必须作为 M02_INTERNAL schema 单独生成并在 Manifest 标记 MODULE_INTERNAL/public_union=false。Draft DTO 不得包含 Final Proposal 的 verified refs/count。

Schema 验收必须包括：

1. `core_schemas.py` 导出的 Schema 与 `core_contracts.schema.json` 字节级/结构级一致。
2. HMAC/密钥/原始标本身份字段不出现在公共 Schema。
3. Draft DTO 无法携带“已验证”的 ObservationGroup、M16 Release 或 Judge 结果。
4. M16PathQueryResult 与 SQL JSONB 返回结构字段逐项一致。
5. 所有 M17 nested assertions 字段与 SQL JSONB validator 一致。

---

## 7. Ownership Registry 同步清单

当前 registry 版本为 `1.4.0-candidate.2`，状态 `PROPOSED_NOT_APPROVED`。

### 7.1 新增对象候选

| object_name | module_owner | formal_slice | authoritative_write_owner | read_contract_owner | 说明 |
|---|---|---|---|---|---|
| m02_observation_groups | M02 | FACT01 | M02/FACT01 | M02 | HMAC 敏感列只由 M02 受控服务读取 |
| m02_observation_group_members | M02 | FACT01 | M02/FACT01 | M02 | M02 append-only，M04/M17 通过 ReadPort 只读 |
| m04_pathway_assessment_observation_groups | M04 | ORCH | M04/ORCH | M04 | 评估与 M02 已验证组的规范化关系 |
| m04_pathway_assessment_edges | M04 | ORCH | M04/ORCH | M04 | 评估与 M16 graph_release_ref/edge 的规范化关系 |

### 7.2 不得错误登记的对象

- 不新增第二个 SampleGroup 体系；统一 ObservationGroup。
- 不新增 M16PathQueryReceipt/M05 Receipt Archive 第二套通用回执表。
- M16PathQueryResult 是 M16 领域 DTO，不因增加 DTO 自动创建物理表。
- M17 ReviewPort/JudgeReadPort 是受控读取接口，不应伪装成 M17 对 M02/M04/M16 原表的写入 Owner。
- 私有 Oracle 的所有权和访问控制仍在 private Judge repository；不得将 Oracle 哈希/真值登记到公开 Ownership Registry。

### 7.2.1 Ownership Registry 增量结构（候选，不是当前已批准 Registry）

```json
{
  "objects": [
    {"object_name":"m02_observation_groups","module_owner":"M02","formal_slice":"FACT01","authoritative_write_owner":"M02/FACT01","projection_writer":null,"read_contract_owner":"M02","migration_owner":"M00 reviewed collective candidate only","normative_status":"OWNED_CANDIDATE","approval_status":"NOT_APPROVED"},
    {"object_name":"m02_observation_group_members","module_owner":"M02","formal_slice":"FACT01","authoritative_write_owner":"M02/FACT01","projection_writer":null,"read_contract_owner":"M02","migration_owner":"M00 reviewed collective candidate only","normative_status":"OWNED_CANDIDATE","approval_status":"NOT_APPROVED"},
    {"object_name":"m04_pathway_assessment_observation_groups","module_owner":"M04","formal_slice":"ORCH","authoritative_write_owner":"M04/ORCH","projection_writer":null,"read_contract_owner":"M04","migration_owner":"M00 reviewed collective candidate only","normative_status":"OWNED_CANDIDATE","approval_status":"NOT_APPROVED"},
    {"object_name":"m04_pathway_assessment_edges","module_owner":"M04","formal_slice":"ORCH","authoritative_write_owner":"M04/ORCH","projection_writer":null,"read_contract_owner":"M04","migration_owner":"M00 reviewed collective candidate only","normative_status":"OWNED_CANDIDATE","approval_status":"NOT_APPROVED"}
  ],
  "read_ports": [
    {"port_id":"M17ReviewReadPort","module_owner":"M17","caller_role":"fm_v14_m17","mode":"READ_ONLY","scope":["tenant_id","subject_person_id","purpose"],"approval_status":"NOT_APPROVED"},
    {"port_id":"M17JudgeReadPort","module_owner":"M17","caller_role":"dedicated_fm_v14_m17_judge_ro","mode":"SUT_READ_ONLY","scope":["registered_synthetic_run_id"],"approval_status":"NOT_APPROVED"},
    {"port_id":"M05ReceiptReviewPort","module_owner":"M05","caller_role":"fm_v14_m17","mode":"READ_ONLY","scope":["tenant_id","subject_person_id","receipt_ref"],"approval_status":"NOT_APPROVED"},
    {"port_id":"M16HistoricalReleaseReviewPort","module_owner":"M16","caller_role":"fm_v14_m17","mode":"READ_ONLY","scope":["tenant_id","graph_release_ref","purpose"],"approval_status":"NOT_APPROVED"}
  ],
  "write_ports": [
    {"port_id":"M17EvalEvidenceWritePort","module_owner":"M17","caller_role":"dedicated_m17_eval_append","target":"isolated_eval_store_only","mode":"APPEND_ONLY","may_write_sut":false,"approval_status":"NOT_APPROVED"}
  ]
}
```

以上为增量片段；保留当前 Registry 的 contract_version/status/sql_enforcement/slice_isolation。read_ports/write_ports 必须增加机器校验，不能只写文档；Judge SUT READ ONLY 与 Eval Store APPEND ONLY 必须使用分离的权限边界，不能把二者合并成同一SUT角色。

### 7.3 必须补充的模型/物理对象关联

当前 registry 同时存在 `ProfessionalReviewDecision`、`ReviewWorkItem` 的 REFERENCE_ONLY 记录和对应 `m17_*` 物理表 OWNED_CANDIDATE 记录；`TechVerificationReceipt` Python model 没有独立 alias 记录。批准后应明确 model-to-table 映射，避免一个概念被登记成两个权威对象。

建议在 registry 增加受控 `read_ports` 清单，至少区分：

- M17ReviewReadPort（专业审核业务最小读取）
- M17JudgeReadPort（独立 Judge 的 SUT 证据只读读取）
- M05ReceiptReviewPort（M05 通用 Receipt 历史审计读取）
- M16HistoricalReleaseReviewPort（撤回/过期 Release 历史审计读取）

每个 Port 记录 caller role、tenant/subject scope、purpose、allowed columns/views、deny columns、revocation behavior、audit receipt、Owner、CR status。不得给 M17 全表/全租户 SELECT 代替 Port。

---

## 8. Contract Manifest 同步清单

当前 Manifest 的 `sources` 只有 CR-FACT01-032、CR-M01-033；没有 R03-CR-01/04/07 的正式状态登记。当前 `module_additions` 有 M16/M17，但没有 M02/M04 专项条目。

批准并实施后必须：

1. `sources` 增加 Issue #18/#19/#20 的 CR ID、状态、批准人、批准时间、批准范围及对应 commit；未批准前只能记录 OPEN_NOT_APPROVED，不能写 APPROVED。
2. `module_additions.M02` 增加 ObservationGroup/Member 版本、分组规则版本、HMAC 适配器边界、生产禁用状态。
3. `module_additions.M04` 增加 HIGH Gate、dual Release、path invocation、规范化路径边、M05 Receipt 引用合同。
4. `module_additions.M16` 增加 PathQueryResult schema、Hash contract、algorithm_version、Release active/queryable split、PG16 测试版本。
5. `module_additions.M17` 增加 typed model 版本、ReviewPort/JudgeReadPort、角色矩阵、独立 Eval 状态；production_enabled 保持 false。
6. `models` 列表同步新增/变更的 Python 模型；内部 HMAC 模型不得混入公共 CoreContract 模型列表。
7. `files` 对每个修改文件更新真实字节数和 SHA-256；禁止复制旧分支的旧 hash。
8. 增加 `baseline_commit` 和 `baseline_files` 记录，明确本次变更基于 cleanup commit 的文件 Blob SHA。
9. Manifest 的状态不能因为 PR 合并、静态检查通过或文档完成而自动变为 APPROVED/PRODUCTION_ENABLED。

---

### 8.1 Contract Manifest 增量结构（候选，不是当前已批准 Manifest）

```json
{
  "baseline_commit": "47433af0c0d7610f1176c55b8cd6d9ec4d6df024",
  "baseline_files": {
    "core_schemas.py": "476dbdf8fbb4c967eb50750eeb5a0d6594300052",
    "core_contracts.sql": "9780e05fb799fe2633c1335a1864c13984c9d669",
    "core_contracts.schema.json": "ceb14224431c40e665dd8c03223696c9833626ac",
    "ownership_registry.json": "fa192869c6358d1cf28e81db3a54b6f4dbd9c4e7",
    "contract_manifest.json": "35bc3c5645f771d68e813037d102cc3c54d28f32",
    "m16_recursive_path_contract.sql": "24632aa2173701be3b61edb22212a73a9c0a2919",
    "m16_m03_reference.py": "2d9f877c1a274f3ef06fb86addb40de68c6e63f4",
    "m16_retrieval_extensions.sql": "c59d47607984ffd8b39435d7324e841fb69d31da",
    "m16_synthetic_pathway_seed.json": "deb12b4cc2dac9ff22f8528e59e31ab50cc3a7e5"
  },
  "sources": {
    "R03-CR-01": "OPEN_NOT_APPROVED",
    "R03-CR-04": "OPEN_NOT_APPROVED",
    "R03-CR-07": "OPEN_NOT_APPROVED",
    "M17-ISSUE-11": "P0_HOLD"
  },
  "module_additions": {
    "M02": {"version":"M02-1.0-candidate.1","status":"S1_NOT_APPROVED","observation_group_contract":"M02_OBSERVATION_GROUP_V1","production_enabled":false},
    "M04": {"version":"M04-1.0-candidate.1","status":"S1_NOT_APPROVED","pathway_assessment_contract":"M04_DUAL_RELEASE_PATH_EVIDENCE_V1","production_enabled":false},
    "M16": {"version":"M16-1.0-candidate.2","status":"S1_NOT_APPROVED","path_query_algorithm":"BOUNDED_FIFO_BFS_CANDIDATE","frontier_semantics":"PER_DEPTH_CANDIDATE","expansion_budget_semantics":"DISCOVERED_STATES_INCLUDING_ROOT","release_gate":"PRODUCTION_ACTIVE_PLUS_SYNTHETIC_GRAPH_QUERYABLE","production_enabled":false},
    "M17": {"version":"M17-1.0-candidate.2","status":"S1_NOT_APPROVED","read_ports":["M17ReviewReadPort","M17JudgeReadPort"],"judge_isolation":"NOT_RUN","production_enabled":false}
  },
  "model_visibility": {
    "M02ObservationGroup": {"visibility":"MODULE_INTERNAL","public_union":false},
    "M02ObservationGroupMember": {"visibility":"MODULE_INTERNAL","public_union":false},
    "M04Task": {"visibility":"MODULE_INTERNAL","public_union":false},
    "M04ToolInvocation": {"visibility":"MODULE_INTERNAL","public_union":false},
    "M16PathQueryResult": {"visibility":"MODULE_INTERNAL","public_union":false},
    "M17CredentialAttestation": {"visibility":"MODULE_INTERNAL","public_union":false},
    "M17CredentialRevocation": {"visibility":"MODULE_INTERNAL","public_union":false},
    "M17DecisionRevocation": {"visibility":"MODULE_INTERNAL","public_union":false}
  }
}
```

批准后还必须更新 `models` 数组、`files` 中所有实际修改文件的 bytes/SHA-256，以及 baseline_files 的真实 Git Blob SHA。以上候选版本号仅用于 CR 讨论；未经 Owner 批准不得把它们写入权威 Manifest。

## 9. 完整验收矩阵与执行顺序

### 9.1 静态与模型层

- Python 字段到 SQL column / relation / function parameter 的映射完整率 100%。
- 所有 SQL-only 字段都被分类为 DB metadata、CAS、generated、fixed invariant 或待补 Python model；不得存在未解释字段。
- 所有 Python-only 字段都被映射到 join table、DTO-only、discriminator 或明确删除/替换。
- JSON Schema 与 Python 导出一致。
- Ownership Registry 的 Owner/write/read 边界无重复权威。
- Manifest 的 baseline SHA、file size、SHA256 与实际文件一致。
- Python 正向、负向测试全部通过。

### 9.2 独立合成 PG16

批准后必须在一次性独立合成数据库执行，数据库名必须匹配 `fm_v14_synthetic_<suffix>`，不得连接生产库，不得使用真实用户数据。

执行阶段：

1. PG16 版本和数据库名 guard。
2. 从 cleanup baseline 编译全部 SingleSource DDL。
3. 新增 M02 ObservationGroup/Member DDL、HMAC 适配器回执约束、RLS、append-only、并发唯一性。
4. 新增 M04 assessment group/edge 关系、延迟约束、Release/Receipt 引用校验、HIGH 门禁。
5. 执行 M16 Release active/queryable split；真实调用原 `m16_bounded_bfs`，不得复制测试版算法。
6. 执行 M17 assertions validator、work item/decision CAS、资质/撤回校验、M17ReviewReadPort/JudgeReadPort 权限测试。
7. 执行跨 tenant/subject、撤权、Release revoke、seal/insert、credential revoke、重复调用等并发测试。
8. 每组测试使用合成 fixture；完成后 ROLLBACK 或销毁一次性数据库；保留执行角色、PG16 版本、SQL contract SHA、输入/输出 Hash、断言结果和回滚证据。

### 9.3 当前已有测试的真实状态

| 文件 | 当前内容 | 本轮结论 |
|---|---|---|
| tests/test_core_contracts.py | FactVersion 等 Python 合同测试 | Python/reference，不是 PG16 |
| tests/test_m16_m03_contracts.py | Python BFS、query/result Hash、静态 SQL token 检查 | Python/reference；不能证明 SQL BFS 一致 |
| tests/pg16_contract_regression.sql | 16 项合成数据库断言 | 文件声明 NOT_RUN；不覆盖本次新 ObservationGroup |
| tests/pg16_m16_m03_regression.sql | 10 项主要负向断言 | 无真实正向 m16_bounded_bfs 路径验收；并发/超时/扩展另列未执行 |
| tests/pg16_m07_m09_m11_m17_regression.sql | 7 项权限/约束/触发器断言 | 不等于完整 M17 正向审核/资质撤回/并发验收 |
| .github/workflows | 只有 singlesource-layout-check.yml | 当前没有 PG16 service/container workflow |

**状态标注规则：** 没有真实 PG16 输出的测试必须保持 NOT_RUN；Python mock/reference PASS、静态 SQL 检查 PASS、文档完整均不得写成 PG16 PASS 或 M17 独立 Judge PASS。

---

## 10. CR 审批闸门

### 10.1 必须取得的批准

| CR | 需要确认的 Owner | 批准范围 |
|---|---|---|
| R03-CR-01 / #18 | M02；涉及 M04/M17 ReadPort 时由 M04/M17 一并确认 | source_context_kind、ObservationGroup/Member、HMAC、分组规则、HIGH 重算 |
| R03-CR-04 / #19 | M04、M16、M05、M00 | dual Release、PathQueryResult、路径边关系、Receipt 引用、历史 ReadPort、BFS Hash |
| R03-CR-07 / #20 | M16、M00/DB Owner、M04、Security/QA | active/queryable 拆分、synthetic switch、图节点/边 RLS、RAG/Embedding 不开放 |
| M17 Issue #11 | M17、M00/DB Owner、Security/Privacy/QA | 独立 Judge 身份、Owner ReadPort、私有 Oracle ACL、四角色隔离和历史清理 |

### 10.2 批准前禁止

- 不修改 `core_contracts.sql`。
- 不修改 `core_schemas.py`。
- 不重生成/覆盖 `core_contracts.schema.json`。
- 不修改 `ownership_registry.json`、`contract_manifest.json`。
- 不实施数据库迁移、生产 Port 或真实用户接入。
- 不把 PR Draft、评论、AI 生成的建议或静态检查当作 Owner 批准。

### 10.4 推荐决议单（未签署、仅供Owner逐项决定）

以下是基于cleanup真实基线的推荐决议，不构成批准，也不授权修改SingleSource。

| 决议项 | 推荐结果 | 允许推进的范围 | 必须保持的阻断 |
|---|---|---|---|
| D01 / R03-CR-01 / Issue #18 | REVISE_THEN_APPROVE_SYNTHETIC_DEV_ONLY | 采用source_context_kind + M02 ObservationGroup/Member内部模型；把deep_patch_models导入模型纳入字段核对；FreshnessPolicy与DB Record分离映射；HMAC仅M02受限列可见；M04计数由关系派生，0组/1组可保留MECHANISM_ONLY/LOW | HIGH仍需VERIFIED且至少2个可区分组；PanelGroup不得充当ObservationGroup；生产启用等待隐私/安全与临床审核 |
| D02 / R03-CR-04 / Issue #19 | SPLIT_APPROVAL_AFTER_P0B | 可先批准双Release、M16 PathQueryResult DTO、规范化路径边和BFS算法目标 | P0B-10 result_ref目标Owner、P0B-12 Receipt Archive存储/加密/RLS/留存未决前，不批准最终结果持久化链；不得新建第二Receipt系统 |
| D03 / R03-CR-07 / Issue #20 | REVISE_THEN_APPROVE_SYNTHETIC_DEV_ONLY | active收敛为production-only；queryable仅供BFS与图节点/边受控RLS；使用cleanup真实GUC `fm_v14.synthetic_path_query` | 事务级GUC/连接池隔离测试、RAG/Embedding/legacy projection隔离、PG16正向SQL BFS未通过前不得关闭 |
| D04 / M17 Issue #11 | HOLD | 可继续完善不含私有Oracle的ReviewPort合同和公开合成测试输入；M17决议写入时校验资质，M11激活时保留第二道重验 | Stage A2、私有Judge真实ACL、四角色隔离及独立Judge运行证据未通过前，不启用正式JudgeReadPort |
| D05 / M16 Evidence Intelligence | HOLD_SEPARATE_CR | 另立独立CR，补Atomic Claim、ClaimEvidenceLink、ClaimValidationReceipt、反向证据召回、KnowledgeDependency失效传播和Retrieval execution Port；继续复用PostgreSQL + Hybrid RAG/GraphRAG，不建设第二图数据库 | 不把这些新增主张级能力塞入R03-CR-04路径算法审批；未完成前不得宣称M16 Evidence Intelligence全链路完成 |
| D06 / M04 Runtime / M04-CR-06 / M00 DEV05 | HOLD_EXISTING_DEPENDENCY | 复用现有M04-CR-06与M00 DEV05处理idempotency scope、UNKNOWN/对账、wall-clock deadline、per-tool timeout、Attempt/Checkpoint Owner | 当前idempotency_key无UNIQUE；未确定M05 Receipt和M00 Checkpoint归属前，不增加第二套Attempt/Checkpoint/Receipt表 |
| D07 / M16 legacy ownership | HOLD_SEPARATE_OWNER_DECISION | 对旧m16_knowledge_chunks/kg_nodes/kg_edges作LEGACY_FROZEN/NO_RUNTIME_READ/NO_AUTHORITATIVE_WRITE候选处置，使Registry与最终SQL权限一致 | 不删除历史表、不恢复旧表运行时读取/写入；取得M16/M00 Owner决议前不改Registry权威源 |

**D02的分阶段边界：** M16算法/DTO与M05通用Receipt存储是两个审批面。M04仅保存 `path_query_invocation_id`；链路为 M04 invocation → `receipt_ref` → M05 ToolExecutionReceipt → `result_ref` → 不可变 M16PathQueryResult 工件。P0B-10/12未决时只能冻结前段字段/算法合同，不能假定result_ref归M04、M05或M16任一方所有。

### 10.5 当前人手有限时的审批组织

1. 项目负责人可以作为CR Sponsor/Project Owner，对架构范围、优先级和“仅合成开发”授权作出明确决议；签核必须标注其真实身份、角色、范围、日期和对应commit。
2. 没有真实指派的M02/M04/M16/M17/M00/M05模块Owner，登记为 `OWNER_PENDING`；不得由AI代签，也不得把同一人的一份项目级签字伪装成多个独立Owner签字。
3. 可先由项目负责人批准“仅在一次性合成PG16环境开发/验证”的有限范围；该批准不等于生产批准，不解除临床、隐私、安全和数据权限门禁。
4. M17 Professional Reviewer必须使用真实、可核验的专业资质和独立身份；Planner不得兼任Verifier，SUT不得兼任Independent Judge。缺少真实人员时，相关专业审核/独立Judge能力保持关闭。
5. 自动化测试只能证明合同实现行为，不代替专业临床审核、隐私/安全审查或数据库Owner授权。没有合格审核人员时，生产健康决策与真实用户接入保持禁止。

建议Owner采用以下机器可读决议值：`APPROVE_SYNTHETIC_DEV_ONLY`、`REVISE`、`REJECT`、`HOLD_DEPENDENCY`。每项决议必须附批准范围和阻断条件；不能只写“同意”。

### 10.3 批准后的唯一实施顺序

1. 冻结 cleanup baseline SHA 和本审阅件0.2表中全部相关 SingleSource 文件 Blob SHA。
2. 逐项记录 CR 决议与批准证据。
3. 先改 Python model 与 SQL 字段合同，按上表逐项实施。
4. 从 Python 唯一生成 JSON Schema。
5. 同步 Ownership Registry 和 Manifest。
6. 先运行 Python/静态字段映射测试。
7. 在独立合成 PG16 环境编译 DDL，再执行正向、负向、并发和权限测试。
8. M17 独立 Judge 只读取经授权的 SUT 证据，独立验证结果；Judge 不得写回 SUT。
9. 全部证据通过后，才由相应 Owner 决定 PR 是否转 Ready、合并及是否允许后续开发准入。

**最终结论：** 本文已完成基于 cleanup 唯一基线的字段差异识别与变更提案；CR 仍未批准，权威源修改未实施，PG16 真实验收未执行。不得将本文件状态提升为 IMPLEMENTED / ACCEPTED / PRODUCTION。


---

## 11. 字段类型、SQL 有效约束与跨模块遗漏的第二轮核对

本节补充原有字段名映射中尚未完整表达的 SQL 类型、NULL/default/generated/CHECK/UNIQUE/FK 语义，以及会影响真实执行的差异。基线固定为 cleanup tip 47433af0c0d7610f1176c55b8cd6d9ec4d6df024；所有 After 仍为候选，不改变权威源。

### 11.1 Python/Schema 实际导出链

1. core_schemas.py 不是唯一 Python 模型源；它从 deep_patch_models.py 导入 TelemetryBatch、TelemetryAggregateProposal、TelemetryPoint（嵌套）、PhysiologicalContext、Tier2BConfirmation 等。
2. deep_patch_models.py 已在当前 Manifest.files 中登记，Git Blob SHA 为 9b7ca9d61f50c56b4bdeffad9e41f0a152eff0f9，Manifest SHA-256 为 03830b52566d4fcb12c1ed72181cf42c686d0299095a42fb0defb93f2571bc6a，字节数 15,449。
3. 现有 94 个 Schema defs / Manifest models 包含 deep_patch_models 导入模型；不能把 TelemetryBatch、TelemetryPoint 误判为不存在，也不能只扫描 core_schemas.py 的 class 声明。
4. Python→Schema 一致性测试必须通过 core_schemas.py 的真实导出入口加载所有 import，校验导出模型集合、字段、默认值、Literal、嵌套引用及 public union visibility。

### 11.2 M02 类型/约束遗漏

#### A. FactVersion SQL 类型补录

原 2.1 已列出字段名，本表补充 SQL 类型和列约束。所有原字段均保持原类型/约束，不提出无必要的类型重写。

| 字段组 | cleanup SQL Before |
|---|---|
| 身份/版本 | tenant_id uuid NN；subject_person_id uuid NN；fact_id uuid NN；fact_version_id uuid NN；version_no bigint NN CHECK > 0；expected_version bigint NN CHECK >= 0 |
| discriminator/来源 | record_kind text NN DEFAULT FACT CHECK = FACT；fact_type text NN enum CHECK；metric_code/source_ref/source_context_ref text NN；source_tier text NN enum CHECK；source_weight numeric(3,2) GENERATED ALWAYS AS (...) STORED |
| 来源审计 | source_origin/ingestion_method/source_check_state/asserted_by_actor_ref/recorded_by_actor_ref/submitted_by_actor_ref text NN；professional_review_ref text NULL |
| 时间 | effective_time timestamptz NULL；effective_date date NULL；effective_time_precision text NN；effective_period text NULL；recorded_time timestamptz NN DEFAULT clock_timestamp()；valid_from/valid_until timestamptz NULL |
| TTL/值 | ttl_policy_ref uuid NULL；raw_value/raw_unit text NULL；normalized_value numeric NULL；normalized_unit/unit_dictionary_version text NULL；missing_reason text NULL |
| HFG/面板 | hfg_decision_ref uuid NN；decision_outcome text NN DEFAULT ACCEPTED CHECK = ACCEPTED；panel_group_ref/assay_method_code text NULL |
| 参考区间 | lab_ref_low/lab_ref_high/functional_opt_low/functional_opt_high numeric NULL；abnormal_flag text NULL enum CHECK |
| 结构化内容 | structured_payload_json jsonb NN DEFAULT {}；physiological_context/tier2b_confirmation jsonb NULL；observation_granularity text NN DEFAULT DISCRETE enum CHECK；aggregation_receipt_ref text NULL；payload_schema_ref text NN；payload jsonb NN DEFAULT {"record_kind":"FACT"} |

关键表约束：PK (tenant_id,fact_version_id)；UNIQUE (tenant_id,fact_id,version_no)；UNIQUE (tenant_id,fact_version_id,subject_person_id)；FK 绑定 fact_heads、HFG decision、freshness policy；valid_from/valid_until、effective_time_precision、source_tier、normalization/missing_reason、numeric finite、reference interval、structured payload、Tier2B evidence 等 CHECK 必须原样保留。

SQL-only 字段的完整分层：
- expected_version：CAS 写命令字段，不属于不可变事实 DTO。
- source_weight：数据库生成列，不由 Python/LLM 写入。
- decision_outcome：固定 ACCEPTED 的 DB invariant，不是用户可提交字段。
- payload：兼容信封；必须证明其与 structured_payload_json 的单一事实正文关系，不能形成第二个事实真源。
- Python-only contract_kind：JSON Schema discriminator，不新增 SQL 列。

#### B. FreshnessPolicy 的持久化映射不是一对一

cleanup m02_freshness_policies 当前列为：
- tenant_id uuid NN；
- policy_id uuid NN；
- metric_code/purpose/source_tier text NN；
- policy_version bigint NN CHECK > 0；
- ttl_seconds/half_life_seconds bigint NULL CHECK > 0；
- no_expiry boolean NN DEFAULT false；
- time_basis text NN DEFAULT PRECISE_SAMPLE CHECK PRECISE_SAMPLE/USER_CONFIRMATION；
- approval_status text NN CHECK PROPOSED/APPROVED/REVOKED；
- professional_approval_ref text NULL；
- enabled boolean NN DEFAULT false。

额外 CHECK：
- USER_CONFIRMATION 只允许 TIER_2B_USER_CONFIRMED_REPORT + DELIVERY_GRADE_0_FOUNDATIONAL；
- no_expiry 与 ttl_seconds NULL/非 NULL 必须一致；
- enabled=true 必须 APPROVED 且 professional_approval_ref 非空；
- source_tier 必须是受控枚举。

当前 Python FreshnessPolicy 缺少 tenant_id 与 policy_version；Schema 因从 Python 导出也缺少这两项。After 不能简单把 FreshnessPolicy 当作完整 DB row。候选决议必须二选一：
1. FreshnessPolicy 保持无租户的计算 DTO，新增 MODULE_INTERNAL FreshnessPolicyRecord 映射完整 SQL 行；或
2. M02 Owner 明确 tenant_id 由受控 Port 注入、policy_version 只作为 DB metadata，并增加独立只读 Record DTO。
迁移前需检查租户归属、policy_version 单调性、已启用策略是否具备批准引用；不得将历史 PROPOSED 策略自动升级为 APPROVED。

#### C. M02 DB-only 物理对象字段

| 表 | cleanup 字段/类型 | 所有权与映射 |
|---|---|---|
| m02_hfg_decisions | tenant_id/decision_id/subject_person_id/proposal_ref uuid；idempotency_key/request_hash/outcome/submitted_by_actor_ref text；recorded_time timestamptz | M02 DB record；request_hash 64 位 SHA；UNIQUE tenant+subject+idempotency_key；不是 M05 Receipt |
| m02_fact_heads | tenant_id/subject_person_id/fact_id uuid；current_version_no bigint NN DEFAULT 0 CHECK >=0 | M02 CAS head；只允许 current_version_no 受控更新 |
| m02_fact_lifecycle_events | tenant_id/subject_person_id/fact_version_id uuid；event_seq bigint identity；state/reason_ref text；recorded_time timestamptz | M02 append-only 生命周期记录 |
| m02_fact_conflict_tickets | tenant_id/subject_person_id/conflict_ticket_id uuid；opened_at timestamptz；comparison_policy_ref text | M02 冲突工单记录 |
| m02_fact_conflict_members | tenant_id/subject_person_id/conflict_ticket_id/fact_version_id uuid | M02 关系行；复合 FK 同时约束 ticket 与 fact 主体 |
| m02_fact_conflict_decisions | tenant_id/subject_person_id/conflict_ticket_id/decision_id uuid；outcome/reviewer_ref/evidence_ref text；recorded_time timestamptz；decision_seq bigint identity | M02 append-only 冲突决定 |
| m02_timeseries_telemetry | tenant_id/subject_person_id/batch_ref uuid；device_stream_ref/metric_code/unit/source_ref text；measured_at/received_at timestamptz；value numeric；quality_flag text | 对应 deep_patch_models.TelemetryBatch + TelemetryPoint；received_at SQL 默认；MISSING 必须 value IS NULL；不得写入 FactVersion 高频原始点 |
| m02_panel_groups | tenant_id/subject_person_id uuid；panel_group_ref/source_report_ref/protocol_release_ref/panel_kind text | 面板/曲线分组；不是 ObservationGroup；当前没有独立 typed row model，须由 M02 Owner 决定 DB-only 或 MODULE_INTERNAL |

#### D. ObservationGroup 候选列的类型锁定建议

当前 2.2 只有字段名，缺少类型和列级约束。候选类型建议：
- tenant_id/subject_person_id/observation_group_ref：uuid NOT NULL；
- grouping_rule_version：bigint NOT NULL CHECK > 0；
- grouping_rule_sha256：text NOT NULL CHECK 64 位小写 hex；
- grouping_basis：text NOT NULL CHECK SPECIMEN_REF / COLLECTION_EVENT_REF / VERIFIED_SOURCE_CONTEXT；
- source_identity_hmac：bytea NOT NULL CHECK octet_length=32；
- source_identity_key_version：text NOT NULL；
- verified_by_actor_ref：text NOT NULL；
- verified_at/created_at：timestamptz NOT NULL，created_at DEFAULT clock_timestamp()；
- Member.fact_version_id：uuid NOT NULL；assigned_by_actor_ref text NOT NULL；assigned_at timestamptz NOT NULL。

HMAC 建议固定 HMAC-SHA-256，输入用长度前缀编码并包含域分离标签、tenant UUID、subject UUID、grouping_basis、identity_kind、canonical source identity。密钥只在 KMS/受控服务；不存明文身份、不把 HMAC 放入公共 Schema。source_identity_key_version 与 grouping_rule_version 分开锁定；轮换必须有可审计 re-key/alias，不允许双写形成两个独立组。以上 bytea 与编码规则仍需 M02/Security Owner 在 R03-CR-01 中确认，不能当作已批准 SQL。

### 11.3 M04 实际 SQL 约束与遗漏

#### A. M04 表字段类型/约束补录

| 表 | 当前字段类型/约束摘要 |
|---|---|
| m04_tasks | tenant_id/subject_person_id/task_id/turn_id uuid NN；task_version bigint NN CHECK >0；complexity_level text NN CHECK L1/L2/L3；runtime_state text NN CHECK PEV 状态枚举；max_steps_per_turn integer NN DEFAULT 6 CHECK 1..6；steps_used integer NN DEFAULT 0 CHECK 0..max_steps；repair_count integer NN DEFAULT 0 CHECK 0..1；natural_language_question_rounds integer NN DEFAULT 0 CHECK 0..3；authorization_epoch bigint NN CHECK >0；checkpoint_ref/checkpoint_hash text NULL |
| m04_clinical_hypotheses | tenant_id/subject_person_id/hypothesis_id/task_id uuid NN；hypothesis_version bigint NN CHECK >0；record_kind text NN DEFAULT HYPOTHESIS CHECK固定值；hypothesis_code/status text NN；knowledge_release_refs text[] NN；rule_release_ref text NN；created_at timestamptz NN DEFAULT clock_timestamp() |
| m04_hypothesis_evidence | tenant_id/subject_person_id/hypothesis_id/fact_version_id uuid NN；hypothesis_version bigint NN；复合 FK 同时绑定 hypothesis 和 M02 fact |
| m04_tool_invocations | tenant_id/subject_person_id/invocation_id/task_id/turn_id uuid NN；node_ref/tool_name/tool_version text NN；canonical_args_hash text NN CHECK 64 位小写 hex；node_call_number integer NN CHECK 1..3；idempotency_key text NN；receipt_ref text NULL；external_state text NN CHECK NOT_EXECUTED/IN_FLIGHT/SUCCEEDED/FAILED/UNKNOWN |
| m04_pathway_hypothesis_assessments | tenant_id/subject_person_id/hypothesis_id uuid NN；hypothesis_version bigint NN；pathway_code/knowledge_release_ref/retrieval_receipt_ref/m08_rule_eval_receipt_ref text NN；graph_path_edge_refs uuid[] NN CHECK 非空；m07_ratio_receipt_refs text[] NN DEFAULT {}；evidence_tier/grade_level/abnormality_severity/confidence_band/intervention_target text NN enum；independent_observation_groups integer NN CHECK >0；alternative_explanation_refs text[] NN CHECK 非空；is_diagnosis boolean NN DEFAULT false CHECK false |

#### B. 当前幂等性测试合同有一处错误，必须修正

当前 m04_tool_invocations 的唯一约束是：
- UNIQUE (tenant_id, task_id, turn_id, tool_name, tool_version, canonical_args_hash)
- UNIQUE (tenant_id, task_id, turn_id, node_ref, node_call_number)

当前没有 idempotency_key UNIQUE，也没有独立 idempotency registry。原 M04-C02 “幂等唯一键只允许一个逻辑调用”的通过标准不能写成当前 SQL 已实现。

After 候选必须由 M04/M00/M05 Owner 决定幂等键作用域，例如 tenant+task+turn+idempotency_key，及相同 key 不同 args/tool/version 时的冲突行为。实施前扫描历史重复 key；不能直接删除或合并历史调用。UNKNOWN 结果在对账前不得盲目重放外部副作用。

#### C. 墙钟延迟、重试与 Checkpoint 的真实缺口

- RuntimeBudget 当前有 max_steps_per_turn、max_tool_calls_per_node、max_semantic_repairs、max_natural_language_question_rounds 和使用计数；没有 max_runtime_ms、deadline_at、per-tool timeout、elapsed latency 或 deadline propagation。
- m04_tasks 只有 checkpoint_ref/checkpoint_hash，没有 checkpoint payload/version/created_at/restore receipt。
- m04_tool_invocations 没有 attempt_no、started_at、completed_at、timeout_ms、elapsed_ms、retry_after、error_code、result_hash；external_state=UNKNOWN 不能替代 attempt/reconciliation ledger。
- 当前 M00 物理表只有 event_identity/outbox/inbox/audit_log，没有 M00 checkpoint 表。因此 Checkpoint 的存储 Owner/Port 必须由 M04/M00 决议；不允许另建第二套 M00 event/outbox/receipt。
- 当前 tool_name/tool_version 是 text，未见数据库层 Tool Registry allowlist、scope、timeout、retry class、idempotency policy 绑定。必须由受控 Tool Port/Registry 约束；模型不能任意指定工具。
- PEV 状态机和次数预算已存在，但缺少 wall-clock stop condition。After 应明确安全红旗、授权失效、硬截止、预算耗尽、不可恢复错误、UNKNOWN 未对账、依赖冲突的停止/转人工条件。

**更正 M04-C02：** 在 idempotency_key 唯一约束及 Port 实施前，该测试是“当前基线缺陷检测”，预期应发现可重复插入风险；批准并实施后才可改为“并发重复提交只产生一个逻辑调用”。不得把候选通过标准写成当前已通过。

### 11.4 M16 Evidence Intelligence 与旧对象所有权冲突

#### A. 旧知识表权限与 Ownership Registry 不一致

当前 SQL 对旧 m16_knowledge_chunks、kg_nodes、kg_edges 后续执行：
- REVOKE INSERT/UPDATE/DELETE FROM fm_v14_m16；
- REVOKE SELECT FROM fm_v14_m16,fm_v14_m04；
- 只向 fm_v14_m16_publisher 授予 SELECT；
- SQL 注释标明 legacy candidate tables frozen historical structures。

但当前 ownership_registry 对上述三个旧表仍登记：
- normative_status = OWNED_CANDIDATE；
- authoritative_write_owner = M16/KNOW；
- read_contract_owner = M16。

这与最终有效 SQL 权限不一致。After 候选应由 M16/M00 Owner 决议将其标记为 LEGACY_FROZEN / NO_RUNTIME_READ / NO_AUTHORITATIVE_WRITE，或提交其他明确处置；不删除历史表，不恢复写权限，不把旧 kg_nodes/kg_edges 当成第二套活跃 GraphRAG。

#### B. Evidence Intelligence 尚缺的物理/执行合同

当前 evidence_sources、canonical_chunks、edge_evidence、Evidence Tier、GRADE、quarantine、curation、Release seal/revocation、embedding profile/vector table 已存在。但当前 edge_evidence 只有 supporting_claim_code，没有 claim stance；也没有完整原子主张验证闭环。

必须补成候选执行合同，同时遵守M16模块规格15.2/15.9的DTO-only边界（仍复用当前PostgreSQL/Hybrid RAG/GraphRAG，不建设独立图数据库）：
1. Atomic Claim：ClaimSpec为任务级DTO，包含atomic_claim_text、claim_sha256、claim_scope、population_scope、source_ref/source_version、chunk_ref和excerpt_locator；不新增EvidenceClaim权威表。
2. ClaimEvidenceAssessment：任务级DTO表达SUPPORTS / CONTRADICTS / CONTEXTUALIZES / INSUFFICIENT / NOT_APPLICABLE、evidence locator、Evidence Tier、GRADE、适用性和不确定性。
3. 当前m16_edge_evidence只有supporting_claim_code，没有claim stance；如需持久化stance，优先经CR批准扩展现有m16_edge_evidence列及CHECK，不另建ClaimEvidence表。
4. ClaimValidationResult：记录验证器版本、输入证据快照Hash、状态SUPPORTED / CONTRADICTED / INSUFFICIENT / CONFLICTED / NOT_APPLICABLE、冲突说明和不确定性；保持任务级结果DTO，通过M05通用Receipt追溯，M05仍是唯一Receipt Archive Owner。
5. Reverse Evidence Retrieval：复用同一受控Retrieval Port和Release，以contradiction-first查询召回阴性、反例、撤稿、更正和不适用人群；检索未完成、超时或截断不得默认“无反证”。
6. Knowledge Dependency：从现有source/source_version、canonical chunk、edge/path、Release manifest、M00事件及M04引用关系派生依赖；如需持久化索引，先CR评估扩展现有manifest/关系对象，不新建第二依赖数据库。
7. Retrieval execution Port：m16_retrieval_extensions.sql当前只有embedding profile、chunk embedding、release guard和索引；尚无完整生产RetrievalRequest查询闭环。必须定义lexical/vector/GraphRAG融合、tenant/Release过滤、重排、反向召回和M05 Receipt绑定。

MedRAGChecker思想必须落实到任务级原子主张、证据片段定位、支持/反驳判定、知识图谱兼容性、验证器版本和失败门禁；不能仅在Prompt中写“请核验证据”。

#### C. M16 BFS 预算和结果合同补充

当前 cleanup SQL 与 Python 都按全局 pending queue 计算 frontier；当前 expansions 按出队状态计数且包含 root。CR-04 After 的 per-depth frontier、discovered/enqueued-state 预算、稳定 path_index、request/result/path Hash 仍是待实施目标。当前 SQL 函数不返回 path_index/request_sha256/path_sha256/result_sha256；Python/SQL 成功状态也尚未统一。所有预算语义必须由 SQL 与 Python 黄金向量共同验证，不能只通过静态字符串测试。

### 11.5 M17 Guard 的精确行为与字段约束缺口

当前 SQL 实际行为必须准确表述：

- m17_work_item_guard：只检查 QUEUED 初始状态、状态迁移、work_item_version 递增及主体/计划/Receipt 引用不变；没有要求 ASSIGNED/IN_REVIEW/WAITING_FOR_INFO/PAUSED 必须同时具备 assigned_actor_ref + credential_verification_ref。
- m17_decision_guard：会检查 work item 当前 IN_REVIEW、reviewer_actor_ref 与 assigned_actor_ref 一致、credential_verification_ref 与 work item 当前绑定一致、decision_version CAS、reviewer 不等于 verifier/planner、plan/dependency SHA 匹配。
- m17_decision_guard 不等于 credential validator；该触发器本身没有完整检查 credential.actor_ref 是否等于 reviewer、valid_from/valid_until、credential_revocations、qualified_roles、domain_scope、action_scope_codes、jurisdiction 与当前 decision/action 是否匹配。
- 但不能据此说系统完全没有资质复核：后续 m11_activation_guard 会再次 JOIN credential_attestations，并检查 q.actor_ref、valid_from/valid_until、jurisdiction、qualified_roles/domain_scope/action_scope_codes 覆盖、credential_revocations、decision_revocations及更新版本。该检查能阻止无效决定进入计划激活，但不能阻止不合格的 ProfessionalReviewDecision 先被插入；After应在M17决议写入时也执行当前资质校验，M11激活时保留第二道重验。
- m17_credential_attestations 当前 action_scope_codes text[] 没有 cardinality > 0 CHECK；m17_tech_verification_receipts.domain_coverage text[] 没有非空/枚举 CHECK；plan_content_sha256/dependency_sha256 是 text，SQL 没有 64 位小写 hex CHECK；assertions 仅 CHECK jsonb_typeof='array'，未校验 mandatory assertion、唯一 assertion_code 和 PASS/FAIL 关系。
- ReviewWorkItem/ProfessionalReviewDecision 的 tech_status 在 SQL 已固定 PASS 并参与复合 FK；Python/Schema 缺少该 Literal 字段。
- Independent Judge Runner、JudgeReadPort、Eval append-only Store、Oracle ACL 和四角色隔离没有在当前 SingleSource 真实实现；fm_v14_m17 是专业审核业务角色，不是 Judge。

### 11.6 变更字段的 Before/After、迁移与兼容性要求

| 变更字段/对象 | Before 类型/约束 | After 候选类型/约束 | 变更理由 | 迁移影响 | 依赖/兼容/测试 |
|---|---|---|---|---|---|
| FactVersion.source_context_kind | 不存在 | text NN DEFAULT UNKNOWN + enum CHECK；Python Literal；Schema enum | 区分来源场景，禁止把 Opaque ref 当验证 | 旧行全部 UNKNOWN；禁止从 ref 非空自动回填 | M02→M04/M17；旧 DTO 增加可选兼容版本；P/N/B/C/PERM/R |
| FreshnessPolicy.tenant_id | SQL uuid NN；Python/Schema 缺失 | 另建 FreshnessPolicyRecord.tenant_id uuid NN，或明确由 Port 注入 | DB row 与计算 DTO 不是同一对象 | 先盘点租户归属；不回填审批状态 | M02/M00；新增内部模型不进入公共 union |
| FreshnessPolicy.policy_version | SQL bigint NN CHECK >0；Python/Schema 缺失 | FreshnessPolicyRecord.policy_version bigint NN CHECK >0 | 策略版本不可只依赖 policy_id | 扫描旧版本并建立单调版本 | M02/M04；并发版本锁测试 |
| ObservationGroup.source_identity_hmac | 不存在 | bytea NN CHECK octet_length=32（候选） | 稳定识别来源且不暴露 PII | 旧事实不自动分组；经验证来源才受控回填 | M02/Security；HMAC 黄金向量、key rotation、权限测试 |
| ObservationGroup.grouping_rule_sha256/key_version | 不存在 | text 64 位 SHA + text key version | 锁定算法和密钥版本 | 同版本冲突必须停止，不能覆盖 | M02/M00；并发规则锁测试 |
| M04Task | SQL 表存在；Python/Schema 模型缺失 | MODULE_INTERNAL model，字段逐项映射 SQL | 防止任务持久化与 DTO 双定义 | 不改历史 SQL 行；按状态枚举校验 | M04/M00；CAS、状态迁移、恢复测试 |
| M04ToolInvocation | SQL 表存在；Python/Schema 模型缺失 | MODULE_INTERNAL model，字段逐项映射 SQL | 调用账本必须可校验 | 历史调用保留；先扫描重复 idempotency_key | M04/M05/M00；幂等、UNKNOWN、重试并发测试 |
| m04_tool_invocations.idempotency_key | text NN，无 UNIQUE | 经 CR 确认 scope 后 UNIQUE；不得预先假定 scope | 当前唯一键没有约束该字段 | 先查历史重复键和冲突参数 | M04/M00；同 key 同 args、同 key 不同 args 并发测试 |
| RuntimeBudget wall-clock fields | 无 deadline/timeout/elapsed | 候选 max_runtime_ms/deadline_at/per-tool timeout/elapsed receipt | 次数预算不等于延迟预算 | 新字段对旧 task 采用显式迁移默认，不伪造已运行时间 | M04/M00；超时边界、取消传播、重启恢复 |
| M16PathQueryResult | 无独立模型；SQL JSONB | MODULE_INTERNAL DTO，含 graph_release_ref、request/path/result Hash、path_index、status、budget echo | 结果可重放、可独立验证 | 旧结果不能补造 Hash；旧 release_ref 不自动当双 Release | M16/M04/M05；SQL/Python 黄金向量 |
| ClaimSpec/ClaimEvidenceAssessment/ClaimValidationResult | 当前无完整可执行DTO/Port；m16_edge_evidence只有supporting_claim_code | 任务级MODULE_INTERNAL DTO；如需持久化stance，CR批准后只扩展现有m16_edge_evidence，不新增EvidenceClaim/Receipt表 | 落实MedRAGChecker主张级验证并避免第二知识库 | 不迁移成新权威实体；只有可追溯source/chunk/excerpt才能进入SUPPORTED/CONTRADICTED | M16/M17/M04/M05；反向召回、M05 Receipt与撤稿失效传播 |
| M16旧表 ownership | Registry 写 Owner M16/KNOW；SQL 已 revoke M16/M04 写/读 | Owner 批准后改为 LEGACY_FROZEN/NO_RUNTIME_READ/NO_AUTHORITATIVE_WRITE | SQL 有效权限与 Registry 冲突 | 不删表、不迁移/删除历史数据 | M16/M00；权限矩阵回归 |
| ReviewWorkItem.tech_status | SQL text NN DEFAULT PASS CHECK PASS；Python/Schema 缺失 | Literal['PASS'] | 复合 FK 依赖该字段 | 现有 SQL 值固定 PASS；Python/Schema 同步 | M17；Schema 生成回归 |
| ProfessionalReviewDecision.tech_status | SQL text NN DEFAULT PASS CHECK PASS；Python/Schema 缺失 | Literal['PASS'] | 复合 FK 依赖该字段 | 同上 | M17；决策 CAS 回归 |
| TechVerificationReceipt.plan_content_sha256/dependency_sha256 | SQL text NN，无 SHA 格式 CHECK；Python Sha256 | text NN + 64 位小写 hex CHECK | 防止格式不一致 | 迁移前扫描非 64 位/大写/空值，禁止静默修复 | M17/M11；N/B/R |
| TechVerificationReceipt.domain_coverage | SQL text[] NN，无非空/枚举 CHECK；Python tuple，无 min_length | 非空且受控 enum；Python Field(min_length=1) | 保证技术验证覆盖声明可信 | 迁移前扫描空数组/未知值 | M17；N/B/PERM |
| credential scope/validity | FK 仅保证 credential 行存在 | SQL/Port 校验 actor、有效期、revocation、role/domain/action/jurisdiction | FK 不等于资质当前有效 | 旧决定不自动补资格；缺证据标记 REVIEW_REQUIRED | M17/Security；expiry/revoke 并发 |
| M17 ReadPort/Judge | 无 Registry read_ports、无 Judge 独立 DB role | 机器可校验 allow/deny matrix + 独立 SUT RO + Eval append-only identity | 业务审核与独立验证不能共用身份 | 不迁移 Oracle 真值；只迁移公开合成 SUT fixture | M17/M00/Security；ACL、越权写、撤权测试 |

### 11.7 六类测试的执行状态字段

原有 M02/M04/M16/M17 P/N/C 测试表保留。每个测试 ID 必须在最终执行登记中另有以下列，不能只写测试用例描述：

- test_id、module、test_type（POSITIVE/NEGATIVE/BOUNDARY/CONCURRENCY/PERMISSION/REGRESSION）
- fixture_id、synthetic_run_id、baseline_commit、SQL Blob SHA、Python/Schema Blob SHA
- precondition、action、expected_result、actual_result
- DB role、tenant scope、subject scope、authorization epoch
- SQLSTATE / application error code、request_hash/result_hash
- execution timestamp、duration_ms、runner identity、log artifact ref
- status（NOT_RUN/PASS/FAIL/BLOCKED）、reviewer、evidence_ref

任何没有 actual_result、log artifact ref、runner identity 的用例保持 NOT_RUN。Python reference PASS 不得填入 PG16 SQL PASS；静态检查 PASS 不得填入并发/权限 PASS。

### 11.8 本轮复核结论

本轮新增发现：
1. Python 模型导入依赖 deep_patch_models.py 必须进入完整字段核对范围。
2. FreshnessPolicy 与 m02_freshness_policies 不是一对一映射，缺 tenant_id/policy_version。
3. M04 当前 idempotency_key 没有 UNIQUE；原 M04-C02 的“当前 SQL 幂等已保证”表述不成立。
4. M04 现有次数预算不包含墙钟 deadline/per-tool timeout；checkpoint 只有 ref/hash，M00 无 checkpoint 表。
5. M16候选规格现已定义任务级ClaimSpec/ClaimEvidenceAssessment/ClaimValidationResult方向；当前SingleSource仍缺可执行claim stance、验证Port、反向检索和依赖失效传播。必须遵守DTO-only/现有表扩展/M05 Receipt边界，不新增EvidenceClaim或第二Receipt库。
6. M16 旧知识表的 Ownership Registry write owner 与最终 SQL revoke 权限冲突。
7. M17 decision guard 会核对 assignment/credential ref 与 planner/verifier/hash，但没有完整验证资质当前有效性和角色范围。

以上均为候选审查发现，不构成 CR 批准。PR #21 继续保持 Draft；SingleSource 未修改；PG16 仍 NOT_RUN；不得批准合并。


### 11.9 六类测试的具体补充用例

原有 M02/M04/M16/M17 正向、负向、并发用例保留。以下边界、权限、回归用例必须加入最终执行登记；当前均 NOT_RUN。

| 模块 | 边界 B | 权限 PERM | 回归 R |
|---|---|---|---|
| M02 | 时间精度 YEAR/MONTH/DATE/UNKNOWN 互斥；TTL 到期前/到期点/过期后；HMAC 长度 31/32/33 bytes；同 rule_version 的 SHA/key_version 冲突 | M02 可读 HMAC；M04/M17 只读非敏感 group/member；普通 Agent/Judge 不可读 HMAC、密钥或原始来源身份 | 旧 FactVersion JSON、旧 HFG 回执、重复报告/OCR 不增加独立组；source_context_kind 缺省兼容 UNKNOWN |
| M04 | steps=0/最大值/最大值+1；repair=0/1/2；questions=0/3/4；deadline 前/到期点/超时后；tool timeout 与 task deadline 先后触发 | 仅授权 Tool Port 可执行；任意 tool_name、失效 authorization_epoch、跨 subject Receipt、M04 写 M17 decision 均 DENY | PEV 状态图、RuntimeBudget 旧 DTO、旧 task/invocation 记录、M05 Receipt/UNKNOWN 对账行为 |
| M16 | max_depth/rows/frontier/expansions 的 N-1/N/N+1；空图、单节点、环路、密集同层；statement_timeout 前/触发/后 | synthetic 只允许受限图 BFS；RAG、Embedding、canonical chunks、legacy projection 不得读 synthetic；普通用户/错误角色/跨 tenant DENY | SQL/Python 黄金 Hash；打乱节点/边插入顺序；Release seal/revoke；active/queryable 拆分前后回归 |
| M17 | credential valid_from/valid_until 临界点；decision valid_until；空 roles/domain/action；重复 assertion_code；SHA 63/64/65 位 | Judge SUT READ ONLY；Eval 仅 append；Business Agent/Codex/CI DENY Oracle；M17 Professional Review 不得写 M02/M04/M16 | 旧 ReviewWorkItem/Decision、tech_status 固定 PASS、credential revoke 历史、M11 activation gate 与旧授权 epoch |

### 11.10 当前 CI 的阻断定位（同步前后状态）

- 旧PR head 8ffc8a4 的 workflow run #136 曾因两个Job失败；GitHub Job日志下载接口返回404，不能把未读取的日志描述为已定位。
- 该失败发生在PR分支尚未继承cleanup最新CI workflow及其索引之前。cleanup tip `47433af0c0d7610f1176c55b8cd6d9ec4d6df024` 已更新全量索引和 M16 gate workflow；本次同步后必须重新运行，旧run不能代表当前head。
- 最新cleanup workflow的M16 gate已按Issue #20审批状态分阶段：没有Owner批准标记时，只要求 `m16_release_active` 与PR base完全一致，并禁止提前引入 `m16_release_queryable`；只有Issue #20存在由仓库Owner `olala95` 发布的明确决议标记、并同时绑定 `core_contracts.sql` 与 `m16_recursive_path_contract.sql` 的Blob SHA及“仅合成图路径查询、不启用生产”的范围，才启用production-only active + synthetic-only queryable断言。
- 这避免了旧workflow同时要求“active与base完全一致”又要求“active必须production-only”的逻辑冲突。CR未批准时不修改权威SQL；CR批准后也必须由SQL/ReadPort实现和PG16验收满足后续断言。
- PR分支全量文件索引必须以cleanup最新索引为底稿，再合入四份候选模块规格的实际字节数和本交叉核对件；不得覆盖cleanup最新workflow/Runbook行。
- 当前PR #21仍未执行PG16数据库验收。静态检查通过也不能代替M02/M04/M16/M17正向、负向、并发、权限测试。



### 11.11 PR #21 当前 head 的 CI 证据

- 当前 PR #21 head：b7ac424365ac0b306c4d9b73e69a68d0c55c236f；cleanup base：47433af0c0d7610f1176c55b8cd6d9ec4d6df024；compare ahead 68 / behind 0；PR 仍 Draft。
- 当前 head 对应 workflow run #183。首次执行与一次 rerun均显示两个Job FAILURE：static-layout-manifest-security、m16-production-gate-invariant。GitHub Jobs API显示两个Job均runner_id=0、runner_name为空、steps=[]，开始后约3秒结束；没有分配Runner、没有执行任何步骤。Job log endpoint返回404。因此这不是已执行测试的失败结果，不能归因于代码断言。
- 早期workflow的唯一源扫描曾把metadata_before/contract_manifest.json误判为第二份权威源；最新cleanup workflow已加入metadata_before历史快照排除。该旧问题已在base修正。
- 已独立复核并通过的静态输入：Manifest 25/25文件路径与实际SingleSource文件集合一致；25个文件的字节数和SHA-256逐一一致；全量文件索引491个路径无缺失/陈旧/字节数不匹配；受限Judge文件名扫描无命中；public controller input SHA-256与manifest一致；WITHHELD source_inventory行的sha256为null且git_blob_sha未提供，按Python dict.get语义均为None。
- PR head与cleanup base的26个00_权威合同_SingleSource文件Blob逐一一致；本PR没有修改权威SQL/Python/Schema/Ownership/Manifest。
- 8个workflow维护入口文档的本地链接独立复核无断链；10份原件保护/起始指纹JSON的JUDGE_PRIVATE_SOURCE键和files/checks行未发现非空私有哈希；split_judge_dataset.py无硬编码私有SHA常量或64位指纹。
- 因GitHub Runner未启动，static-layout-manifest-security中的AST、JSON、SQL结构、local-link、pip install和unittest步骤均未执行；m16-production-gate-invariant的base SQL比较也未执行。不得声称CI PASS，也不得把历史test_results.txt当作本次CI结果。
- 合并准入仍BLOCKED。需先恢复/确认该私有仓库GitHub Actions Runner分配与执行能力，获得真正带步骤的CI结果；随后取得CR/Owner决议和真实合成PG16证据。
### 11.12 cleanup 基线再次刷新（2026-11-06）

- 最新 cleanup 分支头为 47433af0c0d7610f1176c55b8cd6d9ec4d6df024。本轮相对上一基线的提交仅涉及 workflow 与全量文件索引；core_contracts.sql、core_schemas.py、deep_patch_models.py、core_contracts.schema.json、ownership_registry.json、M16 BFS SQL/reference 的 Blob 未变化。
- 最新 cleanup workflow 已将 metadata_before 历史快照从活跃唯一源扫描中排除；该修复来自 base，本 PR 不再修改 workflow。
- PR #21 分支同步上述 cleanup tip 后，重新核对所有 SingleSource Blob 与 Manifest，并以最新 PR head 重新运行 CI。PR 仍保持 Draft。


### 11.13 cleanup 基线同步补充（2026-11-06）

- 最新 cleanup tip 47433af0c0d7610f1176c55b8cd6d9ec4d6df024 相对前一基线 bce329b7ef559f17219f4098edf49650916e2b0c 新增的 2 个提交，包含M17原件保护/指纹审计、source_inventory脱敏、Judge Runbook、workflow和索引更新。
- PR #21 同步这些基础文件；M17候选规格采用最新base正文并保留本PR新增的14.10 SQL Guard/资质校验候选章节，避免覆盖cleanup对原件保护与隐私治理的更新。
- source_inventory中的私有来源统一使用JUDGE_PRIVATE_SOURCE编号，公开sha256/git_blob_sha保持null；不得恢复真实来源路径、私有哈希或敏感映射。
- 本轮仍不改SingleSource权威文件；合并后必须重新核对最新base的所有权威Blob和Manifest。


## 12. Owner 决策建议单（本轮继续推进；未构成正式批准）

本节把技术审计发现收敛为可由项目负责人逐项确认的决策。审阅人可以批准建议、要求修改或暂缓。**本文件作者不能替代模块 Owner/CR 签核；所有权威源修改仍须等待正式批准。**

### 12.1 建议决议摘要

| 决策编号 | 关联项 | 建议选择 | 理由与边界 | 当前状态 |
|---|---|---|---|---|
| DEC-18-01 | Issue #18 / M02 | 采用规范化 ObservationGroup + Member；source_context_ref 仅作来源追溯，不直接充当组主键 | cleanup 中 source_context_ref 是 OpaqueValue；无法证明稳定身份、唯一性、规则版本及可重放分组。禁止复制事实正文；HMAC 仅限 M02 内部 | OWNER_DECISION_REQUIRED |
| DEC-18-02 | Issue #18 / M04 | M04 只保存已验证 group refs；independent_observation_groups 改为派生值；缺组允许 MECHANISM_ONLY/LOW，禁止 HIGH | 防止 LLM 自报组数；M17 独立重算 distinct group 数 | OWNER_DECISION_REQUIRED |
| DEC-19-01 | Issue #19 / M16 | 采用 cleanup 现有 PL/pgSQL FIFO BFS，不替换为递归 CTE；CR-04 的 per-depth frontier 与 discovered-state 预算作为两端同步 After | 避免第二套寻路实现；SQL/Python 必须共享排序和预算语义 | OWNER_DECISION_REQUIRED |
| DEC-19-02 | Issue #19 / M05/M16/M04 | M16PathQueryResult 作为领域 DTO；通用执行回执复用 M05 Receipt Archive；M04 账本通过 receipt_ref 追溯，不新增 M16 Receipt 表 | 保持 M05 单一回执权威；路径结果工件的不可变存储 Owner 未定前禁止 HIGH/持久化最终评估 | OWNER_DECISION_REQUIRED |
| DEC-20-01 | Issue #20 / M16/M00/DB | active 收敛 production-only；queryable 仅供 BFS 与图节点/边受控 RLS；RAG/Embedding/legacy projection 继续 active | 当前 active 含 synthetic 分支且跨用途复用；必须消除合成开关扩散 | OWNER_DECISION_REQUIRED |
| DEC-20-02 | Issue #20 / DB/Security | 合成开关必须 transaction-local，连接池 session GUC 泄漏负向测试为必测项 | GUC 不是认证凭据；数据库名、受限角色、tenant/RLS、Release 属性共同构成隔离 | OWNER_DECISION_REQUIRED |
| DEC-11-01 | Issue #11 / M17/Security | Stage A2、历史清理、真实身份 ACL 与四角色隔离维持独立 P0 HOLD，不因本轮字段审计通过而关闭 | 当前树/私有资产迁移不等于历史对象和 ACL 真实验收 | P0_HOLD |

### 12.2 决议生效前的硬性条件

1. Issue #18：确认 HMAC 密钥归属、轮换策略、内部列访问、来源规范化算法及规则版本锁；不得把 HMAC、原始来源身份或私有金标写入公共 Schema/Manifest/日志。
2. Issue #19：明确 path_query_result 工件的唯一存储 Owner、不可变性、保留期、授权读取与哈希规则；在决议前只允许临时结果，不允许产生可用于 HIGH 的持久化路径评估。
3. Issue #20：明确 synthetic queryable 的实际授权角色和 RLS 策略对象清单；验证合成 switch 不能放开 chunks、RAG、Embedding、legacy projection。
4. Issue #11：真实身份权限测试与 Stage A2 远端历史清理仍须按独立批准窗口执行，不在本轮擅自 force-push 或处理 GitHub 管理的 PR refs。
5. 四项均须登记正式 CR 编号、批准人/角色、批准时间、批准的文件与 Blob SHA、回滚策略。没有这些证据，不能把状态改为 APPROVED。

### 12.3 推荐实施顺序

A. 先批准 DEC-18-01/02 和 DEC-19-01/02/DEC-20-01/02 的合同方向。
B. 按批准决议生成精确 SingleSource patch plan（文件、对象、字段、约束、函数、RLS、Schema、Registry、Manifest）。
C. 对 patch plan 做静态一致性检查与第二人/独立审阅；本项目当前缺少完整专业团队时，必须明确记录“项目负责人批准”和“独立技术验证未完成”，不得伪装成双人审批。
D. 在一次性合成 PG16 数据库实施迁移并执行正向、负向、并发、RLS、回滚测试；测试不得连接生产数据库。
E. 只有权威源变更、CI、PG16 证据和 M17 独立 Judge 全部满足准入门槛后，才重新评估 PR #21 Draft 状态。

**本决策建议单当前状态：PROPOSED / NOT_APPROVED / NO_AUTHORITATIVE_CHANGE.**


## 13. 项目负责人方向确认与 CR 审批状态登记

### 13.1 方向确认记录

- 日期：2026-11-06。
- 确认来源：项目负责人在本轮对话中对“采用第12节建议技术方向并进入CR决议阶段”的回复为“好”。
- 记录解释：该回复登记为**项目方向性确认**，不扩张解释为各模块Owner正式批准、正式CR签核、数据库迁移授权或生产变更授权。
- 当前状态：`PROJECT_DIRECTION_CONFIRMED` / `MODULE_OWNER_APPROVAL_PENDING` / `CR_NOT_APPROVED` / `NO_SINGLE_SOURCE_CHANGE_AUTHORIZED`。

### 13.2 已确认的方向，不等于已批准的实现细节

| 决策 | 方向确认 | 仍待正式批准/确认的细节 |
|---|---|---|
| DEC-18-01 | 采用可验证的规范化 ObservationGroup/Member 方向 | source_context_ref 复用边界、HMAC 输入规范、密钥Owner/轮换、唯一键、规则版本锁、RLS及回放算法 |
| DEC-18-02 | M04只消费已验证组，HIGH不得接受模型自报组数 | M04关联表字段/复合FK、派生计数一致性、延迟约束实现、M17独立重算ReadPort |
| DEC-19-01 | 保留cleanup现有PL/pgSQL FIFO BFS；算法After需SQL/Python同步 | per-depth frontier边界、discovered-state计数时点、截断哨兵、排序/Hash规范、黄金向量 |
| DEC-19-02 | M16领域结果DTO复用M05通用Receipt体系，不建第二套Receipt Archive | 路径结果不可变工件唯一Owner、result_ref目标、保留期、权限、哈希与恢复策略；必须与P0-B决议一致 |
| DEC-20-01 | 生产active与受控synthetic queryable分离；RAG/Embedding/legacy projection保持生产门禁 | 具体函数调用清单、RLS策略清单、执行角色、SECURITY INVOKER/search_path及权限撤销 |
| DEC-20-02 | synthetic开关按事务局部使用，并验证连接池泄漏 | SET LOCAL/事务结束恢复、session级残留拒绝、角色/tenant/RLS隔离及非合成环境拒绝证据 |
| DEC-11-01 | M17 Judge安全治理单独维持P0 HOLD | Stage A2全历史扫描、远端refs处理审批、私有ACL真实ALLOW/DENY、四角色隔离和复扫证据 |

### 13.3 CR 审批责任矩阵（待填真实授权角色，不虚构签名）

| CR/Issue | 必须参与的责任角色 | 项目负责人方向确认 | 模块Owner批准 | 正式CR批准 | 真实PG16验收 |
|---|---|---|---|---|---|
| R03-CR-01 / Issue #18 | M02、M04、M17、DB/Security | CONFIRMED | PENDING | NOT_APPROVED | NOT_RUN |
| R03-CR-04 / Issue #19 | M16、M04、M05、M00、DB | CONFIRMED | PENDING | NOT_APPROVED | NOT_RUN |
| R03-CR-07 / Issue #20 | M16、M00/DB、M04、M17、Security | CONFIRMED | PENDING | NOT_APPROVED | NOT_RUN |
| M17 P0 / Issue #11 | M17、安全负责人、仓库Owner | HOLD_ACKNOWLEDGED | PENDING | NOT_APPROVED | NOT_RUN |
| M17-CR-01 / Issue #25 | M17、M11、DB/Security | PENDING（需单独确认） | PENDING | NOT_APPROVED | NOT_RUN |
| Issue #5 / 专业审核签核 | 临床、营养、药学、循证、医疗安全及隐私专业审核角色 | NOT_CONFIRMED | PENDING | NOT_APPROVED | NOT_RUN |

说明：当前尚未登记真实模块Owner姓名/账号及授权凭据。不得把项目负责人方向确认自动复制为所有模块Owner批准。若项目现阶段由单人兼任多个Owner角色，必须由项目负责人明确角色兼任授权，并在决议记录中逐项声明；独立技术验证仍须由可复核自动化证据/Judge完成。

### 13.4 当前允许与禁止的动作

**允许：**
1. 完成各CR的精确字段、对象、函数、RLS、Schema、Registry、Manifest补丁清单。
2. 补充不接触生产数据的静态检查、合成测试设计和PG16隔离验收脚本草案。
3. 为每项正式决议准备批准人、批准时间、CR编号、基线Blob SHA、目标Blob SHA和回滚字段。

**禁止：**
1. 未正式CR批准前修改 `00_权威合同_SingleSource/` 下SQL、Python、JSON Schema、Ownership Registry、Manifest。
2. 未完成P0安全批准前执行Stage A2远端写操作、force-push或处理GitHub管理的PR refs。
3. 把PG16脚本存在、静态检查通过或Python参考实现通过写成真实数据库验收通过。
4. 把项目方向确认、Issue评论或本审阅件本身标记为正式CR批准。

### 13.5 下一交付物

R03-CR-01、R03-CR-04、R03-CR-07已分别在对应Issue评论形成独立Owner决议包；本文件统一维护字段交叉核对与总签核登记。M17专业审核资质/技术回执差异单独跟踪为M17-CR-01 / Issue #25；Issue #5只负责真实合格专业审核人签核。下一步只补齐各单元签核与精确Patch Plan，不复制新的规格文件。
- cleanup基线与逐字段Before/After；
- 精确修改文件、对象、字段、函数、约束及权限清单；
- Schema/Ownership Registry/Manifest增量；
- 向前迁移、回滚和兼容性策略；
- 正向、负向、并发、RLS和故障恢复测试；
- Owner决议项与明确的禁止项；
- 待签核区及机器可读审批状态。

三份审批包完成后，再逐项取得正式CR批准。Issue #11继续单独保持P0 HOLD，不混入三个功能CR，也不允许其安全门禁被功能开发绕过。

**本节最终状态：方向已确认；正式CR未批准；SingleSource未授权修改；PG16真实验收未执行。**


## 14. 四项审批单元与一个独立安全阻断（同一审阅文件内）

本节将第2—11节的字段、类型、约束、Owner、测试和迁移发现收敛为三个R03 CR单元及一个M17专业审核技术CR单元。避免复制重复规格；每个CR仍须单独批准，不能以一次总体同意覆盖所有实现细节。Issue #11仍是独立安全阻断，不与功能CR混签。

### 14.1 R03-CR-01 / Issue #18：M02 来源分组与 M04 HIGH 门禁

**建议决议：** M02 唯一写入 ObservationGroup/Member；M04 只引用已验证组；M17 独立重算，不信任调用方整数。

| 范围 | cleanup Before | After 候选 | 待决议 |
|---|---|---|---|
| FactVersion 来源 | source_context_ref 是 text/OpaqueValue；无 source_context_kind | 增加 source_context_kind，旧行默认 UNKNOWN | REPORT_FIELD 不单独证明标本/采集事件身份 |
| ObservationGroup | 无规范化 group/member 关系 | M02 内部表保存 HMAC、规则版本、验证人和 fact 成员映射 | HMAC-SHA-256 长度前缀编码、KMS Owner、key rotation/re-key、唯一键、RLS |
| FreshnessPolicy | SQL 有 tenant_id/policy_version；Python/Schema 缺失 | 新增 MODULE_INTERNAL FreshnessPolicyRecord，或明确 Port 注入租户并另设 Record DTO | 计算 DTO 不等于完整 DB row；历史 PROPOSED 不自动升级 |
| PanelGroup | m02_panel_groups 表达检测面板/曲线 | 保留现有语义，不复用为 ObservationGroup | 区分报告、标本、采集事件、设备会话 |
| M04 HIGH | independent_observation_groups 为调用方整数，SQL 只检查数量和严重度 | 通过已验证 group refs 关联，计数派生；UNVERIFIED 禁止 HIGH | 复合 FK、延迟一致性约束、M17 独立重算 ReadPort |
| Judge | 无完整 Judge ReadPort | 只读最小 group/member 投影 | 不读取 HMAC、密钥或原始来源身份 |

迁移原则：
1. 历史 source_context_kind 全部 UNKNOWN；不得因 source_context_ref 非空自动推断。
2. 不为历史事实自动生成 ObservationGroup；不得从报告 ID、panel_group_ref、OCR 重复件或 fact_version 数量推断独立来源。
3. 只有可验证来源身份才建立 group/member；无法证明时保持 UNVERIFIED，不计入 HIGH。
4. HMAC 轮换必须有受控 re-key/alias；不得双写制造两个独立组，不得把 HMAC 写入公共 Schema、日志或 Judge Oracle。
5. FreshnessPolicy 历史审批状态原样保留。

必须测试：
- 正向：同一标本多指标/多 assay/重复检测归一组；两个可验证 specimen/collection event 形成两组；同一事实多版本不增加组数。
- 负向：仅有报告 ID、panel_group_ref、重复 OCR、UNKNOWN 来源不得增加组数；未验证组不得进入 HIGH。
- 并发：相同来源并发分组、同一 rule_version 不同 SHA、重复成员插入、HMAC key rotation 并发。
- 权限：M02 受控写；M04/M17 最小列只读；普通角色不得读取 HMAC/KMS key/原始来源身份。
- 回归：FactVersion CAS、HFG 决策、FreshnessPolicy 租户/版本/审批状态不回退。

签核：M02/M04/M17 临时模块Owner（@olala95）已于2026-11-06作出范围内 PARTIAL_OWNER_APPROVED；DB/Security/Privacy审查 PENDING；正式CR整体仍未批准；SingleSource修改 NOT_AUTHORIZED；PG16 NOT_RUN。

### 14.2 R03-CR-04 / Issue #19：M04 执行合同、M16 Evidence Intelligence、双 Release 与 Receipt

**建议决议：** 保留 M00/M04/M05/M16 分工及 PostgreSQL + Hybrid RAG/GraphRAG；补齐真实执行合同，不另建第二套 Agent、事实库、Receipt Archive、EvidenceClaim 数据库或独立图数据库。

| 范围 | cleanup Before | After 候选 | 待决议 |
|---|---|---|---|
| M04Task / M04ToolInvocation | SQL 表已存在；Python/Schema 缺 typed model | 增加 MODULE_INTERNAL 模型逐字段映射 SQL | task_version/runtime_state CAS、状态机、UNKNOWN 对账 |
| idempotency_key | NOT NULL 但无 UNIQUE | 由 M04/M00/M05 决定作用域后加唯一约束或等价幂等注册 | tenant+task+turn+key 仅候选；同 key 不同 args/tool/version 冲突语义待定 |
| RuntimeBudget | 有次数预算；无 deadline/per-tool timeout/elapsed | 增加 wall-clock deadline、timeout、elapsed、取消传播和停止条件 | 次数预算不等于墙钟预算 |
| Checkpoint | m04_tasks 仅 checkpoint_ref/hash；M00 无 checkpoint 表 | 明确唯一存储 Owner、不可变版本、恢复回执与权限 | 不新增第二套 Event/Outbox/Receipt |
| 双 Release | Request 有 knowledge/graph 双 Release；Receipt/Path DTO 绑定不完整 | 双 Release 显式绑定；旧 release_ref 仅作等于 knowledge_release_ref 的过渡别名 | tenant、seal、有效期、撤回、manifest 兼容 |
| BFS/PathResult | SQL/Python 当前均按 global pending queue 计 frontier；expansions 按出队状态计且含 root | per-depth frontier、discovered-state 预算、稳定 path_index、request/path/result Hash；SQL/Python 同步 | 黄金向量、截断、排序、Hash 规范 |
| Receipt | M04 调用账本；M05 是通用 Receipt Archive Owner | M16PathQueryResult 为领域 DTO；M05 保存通用 Receipt；M04 通过 receipt_ref 追溯 | 路径结果工件唯一 Owner/result_ref、不可变性、留存和恢复 |
| Evidence Intelligence | edge_evidence 缺 claim stance；无完整原子主张验证/反向检索闭环 | ClaimSpec、ClaimEvidenceAssessment、ClaimValidationResult 为任务级 DTO；复用 Retrieval Port/M05 Receipt | 不新建 EvidenceClaim 表；反向检索超时/截断不能当作“无反证” |
| Knowledge Dependency | 依赖分散于 source/chunk/edge/release/M00/M04 引用 | 从现有关系派生；必要时扩展现有 manifest/关系对象 | 撤稿、撤回、版本变更的失效传播 |
| Legacy M16 tables | SQL 已 revoke 旧表 M16/M04 读写；Registry 仍标 OWNED_CANDIDATE | Owner 批准后标 LEGACY_FROZEN/NO_RUNTIME_READ/NO_AUTHORITATIVE_WRITE | 不删历史表、不恢复权限、不建立第二套活跃图谱 |

必须测试：
- 正向：M04Task 创建/恢复/CAS；Receipt 绑定；合法双 Release；SQL/Python BFS 黄金向量一致；SUPPORTED 主张具备 source/chunk/excerpt locator。
- 负向：同幂等 key 不同参数冲突；UNKNOWN 不盲目重放；deadline 到期取消；Checkpoint hash 不符拒绝恢复；双 Release 不匹配拒绝；TRUNCATED/TIMEOUT/WAIT_RELEASE 不得用于 HIGH；未做反向召回不得声称无反证。
- 并发：同 key 并发调用、task_version CAS、authorization_epoch 撤权与工具启动竞争、Receipt 重复/UNKNOWN 对账、Release 撤回与查询竞争。
- BFS：root 计入 discovered-state；per-depth frontier；max_expansions+1 哨兵；同 depth 稳定排序；跨 Release edge 拒绝；request/path/result SHA 黄金向量。
- 回滚：兼容旧 DTO；保留历史调用；迁移失败可回滚；不得重放外部副作用。

签核：M04/M16/M17 临时模块Owner（@olala95）已于2026-11-06作出范围内 PARTIAL_OWNER_APPROVED；M05/M00/DB/Security/QA及P0-B Receipt决议仍PENDING；正式CR整体仍未批准；SingleSource修改 NOT_AUTHORIZED；PG16 NOT_RUN。

### 14.3 R03-CR-07 / Issue #20：生产 Release 与 synthetic queryable 隔离

**建议决议：** active 生产专用；queryable 仅开放受控图路径和必要节点/边 RLS；RAG/Embedding/legacy projection 继续使用 production-only active。

| 范围 | cleanup Before | After 候选 | 待决议 |
|---|---|---|---|
| m16_release_active | 同一函数含 production + synthetic 分支，并被多类对象复用 | 收敛为 production-only | 完整调用点清单与生产回归 |
| m16_release_queryable | 无独立门禁 | 新增受控图查询门禁；生产分支调用 active，synthetic 分支独立核验 | SECURITY INVOKER、固定 search_path、REVOKE PUBLIC、仅授予 M04/M16 |
| BFS/RLS | BFS 与图节点/边 RLS 复用 active | BFS 与必要 graph node/edge RLS 使用 queryable | 不扩大到其他表/视图 |
| RAG/Embedding/Projection | 当前使用 active | 继续使用 production-only active | synthetic 不得放行 canonical chunks、RAG、Embedding、legacy projection |
| GUC | 函数只检查 fm_v14.synthetic_path_query 值，不能证明 transaction-local | Harness 使用 SET LOCAL/set_config(..., true)，事务结束自动恢复 | session 残留、连接池复用负向测试 |
| Synthetic Release | 合成 DB、受限角色、tenant、fixture、enabled=false、seal/revocation/validity 等条件 | 全部保留并由 queryable 独立核验 | 不得伪装 PRODUCTION/APPROVED/enabled |

必须测试：
- 正向：一次性 fm_v14_synthetic_* PG16 数据库中，受限 M04/M16 角色、正确 tenant、transaction-local switch、有效 sealed fixture，执行现有 PL/pgSQL BFS 得到预期 node_ids/edge_ids。
- 负向：非合成 DB、错误角色、tenant 不匹配、无 seal、已撤回、过期、未生效、enabled=true、approval_status=APPROVED、switch 未开启均拒绝。
- 隔离：synthetic 不得出现在 canonical chunks、RAG、Embedding、legacy projection；只开放获批 BFS 和 graph node/edge RLS。
- 并发/连接池：事务提交/回滚后，同连接下一事务、池中另一请求、session-level GUC 残留均不得放行。
- 回滚：迁移中断可恢复；生产 Release 和生产数据不变；事务结束 switch 恢复默认。

签核：M16/M04/M17 临时模块Owner（@olala95）已于2026-11-06作出范围内 PARTIAL_OWNER_APPROVED；M00/DB/Security/QA PENDING；正式CR整体仍未批准；SingleSource修改 NOT_AUTHORIZED；PG16 NOT_RUN。


### 14.4 Issue #5：专业审核与合格审核人前置条件（不另建重复技术 CR）

Issue #5继续负责真实合格专业人员对医疗安全、循证、营养、药学、康复及专业审核流程的审查。AI审查、项目负责人审查或自动化测试均不能替代具备相应资质的审核人签核。

M17技术字段、资质实时校验、ReviewReadPort/JudgeReadPort、Eval append-only和权限合同已单独登记为 **M17-CR-01 / Issue #25**，不得在Issue #5重复建立第二份技术CR。Issue #25负责技术合同；Issue #5负责真实专业审查人员的身份/资质核验、专业范围意见、风险结论和最终专业签核。两者相互依赖，但不能相互替代。

当前状态：Issue #5 = QUALIFIED_REVIEWER_REQUIRED / NOT_APPROVED；M17-CR-01见[Issue #25](https://github.com/olala95/allgongnengyixue/issues/25)，仍为CR_NOT_APPROVED。未取得专业人员签核前，不得宣称临床/营养/药学安全审查完成或开放生产审核能力。

### 14.5 Issue #11：独立安全阻断，不属于功能 CR

Issue #11 继续 P0 HOLD，关闭条件独立于 R03-CR-01/04/07：
1. Stage A2 使用最新远端快照完成全 refs、可达对象、受限归档分块和私有指纹历史扫描；公开日志不暴露私有指纹。
2. 650 个非受限归档成员保全、changed-refs、First Changed Commit(s)、LFS 和回滚证据齐全。
3. GitHub 管理的 PR refs 走受支持流程；未获明确授权不 force-push、不改写远端历史。
4. Judge Runner 对私有 Oracle 真实 READ ONLY ALLOW；Codex、业务 Agent、普通 CI 真实 DENY。
5. Scenario Controller、Virtual Patient Actor、Simulator、Independent Judge 四角色真实隔离；Judge Eval Store 只追加，SUT 只读。
6. 私有真值/哈希/Blob 指纹不得进入公开主仓库、普通 CI、Prompt、RAG、日志或本审阅件。

Issue #11：P0_HOLD / NOT_RUN / NO_REMOTE_WRITE_AUTHORIZATION。

### 14.6 总签核登记（每项 CR 独立填写）

| 签核字段 | R03-CR-01 | R03-CR-04 | R03-CR-07 | M17-CR-01 |
|---|---|---|---|
| 正式 CR 编号 | R03-CR-01 / #18 | R03-CR-04 / #19 | R03-CR-07 / #20 | M17-CR-01 / #25 |
| 项目负责人/临时Owner决议 | @olala95 / INTERIM_OWNER / 2026-11-06 | @olala95 / INTERIM_OWNER / 2026-11-06 | @olala95 / INTERIM_OWNER / 2026-11-06 | @olala95 / INTERIM_OWNER / 2026-11-06 |
| 模块Owner范围内决议 | M02/M04/M17 PARTIAL_OWNER_APPROVED | M04/M16/M17 PARTIAL_OWNER_APPROVED | M04/M16/M17 PARTIAL_OWNER_APPROVED | M17 PARTIAL_OWNER_APPROVED |
| DB/Security/其他Owner审查 | PENDING | M00/M05/DB/Security/QA PENDING | M00/DB/Security/QA PENDING | M01/M03/M04/M05/M16/M11/DB/Security/QA按Port范围PENDING |
| 批准的基线 commit/Blob SHA | cleanup `47433af0c0d7610f1176c55b8cd6d9ec4d6df024` / 5个核心Blob SHA见Issue #18 | cleanup `47433af0c0d7610f1176c55b8cd6d9ec4d6df024` / 7个Blob SHA见Issue #19 | cleanup `47433af0c0d7610f1176c55b8cd6d9ec4d6df024` / 5个Blob SHA见Issue #20 | cleanup `47433af0c0d7610f1176c55b8cd6d9ec4d6df024` / 5个核心Blob SHA见Issue #25 |
| 批准的目标文件/Blob SHA | NOT_GENERATED | NOT_GENERATED | NOT_GENERATED | NOT_GENERATED |
| 回滚方案/批准人 | 候选回滚原则已记录；DB/Security确认PENDING | 候选回滚原则已记录；M00/M05/DB确认PENDING | 候选回滚原则已记录；M00/DB/Security确认PENDING | 候选回滚原则已记录；DB/Security/M11确认PENDING |
| 正向/负向/并发/权限测试 | NOT_RUN | NOT_RUN | NOT_RUN | NOT_RUN |
| 独立合成 PG16 | NOT_RUN | NOT_RUN | NOT_RUN | NOT_RUN |
| 最终状态 | PARTIAL_OWNER_APPROVED / EXTERNAL_OWNER_PENDING | PARTIAL_OWNER_APPROVED / EXTERNAL_OWNER_PENDING | PARTIAL_OWNER_APPROVED / EXTERNAL_OWNER_PENDING | PARTIAL_OWNER_APPROVED / EXTERNAL_OWNER_PENDING |

**本节状态：** 项目负责人已授权 @olala95 临时兼任M02/M04/M16/M17模块技术Owner；四项CR均已取得范围内PARTIAL_OWNER_APPROVED。未覆盖的M00/M01/M03/M05/M11/DB/Security/Privacy/QA依赖仍PENDING；权威源变更未授权，PG16真实验收未执行。


### 14.7 M17剩余核心合同：单独跟踪 M17-CR-01 / Issue #25

第5节已发现M17字段/约束、资质当前有效性、Owner ReadPort和Judge/Eval权限边界缺口。它们**不属于**R03-CR-01/04/07的批准范围，也不能混入Issue #11的Stage A2历史清理。为避免把M17缺口误判为已由三个功能CR覆盖，单独建立：

[M17-CR-01：M17技术合同字段一致性、Owner ReadPort与独立验证权限闭环](https://github.com/olala95/allgongnengyixue/issues/25)

**Issue #25当前状态：OPEN / M17_SCOPE_PARTIAL_OWNER_APPROVED / EXTERNAL_OWNER_PENDING / NO_SINGLE_SOURCE_CHANGE_AUTHORIZED。**

| 字段/对象 | cleanup Before | M17-CR-01 After候选 | 迁移/兼容要求 |
|---|---|---|---|
| TechVerificationReceipt.plan_content_sha256 / dependency_sha256 | SQL TEXT NN，无64位小写hex CHECK；Python Sha256 | SQL增加64位小写hex CHECK；Python/Schema保持同一格式 | 先扫描历史非法值，不静默修复；异常进入REVIEW_REQUIRED |
| TechVerificationReceipt.domain_coverage | SQL TEXT[] NN但缺非空/枚举CHECK；Python tuple缺min_length | SQL非空/唯一/受控枚举；Python Field(min_length=1) | 历史空数组/未知值保留并标记待复核，不伪造覆盖 |
| M17TechAssertion / assertions JSONB | Python有逐项结构、mandatory/唯一性/PASS-FAIL校验；SQL主要检查array类型 | SQL逐项validator与Python同规则 | 历史Receipt先只读扫描；旧PASS不自动升级 |
| ReviewWorkItem.tech_status | SQL固定TEXT 'PASS'并参与复合FK；Python/Schema缺字段 | Python/Schema Literal['PASS'] | 不改历史SQL值，重新生成Schema |
| ProfessionalReviewDecision.tech_status | 同上 | 同上 | 同上 |
| ReviewWorkItem状态前置条件 | Python要求ASSIGNED/IN_REVIEW/WAITING_FOR_INFO/PAUSED具备actor+credential；SQL guard缺等价检查 | SQL/Python状态前置条件一致 | 先扫描历史异常状态，不伪造资质引用 |
| credential_attestations / credential_revocations / decision_revocations | SQL对象存在；Python typed model/Schema映射缺失 | MODULE_INTERNAL typed models或明确DB-only合同；决议写入时校验actor、有效期、撤回、role/domain/action/jurisdiction | 历史决定缺资质证据不自动补造；标记REVIEW_REQUIRED |
| M17 ReadPort / Judge / Eval | Registry没有read_ports/write_ports；无完整Judge独立身份和Eval append-only实现 | subject/run-scoped最小ReadPort；Judge SUT READ ONLY；Eval独立APPEND ONLY身份 | 不读取私有Oracle；业务Agent/Codex/普通CI不得访问Oracle或修改Judge结果 |

Owner/权限边界：
- M17业务审核角色不等于Independent Judge；`fm_v14_m17`不得冒充Judge。
- Judge SUT读取身份与Eval追加身份必须分离；Judge不得写SUT，Eval身份不得读取/修改私有Oracle。
- M17 ReviewReadPort只能读取授权tenant/subject的最小列；M05 Receipt和M16历史Release必须通过各自Owner Port。
- 当前Ownership Registry只有objects结构；若要登记read_ports/write_ports，必须先批准Registry格式版本扩展或等价机器可验证权限合同，不能直接塞入未定义键。
- Issue #11继续独立P0 HOLD，负责Stage A2历史对象/私有指纹/远端refs/真实Oracle ACL治理；Issue #25负责M17业务与Judge运行时合同，不替代Issue #11。

Issue #25必须覆盖六类测试：正向Receipt/资质/读取/Eval追加；负向mandatory断言缺失、重复assertion、PASS隐藏FAIL、非法SHA、资质失效/撤回、跨tenant、Judge写SUT、业务身份写Eval；边界valid_from/valid_until与SHA长度；并发撤权与decision CAS；权限ALLOW/DENY；M11激活二次校验和历史Receipt回归。PG16仅在一次性合成数据库执行，真实身份/ACL还需私有Judge边界证据。当前均NOT_RUN。

**M17-CR-01签核：** M17临时Owner @olala95 已于2026-11-06作出范围内PARTIAL_OWNER_APPROVED；M11、M01/M03/M04/M05/M16源Port、DB/Security、Privacy/QA及Issue #11安全边界仍PENDING；目标Blob SHA、PG16/ACL证据和实施授权未完成。

**PR #21总阻断更新：** 三项R03功能CR（#18/#19/#20）之外，M17字段/权限合同还需Issue #25；Issue #11仍独立P0 HOLD。四项均未批准前，PR #21不能达到合并准入。


### 14.8 PR #16 ↔ PR #21 跨模块接口依赖：M03 MemoryView 与 M04 Checkpoint/Attempt

PR #16（当前HEAD `ada43c77ff2cef7c5222c844f9066c49a5dc3a5d`）已提出M03/M04 Owner ReadPort候选合同。PR #21必须显式消费这些接口，但不能把PR #16候选规格当作已批准物理实现。

| 接口/对象 | Owner与当前Before | PR #21需要的After响应合同 | 未满足时的M17状态 |
|---|---|---|---|
| M03MemoryViewReadPort | M03候选Owner；当前PR #21 M17 ReadPort矩阵未登记该Port | 经M17SUTReadPort代理；RunScope/M01 Guard绑定；固定query/field allowlist/max_rows；返回read_receipt_ref、query/result Hash、snapshot_ref、view_hash、source_version_vector、authorization_epoch、guard_receipt_ref、freshness_state、expires_at | M17 Judge消费端合同已获临时Owner范围内批准；M03源Owner/M01 Guard/DB Security及Owner Adapter未批准或未实现、授权/来源版本不一致：BLOCKED |
| M04RuntimeReadPort | cleanup当前m04_tasks只有基础Task/PEV字段及checkpoint_ref/hash | 基础字段可BASE_AVAILABLE；Checkpoint规范化只读快照、版本/CAS、Plan/DAG、source_version_vector、预算/deadline/wait/stop及Store Receipt仅在DEC-M04-05 + M04-CR-06 + DEV05获批归位后返回 | 只有ref/hash：Checkpoint完整性断言BLOCKED |
| M04InvocationReadPort | cleanup当前m04_tool_invocations只有基础Invocation身份/args hash/node_call/external_state/receipt_ref；idempotency_key无UNIQUE | 基础字段可BASE_AVAILABLE；Attempt引用、attempt_no、append-only事件序列仅在M04-CR-06获批归位后返回；幂等语义由DEC-M04-06/M05 Receipt合同证明 | Attempt未归位或幂等未批准：Attempt级/一次性副作用断言BLOCKED |
| CheckpointStorePort | M04候选Owner；M00拥有Worker Lease/Fencing/WorkAvailable；M04/M00共同批准事务边界 | 单一Owner Port提供版本CAS与规范化Checkpoint快照；不建立第二M00 Checkpoint表或M04 Attempt账本 | DEC-M04-05未批准：不得宣称恢复验收通过 |
| M05 Receipt / ReconciliationReceipt | M05唯一拥有外部副作用Receipt与UNKNOWN对账 | M17通过M05ReceiptReadPort读取不可变Receipt/对账回执 | M05 P0-B未批准或Port缺失：UNKNOWN/重试断言BLOCKED |

#### 必须维持的跨PR规则

1. M03 MemoryView是派生投影，不是第二健康事实库；健康事实条目必须引用当前有效M02 FactVersion，用户自述/模型假设不得升级为已验证事实。
2. Judge不得直连M03/M04业务表、自由SQL或执行工具；只经M17SUTReadPort调用对应Owner Port。
3. M04基础Task/Invocation字段与M04-CR-06扩展字段必须分开标注；PR #16中提出的候选字段不代表cleanup SQL已经存在这些字段/表。
4. 当前m04_tool_invocations的两组身份唯一约束不能替代idempotency_key唯一性或M05外部副作用幂等保证；DEC-M04-06未批准前必须先暴露基线重复写入风险，不得写成当前PASS。
5. Checkpoint正文、版本CAS与Attempt事件级验证必须等待DEC-M04-05、M04-CR-06、M00 DEV05和M05 P0-B相应Owner决议及真实Port/PG16证据。
6. M03 MemoryView独立验证的M17消费端合同已获临时Owner范围内批准；仍须M03源Owner/M01 Guard/DB Security批准ReadPort、Scope、撤权、快照、Hash和来源版本向量，并完成真实权限测试。

#### 跨PR测试映射

| 测试ID | 类型 | 核验内容 | 当前执行状态 |
|---|---|---|---|
| XPR-M03-P01 | 正向 | Judge按RunScope读取MemoryView，核对read receipt、query/result Hash、view_hash和source_version_vector | NOT_RUN |
| XPR-M03-N01 | 负向 | 跨tenant/subject/purpose、自由SQL、撤权后缓存重放 | NOT_RUN |
| XPR-M03-C01 | 并发 | MemoryView来源版本变化/撤权与读取提交竞态 | NOT_RUN |
| XPR-M04-P01 | 正向 | 读取cleanup当前基础Task/Invocation字段并标记BASE_AVAILABLE | NOT_RUN |
| XPR-M04-N01 | 负向 | 仅有checkpoint_ref/hash却要求证明Checkpoint正文/版本/CAS | NOT_RUN / BLOCKED |
| XPR-M04-N02 | 负向 | M04-CR-06未归位却读取Attempt事件表 | NOT_RUN / BLOCKED |
| XPR-M04-C01 | 并发 | Checkpoint CAS、Worker Fencing、Attempt/M05 Receipt UNKNOWN对账 | NOT_RUN |

**责任边界：** M03 ReadPort由M03 Owner提供，M17定义Judge消费合同；CheckpointStorePort由M04候选提供者与M00共同批准事务边界；M05 Receipt仍由M05拥有。Issue #25只跟踪M17消费端与Judge权限合同，不替代M03/M04/M00/M05各自的Owner CR。


### 14.9 临时单人Owner授权与四项CR范围内决议（2026-11-06）

项目负责人已在当前项目对话明确授权由 @olala95 暂时兼任M02、M04、M16、M17四个模块的技术Owner。授权及边界已登记于 [Issue #4](https://github.com/olala95/allgongnengyixue/issues/4)。该授权只覆盖四个模块本身，不转移M00/M01/M03/M05/M11/DB/Security/Privacy/QA及专业临床审核职责；M17技术Owner不兼任Independent Judge。授权持续至项目负责人撤销或正式模块Owner接任。

| CR | 已作出范围内决议的模块 | 主要决议 | 未决依赖 | 当前状态 |
|---|---|---|---|---|
| R03-CR-01 / #18 | M02、M04、M17 | 规范化可验证ObservationGroup；HMAC由M02受控服务/KMS持钥；M04只引用已验证组；0/1组可LOW/MECHANISM_ONLY；HIGH须VERIFIED且distinct group≥2、SIGNIFICANT；M17最小读取且不见HMAC | DB/M00/Security/Privacy：KMS、RLS、并发、ReadPort权限 | PARTIAL_OWNER_APPROVED |
| R03-CR-04 / #19 | M04、M16、M17 | 保留PL/pgSQL FIFO BFS；After采用per-depth frontier/discovered-state预算/确定性排序/截断与SQL-Python黄金向量；PathQueryResult为DTO，不建第二Receipt Archive；双Release显式绑定 | M00/M05/DB/Security/QA；P0-B Receipt；M04-CR-06/DEV05；Hash字节规范 | PARTIAL_OWNER_APPROVED |
| R03-CR-07 / #20 | M04、M16、M17 | active生产专用；queryable仅用于BFS与graph node/edge RLS；RAG/chunks/Embedding/legacy projection保持active；synthetic fixture严格隔离；GUC不作为认证凭据 | M00/DB/Security/QA：可信事务上下文、角色/RLS、连接池复用 | PARTIAL_OWNER_APPROVED |
| M17-CR-01 / #25 | M17 | SHA/domain/assertions/状态机/资质模型与SQL一致；Judge SUT RO、Eval APPEND ONLY；M17只定义受控ReadPort消费端 | M01/M03/M04/M05/M16/M11源Port、DB/Security/Privacy/QA；Issue #11 P0 | PARTIAL_OWNER_APPROVED |

**审批状态解释：** PARTIAL_OWNER_APPROVED只表示临时模块Owner在其授权范围内作出了明确技术决议；不等于跨Owner CR整体批准，不等于正式数据库变更授权，不等于PG16/ACL/CI验收通过。

**实施门禁：**
1. 先根据四项范围内决议生成逐字段/对象/函数/权限的精确Patch Plan，列出Before Blob SHA、目标变更、Schema/Registry/Manifest增量、向前迁移、回滚和正向/负向/并发/RLS测试。
2. 对跨Owner部分继续保持PENDING；不得通过临时Owner兼任将M00/M01/M03/M05/M11/DB/Security/QA职责一并吸收。
3. 只有范围内决议和所需外部Owner批准均满足后，才逐项授权修改SingleSource；每个CR独立提交、独立验证，不把多个CR合成一个无边界大补丁。
4. 所有PG16真实验收仅使用一次性合成数据库；生产数据库禁止连接。
5. Issue #11 Stage A2与远端历史处理独立保持P0 HOLD；不因本节决议而执行force-push、PR refs改写或Oracle ACL变更。

**当前总状态：** 四项CR已取得临时模块Owner范围内决议；跨Owner批准、目标Blob SHA、PG16/真实ACL证据仍未完成。PR #21保持DRAFT；SingleSource尚未修改；不允许合并main。


### 14.10 四项CR逐文件Patch Plan（基于cleanup唯一Before，2026-11-06）

本节是获批模块范围的实施计划，不是SingleSource变更本身。目标Blob SHA只能在具体补丁生成并复核后登记；当前全部目标SHA为NOT_GENERATED。不得从PR #21候选文档反向覆盖cleanup。

#### 14.10.1 唯一Before基线与生成规则

| SingleSource文件 | cleanup commit | Before Blob SHA | 变更归属 |
|---|---|---|---|
| `core_contracts.sql` | `47433af0c0d7610f1176c55b8cd6d9ec4d6df024` | `9780e05fb799fe2633c1335a1864c13984c9d669` | #18/#19/#20/#25 |
| `core_schemas.py` | 同上 | `476dbdf8fbb4c967eb50750eeb5a0d6594300052` | #18/#19/#25 |
| `core_contracts.schema.json` | 同上 | `ceb14224431c40e665dd8c03223696c9833626ac` | Python源生成结果 |
| `ownership_registry.json` | 同上 | `fa192869c6358d1cf28e81db3a54b6f4dbd9c4e7` | #18/#19对象Owner映射；不擅自增加read_ports键 |
| `contract_manifest.json` | 同上 | `35bc3c5645f771d68e813037d102cc3c54d28f32` | 四项CR状态、模型、文件Hash/bytes |
| `m16_recursive_path_contract.sql` | 同上 | `24632aa2173701be3b61edb22212a73a9c0a2919` | #19/#20 |
| `m16_m03_reference.py` | 同上 | `2d9f877c1a274f3ef06fb86addb40de68c6e63f4` | #19 SQL/Python BFS参考 |
| `m16_retrieval_extensions.sql` | 同上 | `c59d47607984ffd8b39435d7324e841fb69d31da` | #20只做active不变量核对；除非Patch Plan证明必要，不改动 |

生成规则：
- `core_schemas.py`是模型源；`core_contracts.schema.json`由同目录`generate_contracts.py`生成，不手工独立维护。
- 该生成器同时重建`core_contracts.sql`中的GENERATED PEV GUARD区块。运行前后必须检查该区块及SQL差异，不得覆盖CR手工SQL补丁；生成器运行一次并固定输出SHA。
- `deep_patch_extensions.fragment.sql`是构建输入，不是第二份可执行DDL；唯一可执行SQL正文仍为`core_contracts.sql`。不重复运行历史`apply_deep_patches.py`。
- 现有合成测试入口优先更新：`tests/test_core_contracts.py`、`tests/test_m16_m03_contracts.py`、`tests/test_m07_m09_m11_m17_contracts.py`、`tests/pg16_contract_regression.sql`、`tests/pg16_m16_m03_regression.sql`、`tests/pg16_m07_m09_m11_m17_regression.sql`。不另造重复测试包。

#### 14.10.2 R03-CR-01 / Issue #18：M02 ObservationGroup + M04 HIGH + M17读取

| 文件 | Before对象/字段 | After补丁对象/字段 | 必须同步 |
|---|---|---|---|
| `core_contracts.sql` | `m02_health_facts.source_context_ref`为text；无source_context_kind；无ObservationGroup表 | source_context_kind DEFAULT UNKNOWN +受控枚举CHECK；新增`m02_observation_groups`与`m02_observation_group_members`；HMAC 32-byte BYTEA、rule SHA/key version、grouping_basis、verified actor/time；rule_version advisory lock与唯一约束；成员复合FK、每个fact/rule最多一个组、append-only、RLS | M02唯一写；M04/M17最小列只读；HMAC/密钥/原始来源身份不得对M04/M17授权 |
| `core_contracts.sql` | `m04_pathway_hypothesis_assessments.independent_observation_groups > 0`且HIGH只检查数量/严重度 | 计数改为派生值且允许0；新增`m04_pathway_assessment_observation_groups`，复合FK绑定M02已验证组；HIGH要求VERIFIED、distinct group数≥2、SIGNIFICANT及规则版本/Hash一致 | 不接受LLM/调用方权威整数；M17独立重算关联集合 |
| `core_schemas.py` | FactVersion无source_context_kind；M04Proposal允许调用方提交ge=1整数 | FactVersion增加Literal source_context_kind；Draft不接收group count；Final输出包含只读派生count、verification_state、rule_version/rule_sha与group refs；ObservationGroup/Member作为MODULE_INTERNAL模型，不放入不必要的公共事实Union | Python validator与SQL黄金向量一致；旧source_context_ref不自动升级 |
| `core_contracts.schema.json` | 缺source_context_kind/内部组映射 | 由Python源重新生成；公开Draft/Final输入输出边界清晰 | 不手工改Schema |
| `ownership_registry.json` | 无ObservationGroup/Member及M04关联对象 | 登记两个M02对象和一个M04关联对象；Owner/Writer分别M02、M02、M04；不新增未定义read_ports键 | 对象可见性MODULE_INTERNAL；不转移M02事实Owner |
| `deep_patch_field_crosswalk.json` | 无source_context_kind映射 | 增加FactVersion字段映射及来源语义 | 保留现有PanelGroup映射，不把PanelGroup迁移成ObservationGroup |
| `contract_manifest.json` | 无R03-CR-01已决议状态/新增模型 | 登记CR状态、内部模型、生产门禁、文件SHA/bytes | 不写虚构Owner/批准时间 |

M02 HMAC编码只由受控M02服务/KMS产生；DB不持密钥。历史事实全部UNKNOWN/UNVERIFIED，不自动生成group/HMAC/member。密钥轮换显式re-key，禁止静默双组。DB/Security仍须批准KMS、角色/RLS、列级权限和advisory-lock并发实现。

#### 14.10.3 R03-CR-04 / Issue #19：M04执行引用 + M16 BFS/双Release

| 文件 | Before对象/字段 | After补丁对象/字段 | 必须同步 |
|---|---|---|---|
| `core_contracts.sql` | M04 assessment只有knowledge_release_ref与graph_path_edge_refs UUID[]；路径没有Release/调用Receipt复合绑定 | 新增graph_release_ref、path_query_invocation_id及规范化`m04_pathway_assessment_edges`关系；关系行绑定tenant/subject/hypothesis/version/graph_release/path_index/edge_position/edge_id，复合FK指向M16图边和M04 assessment | M16仍拥有图边；M04拥有assessment关系；历史裸UUID数组保留为LEGACY_UNVERIFIED，不猜测回填Release |
| `core_schemas.py` | M16PathQuery仅有release_ref；M16RetrievalReceipt只回显release_ref；M04Proposal将graph_path_edge_refs作为输入 | M16PathQuery明确graph_release_ref；RetrievalReceipt显式回显knowledge_release_ref与graph_release_ref，旧release_ref只作只读兼容别名；新增MODULE_INTERNAL M16PathQueryResult DTO；M04 Final引用path_query_invocation_id及graph_release_ref，不把裸UUID数组作为权威路径 | 不把M16PathQueryResult加入第二Receipt模型；M05通用Receipt Archive保持唯一 |
| `m16_recursive_path_contract.sql` | global pending queue frontier；expansions按出队计数；无稳定path_index/request/path/result Hash | per-depth frontier；discovered-state预算（root计入）；max_rows只计depth>0；邻居及输出路径稳定排序；上限+1截断哨兵；TRUNCATED不返回可用于HIGH的部分路径；返回预算回显、path_index与Hash字段 | SQLSTATE 57014→TIMEOUT并回滚；NOT_FOUND只表示有界范围内未找到 |
| `m16_m03_reference.py` | Python global pending queue；排序按node_codes/edge_ids；Python已有部分query/path/result SHA，SQL未对齐 | 与SQL统一per-depth/discovered-state/排序/预算/状态/字段；生成相同黄金向量 | Python不得继续独立采用json.dumps并声称等同PostgreSQL jsonb::text/JCS |
| `core_contracts.schema.json` | 缺双Release/PathResult DTO变更 | 从Python模型生成 | 只作为派生Schema |
| `ownership_registry.json` | 无M04 assessment-edge对象 | 登记M04写入的关系对象；M16PathQueryResult标DTO-only，不登记物理表 | 不增加第二图数据库/Receipt Archive |
| `contract_manifest.json` | 无新模型/算法版本登记 | 登记M16 BFS算法版本、PathQueryResult DTO、双Release及M04关系对象 | 更新真实Hash/bytes |

**Hash字节规范仍为实现前阻断：** 必须先选定有版本号的明确编码，给出Python与PostgreSQL相同输入/输出的逐字节黄金向量（Unicode、UUID、空数组、排序、预算截断）。在PG16证明同字节前，不实现或宣称request/path/result Hash闭环通过。M05 P0-B未批准前，不创建路径结果Archive、不擅自确定result_ref存储与保留策略。Checkpoint正文/Attempt事件、deadline/timeout持久化仍属于DEC-M04-05/06、M04-CR-06、M00 DEV05，不夹带进本CR。

#### 14.10.4 R03-CR-07 / Issue #20：production active 与 synthetic queryable

| 文件 | Before对象/调用点 | After补丁对象/调用点 | 必须保持 |
|---|---|---|---|
| `core_contracts.sql` | `m16_release_active`同时接受PRODUCTION与受限SYNTHETIC；BFS、node/edge/chunk RLS、RAG/legacy projection复用 | active收敛为production-only；新增SECURITY INVOKER、固定search_path的`m16_release_queryable`；仅BFS与graph node/edge SELECT RLS改用queryable | chunks/RAG/legacy projections/Embedding INSERT guard/Embedding SELECT policy继续使用active |
| `m16_recursive_path_contract.sql` | m16_bounded_bfs调用active | 只把路径查询门禁改为queryable；不夹带CR-04 BFS算法补丁 | BFS签名/算法按CR-04单独变更 |
| `m16_retrieval_extensions.sql` | Embedding guard/SELECT policy调用active | 默认不改；作为静态不变量与PG16负向测试对象 | synthetic不得写入/读取Embedding，不得进入RAG/chunks |
| `core_schemas.py` | 无可信synthetic事务凭据模型 | 仅当M00/DB/Security批准Port合同后才增加受控SyntheticQueryContext DTO；GUC绝不成为LLM可写字段/认证凭据 | 不用模型字段替代真实DB身份 |
| `ownership_registry.json` | 仅对象Owner结构 | 不添加未经版本化的function/read_ports键 | 如需函数Owner机器登记，另行批准Schema版本 |
| `contract_manifest.json` | 无queryable版本/调用点清单 | 登记active/queryable版本、静态不变量、合成测试版本 | production_enabled仍false |

Queryable synthetic分支必须联合检查synthetic DB名称、受限M04/M16角色、tenant、fixture类型、enabled=false、seal、revocation、有效期。GUC值不能证明SET LOCAL来源；可信事务上下文、连接池RESET/DISCARD和session残留负向测试须M00/DB/Security批准。不得把synthetic放行到RAG、canonical chunks、Embedding或legacy projection。

#### 14.10.5 M17-CR-01 / Issue #25：字段、资质、状态机与独立验证消费合同

| 文件 | Before对象/字段 | After补丁对象/字段 | 必须同步 |
|---|---|---|---|
| `core_contracts.sql` | TechReceipt SHA为TEXT无hex CHECK；domain_coverage无非空/枚举CHECK；assertions仅JSONB array检查 | SHA 64位小写hex CHECK；domain_coverage非空/唯一/受控枚举；新增IMMUTABLE JSONB assertions validator并校验mandatory/唯一/PASS-FAIL/blocking_path/NOT_APPLICABLE | 与Python黄金向量一致；历史非法值REVIEW_REQUIRED |
| `core_contracts.sql` | credential action_scope_codes无非空CHECK；Decision Guard未校验credential actor/有效期/revocation/role/domain/action/jurisdiction完整范围 | 补齐非空/唯一约束；Decision Guard锁定credential行并校验actor、有效期、撤回、roles/domain/actions/jurisdiction/COI及required role覆盖 | 撤权与Decision INSERT采用一致锁顺序；M11激活仍做第二次复核 |
| `core_contracts.sql` | work_item_guard未强制ASSIGNED/IN_REVIEW/WAITING_FOR_INFO/PAUSED同时具备actor+credential | SQL Guard与Python状态前置条件一致；缺一即拒绝 | 历史异常状态先扫描，不补造credential |
| `core_schemas.py` | ReviewWorkItem/ProfessionalReviewDecision缺Literal['PASS']；credential/revocation对象缺完整typed mapping | 增加tech_status Literal；credential_attestations、credential_revocations、decision_revocations MODULE_INTERNAL typed models；补domain/action唯一与非空、资质生命周期/COI校验 | 不把内部资质模型暴露成可由业务Agent自由创建的公共合同 |
| `core_schemas.py` / `deep_patch_reference.py` | SQL已有m17_required_review_roles，缺同输入Python纯函数黄金向量 | 增加Python纯函数reference，SQL/Python输出逐项一致 | 函数只做路由，不替代资质验证或签核 |
| `core_contracts.schema.json` | 缺Literal/约束更新 | 由Python源生成 | 不手工维护 |
| `ownership_registry.json` | M17业务对象已有Owner登记 | 复核typed model与对象归属；本轮不加read_ports/write_ports键 | Judge/Eval物理隔离不由Registry声明代替 |
| `contract_manifest.json` | credential/revocation内部模型未完整登记 | 登记MODULE_INTERNAL模型与M17-CR-01状态 | 不虚构Judge Runner/ACL已实现 |

M17只批准消费端合同；M01 Guard、M03 MemoryView、M04 Runtime/Checkpoint/Attempt、M05 Receipt、M16 HistoricalRelease、M11 Activation Port必须由各自源Owner提供。Judge SUT READ ONLY、Eval APPEND ONLY真实身份与Oracle隔离仍受DB/Security和Issue #11阻断。

#### 14.10.6 迁移顺序、回滚和执行门禁

1. 先扫描历史数据：source_context_kind未知、重复/冲突来源、旧HIGH计数、旧M04裸路径数组、M16旧PathResult/Hash、M17非法SHA/空domain/旧assertions、缺失/过期credential及异常WorkItem状态。扫描只读，不修复、不升级历史状态。
2. 按CR分别生成目标SQL/Python/Schema/Registry/Manifest补丁；每个CR独立提交，禁止把#18/#19/#20/#25合成无边界大补丁。
3. 每个CR先完成Python正负向单元测试与Schema生成；随后PG16完整DDL编译；再执行SQL约束、RLS、并发、撤权、回滚和跨层黄金向量。
4. 任一外部Owner决议缺失时，只能完成不触碰其责任域的静态准备；不得改写跨Owner表、角色、函数、Port或事务边界。
5. 回滚以cleanup Blob SHA为精确恢复点；新增append-only事实/回执不删除、不重写；新路径失败时关闭新HIGH/新queryable，保留旧历史只读且标记LEGACY_UNVERIFIED。
6. 目标Blob SHA、migration SHA、测试日志Hash、PG16版本/数据库名/角色/SQLSTATE、并发结果及回滚证据必须在执行后回填；不得预填PASS。

**当前运行环境核验：** 当前执行容器无`psql`、`postgres`、`pg_ctl`、Docker或Podman二进制/服务；PR最新GitHub Actions Job亦未分配Runner（runner_id=0/null、steps为空、日志404）。因此本轮不能声称PG16真实验收或CI通过。PG16状态继续NOT_RUN，直至提供可运行的独立PG16实例或恢复真实Runner。

**本节最终状态：** 四项CR范围内技术决议已记录；精确Patch Plan已列出；跨Owner签核仍PENDING；SingleSource目标Blob未生成；没有执行权威源修改或数据库迁移。


### 14.11 五项跨模块合同决议同步（2026-11-14）

本节与PR #16现有M03/M04统一架构规格第14节对齐。PR #16记录五项完整业务边界；本节只记录PR #21需要消费的字段映射和工程影响，不重复建立第二套合同。PR #16仍为Draft候选，详见 [PR #16](https://github.com/olala95/allgongnengyixue/pull/16)。

**状态：TECHNICAL_DECISION_PROPOSED / CR_PENDING / NO_SINGLE_SOURCE_CHANGE / PG16_NOT_RUN。** 本节不是跨Owner签核，也不扩张2026-11-06临时单人Owner授权范围；M01/M03/M05/M00/DB/Security/Privacy/QA仍按各自职责审批。

| 决议 | 唯一Owner/边界 | PR #21字段与工程影响 | 当前基线缺口 |
|---|---|---|---|
| M03/M02对象权属 | M02唯一持有健康事实及健康决策偏好；M03只持有经确认、获授权的非临床沟通/交互/服务/生活方式/口味偏好，并构建可重建MemoryView | 候选m03_semantic_memory_items版本对象；MemoryView仍保留M02 FactVersion引用和source_version_vector；不建立MemoryRelation权威表 | cleanup没有M03非临床语义源对象；ownership_registry需待CR补登记 |
| M04业务意图身份 | M04拥有BusinessIntent；M11仍拥有正式GoalVersion | 候选m04_business_intents；m04_tasks增加intent_id/intent_version及tenant/subject复合FK；task_id、turn_id、intent_id各自独立 | 当前m04_tasks没有intent_id；没有m04_business_intents |
| M05外部操作键/Receipt | M05唯一拥有外部操作身份、provider幂等键、ExecutionReceipt、UNKNOWN和ReconciliationReceipt | m05_external_operations + 单一追加式m05_receipts；M04本地UNIQUE(tenant,task,operation_slot_ref,idempotency_key)，不把turn_id纳入逻辑幂等键；M05外部UNIQUE(tenant,provider_account,operation_code,operation_scope_hash,idempotency_key)；同Key异Hash拒绝 | cleanup没有M05权威Operation/Receipt表；m04_tool_invocations.idempotency_key无UNIQUE |
| M01执行/只读对账授权 | M01分别签发ExecutionAuthorization与operation-bound ReconciliationReadAuthorization | TOOL_EXECUTE/EXTERNAL_SIDE_EFFECT_EXECUTE与EXTERNAL_OPERATION_RECONCILIATION_READ必须分离；只读对账不能调用执行端点；撤权后无独立政策依据则RECONCILIATION_BLOCKED | 当前Consent scope/Guard没有完整operation-bound只读对账合同；直接UPDATE Consent的权限边界仍需收紧 |
| M00事件失效/恢复 | M00拥有EventIdentity/Outbox/Inbox/投递/DLQ/Lease/Fencing；M04拥有Task/Checkpoint；M03拥有投影失效；M05拥有外部副作用对账 | 源Owner事务+Outbox；Inbox按(tenant,consumer,event_id)幂等；M03按source_version_vector回源；M04重新评估依赖；M00只恢复投递/租约 | 当前生产事件目录/订阅、事件不可变保护、Inbox/TaskWakeup/WorkAvailable原子恢复仍需Owner CR与真实验收 |

#### 14.11.1 M04-C02幂等缺口的最终分层

当前SQL的两组UNIQUE分别约束同一turn内的工具参数身份和节点调用次数；它们均不等于稳定的业务动作幂等键。尤其不能把turn_id当作逻辑幂等边界，否则同一业务意图跨turn恢复会绕过本地去重。

After候选分两层：

1. M04本地Invocation：增加operation_slot_ref，并建立UNIQUE(tenant_id, task_id, operation_slot_ref, idempotency_key)。turn_id只记录调用来源，不进入逻辑幂等唯一键；同一key同一request hash返回既有Invocation，同一key不同request hash拒绝。
2. M05外部Operation：UNIQUE(tenant_id, provider_account_ref, operation_code, operation_scope_hash, idempotency_key)，跨Task/Turn维持同一外部操作身份。

建议保留UNIQUE(tenant_id,task_id,turn_id,node_ref,node_call_number)作为节点调用次数约束；现有UNIQUE(tenant_id,task_id,turn_id,tool_name,tool_version,canonical_args_hash)应由M04 Owner审查后替换为operation_slot幂等约束，不能继续把参数Hash唯一误认为幂等键唯一。canonical_args_hash仍保留为内容完整性字段；M05另算provider规范化request_hash。

provider_operation_id及provider_idempotency_key必须在provider/account范围内防止重复绑定。UNKNOWN只能走M05只读对账；不能由M04 Invocation或M00 Inbox Receipt代替M05 Receipt。

#### 14.11.2 M04 Task与BusinessIntent字段映射

| 对象 | Before | After候选 | Owner |
|---|---|---|---|
| BusinessIntent | 当前无独立持久化对象 | intent_id、intent_version、intent_kind、normalized_intent、intent_hash、origin_turn_id、source_message_ref、purpose、authorization_epoch、intent_state、supersedes_ref | M04 |
| m04_tasks | task_id、task_version、turn_id及runtime字段 | 增加intent_id、intent_version；通过tenant/subject/intent/version复合FK引用BusinessIntent | M04 |
| GoalVersion | M11正式目标版本 | 不改变；M04仅保存任务级GoalContract和GoalVersion引用 | M11 |

#### 14.11.3 Receipt与M01授权合同

- M05只建立一套外部Operation/Receipt权威账本；ExecutionReceipt与ReconciliationReceipt使用同一m05_receipts追加表，以receipt_kind区分。
- M04 m04_tool_invocations.receipt_ref是引用，不复制Receipt正文；M00 m00_inbox.receipt_ref是消费确认，不代表外部操作成功。
- M01执行授权必须绑定task/intent/operation/action/epoch；只读对账授权必须绑定既有operation_ref、provider和状态查询白名单。
- 撤权后执行授权立即失效；只读对账仅在M01明确政策授权下继续，否则保持UNKNOWN并进入RECONCILIATION_BLOCKED。
- M01 Consent撤销必须通过受控事务同时更新Consent版本、authorization_epoch、CancellationSignal和Outbox；应用角色不得绕过撤销命令直接修改状态。

#### 14.11.4 M00失效与恢复合同

1. 源Owner业务变更和Outbox同事务；源事务失败则两者整体回滚。
2. Publisher失败重投原event_id；不生成新事件冒充旧事件。
3. Inbox以(tenant,consumer,event_id)唯一；同Hash重复为no-op，异Hash为完整性冲突并隔离。
4. Inbox Receipt、M04 TaskWakeup、WorkAvailable Outbox必须在批准的同一事务边界提交；失败整体回滚。
5. M03事件只标记投影STALE；读取时必须核验source_version_vector，即使事件漏投也不能返回旧值作为当前值。
6. M04事件只触发依赖重评估；必须重新读取Owner版本、M01 Guard和M08规则。
7. M00负责Worker Lease/Fencing；M04负责Checkpoint CAS；M05负责外部UNKNOWN；三者不得合并成一张共享状态表。
8. DLQ修复后按授权重放原event_id；外部副作用UNKNOWN不得由M00重投事件直接触发重发。

#### 14.11.5 PR #21变更准入

本节仅形成字段/Owner/约束候选。不得直接修改cleanup SingleSource。后续必须按独立CR分别完成：

- M03/M02：非临床偏好与健康相关偏好的分类、M03最小对象和M02 HFG映射。
- M04：BusinessIntent对象、版本规则、Task复合FK及本地Invocation唯一约束。
- M05/M04/M00：外部Operation唯一键、Receipt唯一性、UNKNOWN与ReconciliationReceipt。
- M01/M05：执行/只读对账授权、撤权后政策及Consent写入权限。
- M00/M04/M03/M05：事件投递、投影失效、TaskWakeup、Checkpoint、Lease/Fencing和外部副作用恢复边界。

所有正向、负向、并发、RLS、撤权和回滚测试当前均NOT_RUN。PR #21不得把候选合同、静态检查或PR #16文档内容记为PG16/权限验收PASS。


#### 14.12 基于cleanup唯一基线的逐字段Before/After Patch Plan（2026-11-14）

本节是五项合同进入SingleSource修改前的工程变更计划。**只形成字段、对象、约束和权限的候选Patch Plan；本节不修改cleanup分支SQL/Python/Schema/Registry/Manifest，不构成CR批准，不代表PG16验收。**

##### 14.12.0 基线与证据

唯一基线为PR #17所用分支 cleanup/20261105-singlesource-physical-consolidation，核对时分支HEAD为8e683124f89e0360d65a73b2d3424db863117880。PR #16和PR #21分支中的以下权威文件Blob SHA与该cleanup分支一致，未发现基线漂移：

| SingleSource文件 | cleanup Blob SHA | 核对结果 |
|---|---|---|
| core_contracts.sql | 9780e05fb799fe2633c1335a1864c13984c9d669 | MATCH |
| core_schemas.py | 476dbdf8fbb4c967eb50750eeb5a0d6594300052 | MATCH |
| ownership_registry.json | fa192869c6358d1cf28e81db3a54b6f4dbd9c4e7 | MATCH |
| m03_projection_field_map.json | 5d8920494bbe69e496758de35b3744a78cf6c3fb | MATCH |
| contract_manifest.json | 35bc3c5645f771d68e813037d102cc3c54d28f32 | MATCH |

当前manifest仍为1.4.0-candidate.2 / PROPOSED_NOT_APPROVED；SQL只用于新建合成fm_v14数据库。PR #17仍是Draft，故本计划不把候选SQL描述成生产基线或已批准合同。

**Issue #26 / PR #28状态核对：** cleanup Before仍包含Outbox误置的12项M02 CHECK；该最小删除已在PR #28分支 fix/issue-26-outbox-check-minimal-v2 的HEAD a829fe4f1bd869199e87bb3a714c15774f4c6e7e实现，PR #28仍为Draft/open、base为上述cleanup HEAD、未合并。PR #28 SQL Blob为cee746fff9d5e865d9b90f0fcb5f8ebcaf36b633，静态核对Outbox已无M02字段引用、保留8项Outbox CHECK，M02原有约束仍存在；Manifest SQL SHA为d62475198552c29daa520e2918d99f190b1104d13dc814794df5b33253e40523。PR #28的PG16真实DDL/权限/并发验收仍NOT_RUN。后续M00 CR-E必须以PR #28修复后的内容为前置（stack到PR #28或待其集成后再分支），不得在cleanup旧Before上重复实现或意外重新引入12项误CHECK。

##### 14.12.1 M03/M02对象权属与偏好分流

**Before（已核实）：**

- m02_health_facts.fact_type已经包含PREFERENCE，且受M02 HFG决策、事实版本和生命周期合同管理；当前没有独立的M02 Preference表。
- M03 ownership_registry仅登记m03_person_profile_base、m03_current_trend_points，二者均为READ_PROJECTION_NO_SECOND_AUTHORITY，没有M03权威记忆写入对象。
- m03_projection_field_map.json仍把“M03 communication preferences dictionary”列为unresolved_fields。
- core_schemas.py的M03ProjectedField.source_owner目前仅允许M01/M02/M11；不存在M03SemanticMemoryItem模型。
- contract_manifest的M03 authority仍为READ_PROJECTION_ONLY；SQL中也没有fm_v14_m03角色。

**After（候选）：**

1. M02不新增第二张偏好表。健康决策偏好使用既有m02_health_facts，fact_type=PREFERENCE，并由HFG写入、版本和冲突治理。Python/Schema须增加PREFERENCE专属payload校验，明确preference_domain=HEALTH_DECISION或HEALTH_CONSTRAINT；过敏、症状、不耐受、诊断、用药及医生明确限制仍按各自事实类型保存，不能为了方便全部改写成PREFERENCE。
2. M03只新增一个范围受限的非临床语义偏好源对象候选m03_semantic_memory_items，仍位于同一fm_v14数据库/Schema；首批白名单限于沟通方式、交互方式、界面/通知偏好、非临床服务偏好及明确非医疗原因的生活方式/口味偏好。任何过敏、不耐受、症状、诊断、药物、治疗禁忌或医疗限制均拒绝写入M03。
3. m03_semantic_memory_items候选字段：tenant_id、subject_person_id、memory_item_id、item_version、memory_code、structured_value、source_message_ref、source_span_ref、confirmation_ref、purpose、consent_ref、consent_version、authorization_epoch、valid_from、valid_until、lifecycle_state、supersedes_ref、content_hash、recorded_at。只保存最小结构化值和来源引用，不保存整段聊天正文。
4. 每个memory_item版本追加写入；更正、替代、撤回均新增版本，不原地覆盖。表需FORCE RLS、主体隔离、M03独占INSERT、M01显式MEMORY_READ/MEMORY_WRITE授权和append-only保护。不得建立m03_memory_relations表。
5. m03_projection_field_map不把M03源对象伪装成M03PersonProfileProjection字段；将原unresolved项从unresolved_fields移除，并新增non_projection_sources登记{object_name:m03_semantic_memory_items, owner:M03, read_port:M03SemanticMemoryReadPort, projection_included:false}。M03ProjectedField.source_owner仍只表示档案投影真实来源，不因新增记忆对象而把M03加入健康事实字段来源。
6. ownership_registry新增m03_semantic_memory_items，Owner=M03，formal_slice=M03_SEMANTIC_MEMORY，authoritative_write_owner=M03/SEMANTIC_MEMORY，approval_status=NOT_APPROVED；manifest新增M03SemanticMemoryItem并把M03 authority候选改为READ_PROJECTION_PLUS_LIMITED_NONCLINICAL_SEMANTIC_MEMORY，仍保持S1_NOT_APPROVED。

##### 14.12.2 M04业务意图身份持久化

**Before（已核实）：**

- m04_tasks只有task_id、task_version、turn_id、runtime_state、authorization_epoch、checkpoint_ref/hash，没有intent_id或intent_version。
- core_schemas.py的PublicIntent仅代表PUBLIC_T0的GREETING/GENERAL_EDUCATION；RouterInput.intent是路由分类枚举。二者都不是可跨turn恢复的业务意图身份。
- 当前Python模型和manifest均没有M04BusinessIntent。

**After（候选）：**

1. 新增m04_business_intents版本表，字段至少包括tenant_id、subject_person_id、intent_id、intent_version、intent_kind、normalized_intent、intent_hash、origin_turn_id、source_message_ref、purpose、authorization_epoch、intent_state、supersedes_ref、recorded_at。
2. 主键(tenant_id,intent_id,intent_version)，另建包含subject_person_id的复合UNIQUE供外键引用；版本追加式、不可原地覆盖。新业务请求产生新intent_id；同一业务请求实质变化产生新intent_version。
3. m04_tasks增加intent_id、intent_version及复合FK(tenant_id,subject_person_id,intent_id,intent_version)。一个intent可关联多个task；task_id是执行实例身份，turn_id是对话轮次身份，均不得替代intent_id。
4. normalized_intent仅保留路由、规划、恢复必需的规范化字段；原始聊天内容留在消息源，M04仅持有source_message_ref及Hash。M04任务级GoalContract不取代M11正式GoalVersion/HealthPlanVersion。
5. core_schemas.py新增冻结的M04BusinessIntent模型和TaskIntentRef；manifest.models、ownership_registry增加M04唯一Owner登记。M03只读经授权的最小摘要。

##### 14.12.3 M05外部操作键与Receipt唯一性

**Before（已核实）：**

- cleanup SQL没有M05角色、m05_external_operations或m05_receipts表；ownership_registry也没有M05 Operation/Receipt对象。
- m04_tool_invocations有idempotency_key列，但没有针对该列的UNIQUE；当前两组UNIQUE分别是(tenant,task,turn,tool_name,tool_version,canonical_args_hash)和(tenant,task,turn,node_ref,node_call_number)。
- m04_tool_invocations当前只有receipt_ref，缺少M05 Receipt外键、receipt hash和独立对账Receipt引用。

**After（候选）：**

1. M05新增m05_external_operations，唯一键为(tenant_id,provider_account_ref,operation_code,operation_scope_hash,idempotency_key)。operation_scope_hash绑定subject、purpose、business_intent_ref、operation_slot_ref、provider/account、operation_code和目标资源；request_hash独立绑定规范化出站请求。
2. M05固定provider可用的external_idempotency_key，并建立provider/account范围唯一约束；非空provider_operation_id也必须在同provider/account范围唯一。provider不支持幂等且不能查询时，不得声称Exactly-once。
3. M05新增单一追加式m05_receipts，receipt_kind区分EXECUTION/RECONCILIATION；唯一键至少为(tenant_id,operation_id,receipt_kind,receipt_sequence)。可用provider_receipt_ref另加provider/account范围唯一约束。ReconciliationReceipt引用原operation及所核对的ExecutionReceipt，不覆盖原回执。
4. M04本地Invocation新增operation_slot_ref，建立UNIQUE(tenant_id,task_id,operation_slot_ref,idempotency_key)；turn_id不进入逻辑幂等键。保留node_call_number唯一约束；现有canonical_args_hash唯一约束需经M04 Owner确认后替换，不能把参数Hash唯一误当作idempotency_key唯一。
5. M04只保留m05_operation_ref、m05_execution_receipt_ref、m05_reconciliation_receipt_ref、receipt_payload_sha256和reconciliation_outcome等引用/校验字段，不复制Receipt正文。按M04现有规格另行决定m04_tool_invocation_attempts与m04_tool_invocation_events的最小落库范围；Attempt账本属于M04，外部Receipt仍只属于M05。
6. 同Key同request_hash返回原Operation/Receipt；同Key异request_hash拒绝并记录IDEMPOTENCY_CONFLICT。UNKNOWN必须先通过M01只读授权向M05对账；只有M05证明CONFIRMED_NOT_EXECUTED且M04重新核验授权、安全规则和预算后，才允许在同一逻辑Invocation下增加Attempt。

##### 14.12.4 M01执行授权与只读对账授权分离

**Before（已核实）：**

- m01_consents已有consent_scope、consent_version、status、purpose和有效期；m01_authorization_barriers已有authorization_epoch。
- has_scope(t,s,required_scope)只做通用scope布尔检查，没有operation_ref/provider/query_profile绑定。
- core_schemas.py没有ExecutionAuthorization或ReconciliationReadAuthorization模型。
- SQL给fm_v14_m01对m01_consents及m01_authorization_barriers直接INSERT/UPDATE；虽然已有revoke_consent()事务函数，应用角色仍可绕过该函数直接UPDATE。

**After（候选）：**

1. Consent继续作为长期授权授予源；M01分别提供authorize_execution和authorize_reconciliation_read两个不可互换Port，并返回两种不同冻结DTO。
2. ExecutionAuthorization绑定tenant、subject、actor、purpose、consent_id/version、authorization_epoch、policy/eligibility版本、task_id、intent_id/version、invocation_id、operation_slot_ref、action_code、request_hash和短有效期；scope为具体执行动作，不能用于对账。
3. ReconciliationReadAuthorization必须绑定既有operation_ref、provider/account、READ_STATUS查询类型、最小allowed_fields、purpose、当前consent/version、authorization_epoch和短有效期；只允许查询状态，不允许创建、重发、修改、取消或退款。
4. M05每次执行和每次对账分别向M01申请对应类型授权；不接受把TASK_RUN或TOOL_EXECUTE降级解释成只读对账。撤权后没有独立当前政策依据时，M05进入RECONCILIATION_BLOCKED并保持UNKNOWN。
5. Python/Schema新增两种不同DTO；M05只保存授权decision_ref/hash供审计，不复制Consent或建立第二授权库。M01授权决定可通过M00 AuditPort记录最小审计引用。
6. 撤销fm_v14_m01对m01_consents、m01_authorization_barriers的直接UPDATE权；Consent/epoch变更只能通过受控M01事务函数。revoke_consent须改为受限SECURITY DEFINER函数，固定search_path、严格校验调用上下文，并仅授予M01 EXECUTE；其他Consent状态迁移也走同类受控函数。Consent当前状态仍在m01_consents，consent_version递增；CancellationSignal与Outbox事件同事务追加。

##### 14.12.5 M00事件失效与恢复边界

**Before（已核实）：**

- m00_event_identity、m00_outbox、m00_inbox已存在；event_identity有append_only触发器。
- cleanup基线m00_outbox曾混入metric_code、fact_type、lab_ref_low等仅属于m02_health_facts的12项CHECK，引用Outbox不存在字段，构成完整DDL的P0候选阻断；该12项删除已由PR #28独立实现但尚未合并。后续CR-E应以PR #28修复后的Outbox为After起点，不重复删除。
- m00_inbox唯一键(tenant_id,consumer,event_id)已存在，但FK只绑定(tenant_id,event_id)，没有强制inbox.payload_hash等于event_identity.payload_hash。
- fm_v14_m00当前对m00_outbox和m00_inbox均有全列UPDATE权；outbox缺少事件正文不可变保护，inbox缺少append-only保护。
- 当前outbox只有delivery_state，尚无完整重试时间/尝试次数/错误码/租约字段；SingleSource没有M04 TaskWakeup或M00 Worker Lease/Fencing持久化对象。

**After（候选）：**

1. 继承PR #28对m00_outbox误复制的12项健康事实CHECK的最小删除结果；确认m02_health_facts原12项约束完整保留。CR-E不得重复修改该12项删除，只处理下列尚未完成的事件完整性与恢复合同。
2. event_identity增加可供复合FK引用的(tenant_id,event_id,payload_hash)唯一键；m00_inbox改用同三字段FK，确保同event_id异payload_hash直接拒绝。相同event_id/相同hash重复消费为no-op；异hash进入完整性隔离。
3. m00_event_identity和m00_inbox均append-only；m00_outbox事件Envelope字段不可变，只允许M00通过受控函数更新delivery_state、attempt_count、next_attempt_at、last_error_code、lease_token/lease_until、delivered_at等投递元数据。撤销M00对Inbox的UPDATE权；Outbox仅授予投递字段级UPDATE。
4. 重试状态为PENDING→IN_FLIGHT→DELIVERED；失败按有界退避进入RETRY_WAIT；超过策略进入DEAD_LETTER。修复后沿用原event_id和payload_hash重放，不创建新业务事件。
5. 源Owner业务变更与Outbox写入同事务；Inbox Receipt、M04 TaskWakeup和WorkAvailable Outbox在批准的同一事务边界提交，任一步失败整体回滚。TaskWakeup由M04拥有，候选字段为tenant_id、wakeup_id、task_id、event_id、source_owner、source_version_ref、reason_code、created_at、wakeup_state，并按(tenant_id,task_id,event_id)幂等；它是任务唤醒记录，不是第二事件队列。M00只负责可靠传递。
6. M03收到来源事件只标记投影STALE，读取时核验source_version_vector并从Owner ReadPort重建；M04收到事件只标记依赖待重评估，恢复时重读M02/M08/M11/M16/M17版本和M01授权；M05处理外部UNKNOWN；M01撤权与M08红旗通过同步Guard立即生效，不等待事件。
7. M04拥有Task/Checkpoint；现有m04_tasks.checkpoint_ref/hash只是Checkpoint引用，不表示M00拥有Checkpoint正文。M00拥有事件投递和DEV05 Worker Lease/Fencing基础设施。m00_worker_leases候选至少包含tenant_id、worker_pool_ref、partition_key、worker_ref、lease_epoch/fencing_token、lease_expires_at、heartbeat_at和current_task_ref；领取/续租通过CAS推进单调fencing_token，M04 Checkpoint提交必须携带当前token并校验版本。过期Worker或旧token不得覆盖新Checkpoint。DEV05只形成合同，不启动Runner或在线Worker验收。

##### 14.12.6 文件级Before/After与CR拆分

| 文件 | Before | After候选 | 审批/顺序 |
|---|---|---|---|
| core_contracts.sql | 缺M03/M04/M05对象；M01授权宽；cleanup Outbox Before有误CHECK | 五项新增对象/约束/权限；继承PR #28 Outbox最小修复，不重复删除12项CHECK | 按五个独立CR，不一次性大补丁 |
| core_schemas.py | 无M03SemanticMemoryItem、M04BusinessIntent、M05Operation/Receipt、M01两类Authorization、M00事件/回执DTO | 增加冻结模型与跨字段校验 | Python源先于Schema |
| core_contracts.schema.json | 由现有Python生成 | 只运行generate_contracts.py生成，不手工编辑 | Python/SQL映射审查后生成 |
| ownership_registry.json | 无M03语义源对象、M04Intent、M05账本Owner | 登记M03/M04/M05唯一写入者；保持M02/M04/M00/M01既有Owner不漂移 | Owner签核后 |
| m03_projection_field_map.json | communication preferences dictionary未决 | 明确转为独立M03SemanticMemoryReadPort，不伪装成档案字段 | M03/M02/M01确认后 |
| contract_manifest.json | 无新增模型/表 | 同步models、module_additions、SQL/Python/Schema bytes与SHA | 所有源文件完成后最后更新 |

CR依赖顺序：CR-A M03/M02偏好分类和对象Owner → CR-B M04 BusinessIntent及Task FK → CR-C M05 Operation/Receipt身份与M04 Invocation幂等模型 → CR-D M01执行/只读授权并绑定CR-C的operation_ref → CR-E M00 Outbox/Inbox/TaskWakeup/恢复边界。M05外部执行/对账适配器只能在CR-D授权Port签核后实施。Issue #26的M00 Outbox 12项误CHECK最小删除已由PR #28单独实现，保持独立验收；CR-E只处理剩余事件完整性/恢复边界，并以PR #28修复后的SQL为前置。

##### 14.12.7 验收矩阵与当前状态

| 范围 | 必须PASS的正向/负向/并发断言 | 当前状态 |
|---|---|---|
| M03/M02 | PREFERENCE按健康/非临床分流；M03拒绝临床事实；未确认/未授权不得跨任务保存；撤回后旧版本不再当前 | NOT_RUN |
| M04 Intent | 一Intent多Task；意图版本追加；跨tenant/subject FK拒绝；turn_id变化不产生新intent身份 | NOT_RUN |
| M05 | 同Key同Hash复用；同Key异Hash拒绝；并发仅一Operation；provider ID/Receipt唯一；UNKNOWN先对账 | NOT_RUN |
| M01 | 执行授权与只读授权分别通过；对账授权调用执行端点DENY；执行授权不能读取任意状态；旧Epoch拒绝 | NOT_RUN |
| M00 | Outbox DDL可创建；Inbox hash匹配；异hash隔离；Inbox append-only；Outbox正文不可变；事务失败整体回滚；DLQ原event_id重放 | NOT_RUN |

所有测试仅使用合成用户、合成健康档案和Mock Provider。先做Python/schema/registry静态一致性，再在隔离PG16验证DDL、RLS、事务和并发。当前不启动GitHub Actions Runner、不连接生产数据库、不使用真实外部副作用。任何一项未取得Owner/CR批准时，SingleSource保持不变；所有PG16、并发、真实Port和Worker测试继续标记NOT_RUN。
