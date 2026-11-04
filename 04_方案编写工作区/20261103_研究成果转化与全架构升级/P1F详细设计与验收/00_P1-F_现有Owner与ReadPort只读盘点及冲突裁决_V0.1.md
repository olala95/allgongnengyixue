# P1-F｜现有Owner、ReadPort与SingleSource只读盘点及冲突裁决

**版本：V0.1-CANDIDATE｜日期：2026-11-04｜分支：research/full-agent-technology-transfer-v1**  
**基线HEAD：8d8436c0205407d76eda1216c6c860e08c611f84**  
**状态：READ_ONLY_AUDIT_COMPLETE / STATIC_CI_PASS / OWNER_DECISIONS_OPEN / NOT_APPROVED / PG16_NOT_RUN / M17_NOT_RUN**

## 1. 本文件的结论

这次不是重新发明个人RAG，而是将当前仓库中已经存在的模型、字段、Owner和审批状态逐项核对。核对结果说明：

1. M02已经有个人健康事实及来源/版本合同，精确事实读取应走M02。
2. M03已经有档案/趋势的只读投影DTO和字段映射，但投影对象在Ownership Registry中存在M02 FACT05与M03投影表之间的命名/归属歧义，不能直接视为Owner已统一。
3. M16已经有共享医学知识检索DTO和通路查询DTO，但唯一检索扩展ADR未批准、execution_allowed=false。
4. M01 AUTH03兼容基线为BLOCKED_BASELINE，明确在审批前DENY_ALL_SENSITIVE_HEALTH_ACCESS。
5. 原始对话消息、上传报告全文、OCR原文/片段的权威存储和读取Owner，在当前Ownership Registry中未找到明确登记。不能从M02 source_ref、M00审计日志或M04任务日志推断其Owner。
6. M03投影缺失原因枚举与M02事实缺失原因枚举不一致；不得把DECLINED/NOT_ASKED/NOT_APPLICABLE静默改写为UNKNOWN。
7. M16PathQuery当前Schema使用release_ref，而M16RetrievalRequest分别使用knowledge_release_ref和graph_release_ref；不得把前者自行改写成不存在的graph_release_ref字段。

因此，P1-F可完成结构化事实、只读投影、共享医学知识的合同映射与合成测试设计；但个人叙述正向检索、AUTH03授权读取、M16实际索引查询和PG16业务集成，必须保持阻断，直到相应Owner/CR/环境门禁真实完成。

## 2. 审查文件与基线

| 文件 | 本次核对用途 | 当前状态 |
|---|---|---|
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/ownership_registry.json` | 对象Owner、写入Owner、投影Writer、读取Owner | PROPOSED_NOT_APPROVED |
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/contract_manifest.json` | 合同模型及CR状态 | PROPOSED_NOT_APPROVED |
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/core_schemas.py` | TrustedContext、FactVersion、M03/M16 DTO字段 | 候选Schema |
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/m03_projection_field_map.json` | M03来源字段映射及未决字段 | CR-032/033 OPEN_NOT_APPROVED |
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/consent_compatibility_decision.json` | AUTH03兼容门禁 | BLOCKED_BASELINE |
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/m16_retrieval_owner_decision.json` | M16检索扩展唯一入口 | PROPOSED_NOT_APPROVED |
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/m04_cr06_decision.json` | M04运行时持久化边界 | PROPOSED_NOT_APPROVED |
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/eval_design_registry.json` | M17既有断言、场景、门禁 | S1_NOT_APPROVED / NOT_IMPLEMENTED |
| `90_来源资料包/Agent项目_当前工作资料包_20261031/04_M04_动态决策运行时/M04_合成用户仿真用例_V0.1.json` | M04-SIM-001至036源用例 | SYNTHETIC_ONLY / NOT_RUN |

## 3. 逐模块实际合同核对

### 3.1 M01：可信上下文与授权

现有 `TrustedContext` 候选字段包括：

- tenant_id、subject_ref、subject_person_id；
- identity；
- purpose；
- consent_ref、consent_version；
- authorization_epoch；
- policy_release_ref、eligibility_ref；
- resource_version、allowed_scopes；
- guard_receipt_ref、expires_at。

这些字段只能来自受信服务端身份/授权流程，不得由客户端或LLM补造。

当前 `consent_compatibility_decision.json` 的事实状态：
- status = BLOCKED_BASELINE；
- executable_create_allowed = false；
- selected_migration_route = null；
- security_behavior_until_approval = DENY_ALL_SENSITIVE_HEALTH_ACCESS；
- 不允许创建m01_consents/m01_subject_grants，不允许建立Consent FK或撤权函数；
- 兼容CR尚未创建，CR编号需要M01 AUTH03 Owner与M00迁移Owner分配；
- M01 AUTH03、M00 migration、AUTH04、M02/M04/M05 ConsumerGuard Owners均须进入审批。

**P1-F决定：** 目前任何个人健康读取正向集成测试均不能声称AUTH03已通过。静态/Mock测试只能验证合同形状或拒绝路径；实际授权ALLOW路径必须等待兼容CR、Owner签核和PG16正负向证据。

### 3.2 M02：健康事实与来源回取

现有 `FactVersion` 候选Schema含：
- tenant_id、subject_person_id、fact_id、fact_version_id、version_no；
- fact_type、metric_code；
- source_ref、source_context_ref、source_tier、source_origin；
- ingestion_method、source_check_state；
- asserted_by_actor_ref、recorded_by_actor_ref、submitted_by_actor_ref；
- effective_time/effective_date/effective_time_precision/effective_period；
- recorded_time、valid_from/valid_until、ttl_policy_ref；
- raw_value/raw_unit、normalized_value/normalized_unit、unit_dictionary_version；
- missing_reason、hfg_decision_ref、payload_schema_ref；
- panel_group_ref、assay_method_code等上下文。

M02 V1.2明确：
- M02 FACT01拥有事实主记录及不可变版本；
- FACT02负责提案/HFG接受决定；
- FACT04负责冲突更正治理；
- 精确事实读取按subject_ref、purpose、fact_type范围、时间窗、版本选择和字段白名单；
- 事实不存在与无权限的对外响应必须泛化；
- M02 FACT05快照切片未批准前只使用引用合同，不创建第二档案或未决PersonStateSnapshot表。

**边界：** source_ref/source_context_ref提供来源定位引用，不自动等于报告原文全文、OCR全文或原始对话存储。当前不能从这两个字段推导出一个可全文检索的个人文档仓库。

### 3.3 M03：投影、趋势与字段冲突

现有 `core_schemas.py` 已定义：
- M03ProjectedField；
- M03PersonProfileProjection；
- M03TrendPoint；
- M03TrendRequest；
- M03TrendSummary。

关键字段：
- M03PersonProfileProjection：projection_ref、mapping_release_ref、tenant_id、subject_ref、purpose、authorization_epoch、guard_receipt_ref、as_of、known_at、expires_at、source_version_vector、fields、rebuildable=true、writable=false。
- M03ProjectedField：field_code、source_owner（M01/M02/M11）、source_field_path、source_ref、source_version_ref、fact_version_refs、value、reference_values、unit、purpose、freshness、missing_reason、transform_code。
- M03TrendRequest：subject_ref、purpose、metric_code、effective_from、effective_until、known_at、as_of、mode、max_points、m02_read_receipt_ref。
- M03TrendSummary：source_fact_version_refs、points、status（DESCRIPTIVE_ONLY/INSUFFICIENT/NOT_COMPARABLE/TRUNCATED）、direction_code、change_rate_decimal、causal_inference=false、action_authorization=false。

**发现的归属歧义：**

Ownership Registry同时存在：
- `PersonProfileProjection`：module_owner=M02、formal_slice=FACT05、projection_writer=M02/FACT05 candidate；
- `FactSnapshot` 与 `FactSnapshotItem`：M02 FACT05 candidate；
- `m03_person_profile_base` 与 `m03_current_trend_points`：module_owner=M03、projection_writer=REBUILD_FROM_OWNER_READ_PORTS、normative_status=READ_PROJECTION_NO_SECOND_AUTHORITY；
- `PersonStateSnapshot`：module_owner=null、normative_status=OWNER_DECISION。

M03规格将PersonProfileProjection描述为M03可重建读模型；但Registry又将同名逻辑对象登记到M02/FACT05。现有文件不足以证明这是两个不同对象还是一个命名冲突。

**P1-F处理：** 将M02 FACT05的FactSnapshot/FactSnapshotItem与M03的M03PersonProfileProjection/m03_person_profile_base作为不同候选合同分别引用；不把PersonProfileProjection同名项直接改Owner；由M02/M03/M00 Owner裁决逻辑对象命名、物理表、Port和读写边界。PersonStateSnapshot继续未决，不得创建或使用。

**发现的缺失原因枚举不一致：**
- M02 FactVersion missing_reason包括UNKNOWN、DECLINED、NOT_ASKED、NOT_PROVIDED、NOT_APPLICABLE、UNSUPPORTED_UNIT、UNRESOLVED_VALUE。
- M03ProjectedField missing_reason仅包括UNKNOWN、NOT_PROVIDED、NOT_AUTHORIZED、SOURCE_UNAVAILABLE、CONFLICT_PENDING。

因此，M03不能无损表达M02全部缺失语义。不能将DECLINED、NOT_ASKED、NOT_APPLICABLE、UNSUPPORTED_UNIT或UNRESOLVED_VALUE映射成UNKNOWN。M03 Owner必须决定：扩展投影枚举并走CR，或将原始缺失语义仅保留在M02来源引用中并明确M03投影不提供该字段。未决前不允许损失语义的映射。

M03字段映射中另有未决字段：display_name、contact、M01 GuardianQualification exact legacy columns、M03 communication preferences dictionary、PersonStateSnapshot。P1-F首期不读取这些字段；不得从其他模块猜测或回退。

### 3.4 M04：唯一检索路由和PEV

M04继续是唯一任务编排者、检索路由者和假设Owner。M04可在任务内组合M02/M03/M16/M07/M08结果，但不得：
- 直接写M02事实；
- 直接连接任意数据库或向量库；
- 把M03投影或M16知识命中写成个人事实；
- 为检索重试创建新任务或重置预算。

`m04_cr06_decision.json` 当前为PROPOSED_NOT_APPROVED。候选边界是M04拥有业务任务状态，M00 DEV05拥有通用Worker调度/租约状态；不新建第二AgentTask表。M04持久化运行时的实际执行仍需Owner签核和CR批准。

### 3.5 M16：共享知识RAG与GraphRAG

当前Schema字段必须按实际定义使用：

**M16RetrievalRequest**
- query_concept_codes；
- knowledge_release_ref；
- graph_release_ref；
- retrieval_profile_ref；
- population_scope_codes；
- purpose；
- top_k；
- risk_class；
- m08_risk_receipt_ref；
- export_scrubber_receipt_ref（可选）。

**M16RetrievalHit**
- chunk_id、release_ref、source_ref、source_version；
- study_design、grade_level、evidence_tier；
- population_match_receipt_ref、excerpt_locator；
- lexical_rank、vector_rank、graph_path_edge_refs；
- source_kind=CANONICAL。

**M16RetrievalReceipt**
- retrieval_receipt_ref；
- status（HIT/OUT_OF_KB/HOLD_FOR_M17/WAIT_EXTENSION/WAIT_RELEASE/WAIT_CURATION/TRUNCATED）；
- release_ref、hits、quarantine_refs、coverage_reason_code。

**M16PathQuery**
- release_ref；
- start_node_code；
- pathway_code（ONE_CARBON/TCA_ENERGY/BIOTRANSFORMATION/TRYPTOPHAN/GUT_BRAIN/ENDOCRINE）；
- direction、allowed_relations；
- max_depth、max_rows、max_frontier、max_expansions、statement_timeout_ms；
- include_action_constraints。

注意：M16PathQuery当前字段叫release_ref，不是graph_release_ref。M16RetrievalRequest中的graph_release_ref不得直接复制成M16PathQuery新字段。M16 Owner需说明release_ref与图发布版本的对应关系；未确认前，测试只验证字段名和版本引用完整，不假定物理映射。

`m16_retrieval_owner_decision.json` 当前：
- status=PROPOSED_NOT_APPROVED；
- canonical_entry=m16_retrieval_extensions.sql；
- legacy_disposition=RETAIN_DISABLED_NO_EXECUTION；
- execution_allowed=false；
- 需M16/M00批准pgvector、ParadeDB/pg_search、中文Tokenizer、Embedding模型版本/维度/hash、RLS隔离、PG16迁移回滚及召回/延迟基准。

**P1-F决定：** M16只服务已批准、非个人的医学知识。个人原文不得进入m16_kb_canonical_chunks、m16_chunk_embeddings、m16_rag_eligible_chunks或通用图谱。扩展未批准时返回WAIT_EXTENSION/WAIT_RELEASE，不切换到未批准索引或外部检索。

### 3.7 F01用户消息入口：存在候选输入合同，但不是已批准的原文检索库

进一步核对F01 V0.5/V0.6后，需要对“未发现个人叙述来源”的结论作精确限定：

- F01 V0.5候选Schema定义InboundEvent，字段包括event_id、session_id、client_message_id、channel、text、actor_id、occurred_at、received_at、trace_id、synthetic_tag。
- F01原子动作F01-01.a01提出ChatMessageAccepted；F01-05.a01使用answer_event_id/source_text/span_ranges；F01-05.a04的FactWriteProposal带source_event_id/source_span。
- 但F01 V0.5整体状态为CANDIDATE_NOT_APPROVED、test_status=NOT_RUN；相关原子动作implementation_status=NOT_IMPLEMENTED。source_event_id/source_span只是候选来源引用，不能证明原文持久化、留存或回源API已经存在。
- F01 V0.6仍将F01-A07匿名会话端到端关联、F01-A08消息幂等与冲突载荷、F01-A11并行问答关联、F01-A13自述事实核实等级、F01-A21匿名会话保留/日志最小化/删除联动、F01-A22恶意输入与跨会话污染列为OPEN。
- M00 DEV04正式任务书要求事件payload仅保存最小必要对象引用和版本，不保存健康明文、报告原文、姓名、身份证、Token或完整对话；event-catalog目前为CANDIDATE ONLY，未注册/批准ChatMessageAccepted领域事件。

**裁决：** F01是当前最接近用户消息入口的候选来源，但它还不是个人历史叙述的权威内容存储和读取Owner。不能把F01 InboundEvent.text直接塞进M00 Outbox，也不能从M00事件日志反查原始消息。P1F-OD-03必须由F01/A01、M00、M01及实际会话/文件存储Owner共同决定：原文存在哪里、由谁读取、以什么source_event_id定位、如何按Purpose/Field授权、如何TTL/删除/撤权/恢复。未批准前P1F-PHR-004必须验证失败关闭。

### 3.8 F01现有缺口对P1-F的直接影响

- 不把F01 V0.5的InboundEvent、ChatMessageAccepted、FactWriteProposal升级为正式Schema或事件。
- 不在M00 event payload写raw_text、report_text、OCR全文或完整对话。
- 不以source_event_id/source_span替代真实来源Owner、ReadPort和原文定位合同。
- 不创建匿名会话/消息长期存储表，除非F01/M00 Owner批准保留策略、加密、访问控制、删除/撤权传播和审计。
- P1-F v1候选只支持M02已接受结构化事实的历史回忆；对必须依赖原始叙述的问题，返回SOURCE_UNAVAILABLE或请用户重新提供。

### 3.6 M17：现有评测资产与真实状态

现有 `eval_design_registry.json` 记录：
- 25组核心P0硬断言；
- 10个虚拟用户、30天、300节点；
- 36条M04-SIM来源用例；
- 104条候选source_mapping；
- 28项P0-B测试、24项P0-C测试、21个P0-B/C场景变体；
- 8个open_gates；
- registry status=S1_NOT_APPROVED；
- runtime_status=NOT_IMPLEMENTED；
- 所有既有核心断言均NOT_RUN。

关键开放门禁：
- G-EVAL-02：Judge只读RLS和不可变结果存储未实测/未签核；
- G-EVAL-03：SyntheticActivationAdapter及VU01正负向回归未执行；
- G-EVAL-04：F01/PersonStateSnapshot映射适配器与Owner复核未完成；
- G-EVAL-05：四角色隔离部署、模型数据留存及沙箱医学Oracle未签核；
- G-P0D-01：M04-SIM与P0-B/C映射待Owner审阅冻结；
- G-P0D-02：四角色隔离、Judge独立数据库只读权限及端到端仿真未部署/执行。

P1-F的24个场景仅形成候选注册文件，不直接修改既有25组P0断言，不伪装成M17正式注册或已运行。

## 4. 现有测试结果应如何解释

仓库内保存的历史结果文件显示：
- `tests/m16_m03_test_results.txt`：记录208项既有M16/M03合同测试OK；
- `tests/m17_eval_design_test_results.txt`：记录342项既有M17评测设计测试OK。

这些是仓库已保存的测试结果工件，验证的是既有合同/评测设计；它们不是本轮重新执行结果，也不证明P1-F、AUTH03、M16索引、PG16业务集成或四角色运行已经通过。

## 5. Owner决议事项

| 决议ID | Owner | 必须决定 | 当前处理 |
|---|---|---|---|
| P1F-OD-01 | M02 + M03 + M00 | PersonProfileProjection同名对象与FACT05/M03物理投影的边界 | BLOCKED_OWNER_DECISION |
| P1F-OD-02 | M02 + M03 | M02缺失原因到M03投影的无损表达方式 | BLOCKED_SCHEMA_DECISION |
| P1F-OD-03 | 原始对话/报告数据Owner待确定 + M00 | 对话/上传报告/OCR全文权威来源、读取Port、回源、留存、撤权、删除 | BLOCKED_SOURCE_OWNER |
| P1F-OD-04 | M16 + M00 | M16PathQuery.release_ref与图发布引用的映射；唯一检索扩展批准 | BLOCKED_ADR |
| P1F-OD-05 | M01 AUTH03 + M00 + AUTH04 + Consumers | 兼容CR、授权ALLOW路径、撤权epoch与消费者ACK | BLOCKED_AUTH_BASELINE |
| P1F-OD-06 | M04 + M00 | M04-CR-06运行时持久化边界和Worker集成 | BLOCKED_CR |
| P1F-OD-07 | M17 + M00 + Security | P1-F候选场景注册、四角色隔离、Judge RLS与不可变结果存储 | BLOCKED_M17_RUNTIME |

## 6. 当前可以独立完成的工作

- 生成跨模块接口映射和候选场景清单；
- 为24个场景定义合成输入、预期路由、禁止行为、候选断言和既有P0断言映射；
- 建立不访问业务数据库的静态合同校验器；
- 将静态校验接入现有SingleSource GitHub Actions；
- 建立PG16/M17执行工件模板和失败处理流程；
- 修正P1-F规格中字段名、Owner边界和审批状态表述。

## 7. 当前不能由文档作者代替完成的工作

- 不能代替M01/M02/M03/M04/M16/M17 Owner签核；
- 不能代替M01 AUTH03兼容CR编号分配与审批；
- 不能代替M16-RETRIEVAL-ADR-01批准；
- 不能代替M04-CR-06批准；
- 不能在没有独立合成PG16运行环境、Judge身份和适配器的情况下宣称数据库/业务E2E通过；
- 不能把历史测试结果改写成当前运行结果；
- 不能将个人真实健康资料用于本次测试。

**本次盘点结论：** P1-F的结构化个人事实、只读投影和共享医学知识的候选合同可被清晰界定；个人叙述语义回忆、M03投影归属冲突、M03缺失语义映射、M16 PathQuery release映射及授权/执行审批仍为明确阻断项。所有阻断均已具体化为Owner决议，而不是留作模糊的“后续优化”。


## 8. P1-F静态候选资产CI证据（2026-11-04）

[GitHub Actions Run #41804441151](https://github.com/olala95/allgongnengyixue/actions/runs/41804441151) SUCCESS。

- P1-F静态候选合同校验：STATIC_ASSET_VALID_WITH_RUNTIME_GATES_OPEN；
- P1-F专属unittest：18/18 PASS；
- 同一SingleSource工作流四组自动化测试：97项PASS；
- 检查覆盖24个场景、23项P1-F候选断言、M04源场景引用、M17既有25组P0断言映射、F01入口候选与M00事件payload边界、AUTH03/M16/M04/M17审批门禁。

此CI不执行PG16业务数据库、AUTH03真实授权、M16检索扩展、AUTH04撤权消费者或M17四角色运行。所有24个场景仍NOT_RUN。


## 9. 2026-11-04 L1/L2合成执行证据

本轮新增了独立Mock Owner-Port参考运行器，并将其纳入SingleSource CI：

- L1 Mock：21/24候选场景执行MOCK_ONLY_PASS；PHR-013/014/015因只允许PG16/M17层而保持BLOCKED_GATE。
- P1-F Mock Runtime专属回归测试：23项通过。
- L2 PG16参考策略测试：6/6通过，覆盖合成主体/租户RLS、未映射与过期epoch拒绝、epoch推进后的下一次读取及last-sink拒绝、数据库session_user身份绑定、ReadPort角色写入/读取principal map拒绝。
- SingleSource Run #473：https://github.com/olala95/allgongnengyixue/actions/runs/41821212945
- PG16 Run #170：https://github.com/olala95/allgongnengyixue/actions/runs/41817976497

这些结果不改变本文件中的Owner/CR阻断，也不把24个候选场景登记为M17正式场景。L1使用Mock Ports，L2使用单独合成RLS参考模型；都不是M01 AUTH03/AUTH04生产兼容、真实M02/M03 Owner ReadPort或临床有效性认证。


## 10. 三个PG16门禁场景的参考证据映射

p1f_pg16_reference_evidence.json将6项PG16参考测试映射到PHR-013/014/015。三个场景均取得REFERENCE_PASS，但official_scenario_status仍NOT_RUN；该证据不能替代AUTH03/AUTH04批准、真实M02/M03 Owner ReadPort、M17场景登记与独立审核。
