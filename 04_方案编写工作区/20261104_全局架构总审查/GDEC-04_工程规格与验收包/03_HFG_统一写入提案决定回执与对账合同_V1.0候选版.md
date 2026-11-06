# HFG 统一写入提案、决定回执与对账合同

V1.1候选基线冻结版｜2026-11-04  
状态：CANDIDATE_BASELINE_FROZEN / OWNER_SIGNOFF_PENDING / CR_REQUIRED / NOT_APPROVED / HOLD

## 1. 原则

HFG是统一门禁与写入流程，不是第二健康事实库。M02 FACT01是正式健康事实唯一权威。M02-R、M10、M07、专业人员和经批准来源只能提交HealthFactWriteProposal。M04临床假设不得提交为HealthFact；专业人员若独立形成新的专业陈述，仍须走完整来源和审核流程。

继承M02 V1.2候选：事实版本追加、双时态、用途TTL、来源等级、冲突隔离、Tier 2B限制、Telemetry分层和Grade-0动作边界。本文不批准临床阈值、TTL天数、来源权重或医疗行动。

## 2. 对象关系

- HealthFactWriteProposal：待处理事实写入请求，包含来源、主体、时间、原始/规范化值和证据定位。
- ProposalValidationRun：确定性验证运行和规则版本。
- HFGDecision：门禁决定，持久化候选归FACT02。
- DecisionReceipt：不可变决定回执。
- HealthFactVersion：仅在ACCEPTED后由FACT01追加。
- VerificationTaskRef：待核验事项引用，任务本体由对应Owner持有。
- ConflictTicketRef：冲突案件引用，归FACT04。
- ReconciliationReceipt：超时/结果未知时的查询和恢复回执。

提案、决定、事实版本不能合并成一个含混状态表。HFG决定不是事实值；ACCEPTED也不能替代FactVersion引用。

## 3. 提案合同字段

身份：proposal_ref/version、tenant_ref、subject_ref。来源：source_module、source_ref、source_version_ref、source_origin。行为者：asserted_by、recorded_by、submitted_by ActorRef。授权：purpose_ref、consent_ref、authorization_epoch、authorization_receipt_ref。类型：fact_type、metric_code、payload_schema_ref。值：raw_value/raw_unit、normalized_value_candidate/normalized_unit_candidate、unit_dictionary_release_ref。时间：effective_time/date/period、precision、recorded_time、received_at。上下文：specimen、assay_method、physiological_context、measurement_context。质量：source_check、extraction、data_quality、user_confirmation、professional_review。证据：source_evidence_refs[]、source_region_refs[]、input_manifest_ref。并发：fact_id、expected_version。幂等：idempotency_key、request_hash。追踪：trace_id、correlation_id、causation_id。

字段条件由fact_type和payload_schema_ref决定；不得把所有内容塞进无约束JSON。敏感原文只保留来源模块引用，不复制进事件和审计。

## 4. 门禁顺序

| 阶段 | 确定性检查 | 不满足时 |
|---|---|---|
| G0 | Principal/Actor/Tenant/Subject来自M01可信上下文 | DENY / SUBJECT_UNRESOLVED |
| G1 | Purpose、Consent、scope、authorization_epoch当前有效 | ACCESS_DENIED |
| G2 | source_ref/version可追溯 | SOURCE_EVIDENCE_MISSING |
| G3 | fact_type、metric_code、payload_schema已发布 | WAIT_RULE / REJECTED |
| G4 | 原始值、单位、规范化映射、精度合法 | UNIT_UNKNOWN / NEEDS_VERIFICATION |
| G5 | 发生/采样时间、报告时间、时区和接收时间分离 | TIME_UNCERTAIN |
| G6 | extraction/source/user confirmation/professional review独立核验 | NEEDS_VERIFICATION |
| G7 | duplicate、same-observation correction、cross-source conflict | DUPLICATE / CONFLICT |
| G8 | freshness policy、用途、来源级别、特殊人群和安全前置条件 | WAIT_RULE / HOLD |
| G9 | expected_version、幂等键和并发检查 | STALE_VERSION / IDEMPOTENCY_CONFLICT |
| G10 | 决定与FACT01版本、M00事件和审计同事务提交 | ACCEPTED或事务失败 |

门禁可优化执行顺序，但不得跳过身份/授权、安全、来源和版本检查。LLM不能决定单位换算、时间精度、事实唯一性或授权。

## 5. 状态

Proposal：DRAFT → SUBMITTED → PROCESSING → DECIDED；辅助CANCELLED/EXPIRED/REPLACED。

Decision：ACCEPTED / NEEDS_VERIFICATION / CONFLICT / REJECTED。ACCEPTED可追加FACT01版本；NEEDS_VERIFICATION不得写正式事实；CONFLICT进入FACT04；REJECTED不得换key规避。WAIT_RULE、WAIT_INPUT、UNKNOWN是处理结果，不混入Decision四态。

来源核验、抽取质量、用户确认、专业审核、数据完整性、用途时效、授权、安全和事实生命周期分别表达，不能合并成一个status。

## 6. 单位、数值和时间

保留原始值/单位；规范化引用版本化单位字典和确定性换算回执。单位缺失/歧义不猜测；不支持单位可保留原文、normalized_value为空、missing_reason=UNSUPPORTED_UNIT。小数、精度、上下界、正负号和量纲按类型Schema验证。DATE/YEAR/MONTH/UNKNOWN不补造时分秒或月初。effective_time是发生/采样时间；recorded_time/received_at是系统知悉时间。报告日期不得替代采样日期；用户确认时间不得替代历史样本时间。Tier 2B USER_CONFIRMATION例外仅限已发布Grade-0基础用途策略，不能给历史样本续期。

## 7. 幂等合同

调用方提供稳定idempotency_key，服务端计算canonical request_hash。唯一作用域至少包括tenant、subject和operation，最终由Owner批准。

| 请求 | 处理 |
|---|---|
| 同key同hash且已完成 | 返回原DecisionReceipt及原fact_version_ref |
| 同key同hash仍处理中 | 返回PROCESSING/UNKNOWN查询指引，不创建新提案 |
| 同key异hash | IDEMPOTENCY_KEY_REUSE，拒绝并审计 |
| 新key但同来源版本同字段 | 进入重复检测，不因换key绕过 |
| 新key且明确新观察 | 按新fact_id处理 |
| 同一观察更正 | expected_version匹配后追加新版本 |
| expected_version落后 | STALE_VERSION；重读head后重评，不last-write-wins |

request_hash对规范化命令合同计算，不包含随机trace字段。canonical JSON规则和版本必须冻结。

## 8. ACCEPTED写入事务

在同一M02数据库事务/Unit of Work中：查幂等记录并比较hash；重验Consent/Purpose/epoch；确认决定绑定proposal_ref/hash；写FACT02决定；锁FACT01 head并比较expected_version；追加不可变HealthFactVersion；追加生命周期事件并CAS推进head；写M00审计；调用M00受控Outbox Port；保存回执引用并提交。

任一步失败整体回滚。OCR/VLM、外部核验、LLM、专业审核和外部网络不在事务内。未来拆库时使用各Owner本地Outbox+至少一次传递+消费者幂等，不默认依赖分布式两阶段提交。

## 9. DecisionReceipt

包含decision_ref、proposal_ref/version、request_hash、decision_code、reason_codes[]、decided_at、decision_actor/service principal、policy/schema release、validation_run_ref、accepted_fact_version_ref（仅ACCEPTED）、verification_task_ref（待核验）、conflict_ticket_ref（冲突）、audit_ref、event_ref和trace_id。回执证明系统作出某决定，不证明医学结论正确或行动安全。

## 10. UNKNOWN与ReconciliationReceipt

UNKNOWN表示调用方没有收到确定结果，不表示服务端失败或成功。严禁换新幂等键盲目重发。使用原key和request_hash查询：
- MATCHED_COMMITTED：返回原DecisionReceipt和fact_version_ref；
- MATCHED_NOT_COMMITTED：确认无提交，可用原key安全重试；
- STILL_PROCESSING：继续查询；
- HASH_MISMATCH：拒绝；
- MANUAL_REVIEW：状态无法自动判定；
- NOT_FOUND_WITHIN_RETENTION：超出可查范围，转人工，不自动创建新写入。

ReconciliationReceipt记录reconciliation_ref、operation_ref、key hash、request_hash、resolution_code、original_receipt_ref、fact_version_ref、event_ref、checked_at、evidence_refs[]和actor_ref，不回显敏感原文或密钥。actor_ref必须复用SingleSource的ActorRef对象形状（kind可省略，默认ACTOR；value为1至128字符的非空白不透明引用），不得改成自由文本或写入原始身份信息。

## 11. 冲突与更正

同一观察更正：新FACT01版本+SUPERSEDES，旧版本保留。新采样通常新fact_id。不可比方法/样本/生理上下文返回NOT_COMPARABLE，不自动开冲突。可比跨源矛盾由FACT04建ConflictTicket，相关用途HOLD。主观症状与实验室数值不是天然同一事实。模型多数票、最新时间和source_weight不能自动裁决。

## 12. 禁止事项

绕过HFG写FACT01；M02-R/M10/M04/M03/M07直接写HealthFact；OCR/VLM confidence当医学可信度；用户陈述升级为检测或诊断；模型假设/摘要升级为事实；UNKNOWN/DECLINED/NOT_ASKED当阴性；以最新写入覆盖旧版本；事件载荷放报告原文/OCR全文/数值/药物/身份；把NOT_RUN/SKIP/Mock标记PASS。

## 13. 待Owner/CR确认

M02确认FACT02决定对象、proposal持久化权属、事务边界和CAS；M01确认授权重验Port；M00确认事件Envelope/Outbox/错误码；M08确认安全前置；M17确认独立验证和专业审核回执。新增对象、字段、事件、权限均走专项CR。


---

## 14. ProposalBatch / ProposalItem / Receipt 完整合同

### 14.1 批量对象

M02-FACT01 V1.1 已明确提出 Proposal Header + Proposal Item、逐项决定和显式部分成功。故 HFG 统一合同必须采用三层对象：

1. **ProposalBatch**：一次提交边界、来源批次、Purpose/Consent、幂等、原子性模式和 item 数。
2. **ProposalItem**：一个可独立校验/决定/写入的最小事实提案。
3. **ItemDecisionReceipt + BatchReceipt**：每个 item 一份不可变决定回执，批次再汇总，不用一个 batch status 覆盖各 item 结果。

### 14.2 ProposalBatch 字段

| 字段 | 类型/要求 | 约束 |
|---|---|---|
| batch_ref、batch_version | opaque ID/int | 租户内唯一；追加版本 |
| tenant_ref、subject_ref | opaque ID | 从 M01 可信上下文获得 |
| producer_module、operation_code | enum/string | M02-R、M10、M07、PROFESSIONAL_ENTRY、DEVICE_ADAPTER |
| source_batch_ref | opaque ref | 指向原件/日记/设备批次，不复制原文 |
| purpose_ref、consent_ref、authorization_epoch | ref/ref/int | 提交前与提交时重验 |
| submitted_by_actor_ref | ActorRef | 可信 Principal/Actor 上下文 |
| atomicity_mode | enum | INDEPENDENT_ITEMS（默认候选）或 ALL_OR_NOTHING |
| item_count | int > 0 | 必须等于实际 item 数 |
| idempotency_key_hash、request_hash | hex64 | 同 key 同 hash 重放返回原 BatchReceipt；同 key 异 hash 拒绝 |
| schema_release_ref、policy_release_ref | release refs | 冻结本次解析规则和门禁版本 |
| trace_id、correlation_id | string/ref | 用于跨模块追踪 |

### 14.3 ProposalItem 字段

每个 item 至少包含：`item_ref`、`batch_ref`、`item_index`、`proposal_ref/version`、`fact_type`、`metric_code`、`payload_schema_ref`、`source_module`、`source_ref`、`source_version_ref`、`source_origin`、`source_evidence_refs[]`、`asserted_by_actor_ref`、`recorded_by_actor_ref`、`purpose_ref`、`consent_ref`、`authorization_epoch`、`raw_value/raw_unit`、`normalized_value_candidate/normalized_unit_candidate`、`unit_dictionary_release_ref`、`effective_time/date/period/precision`、`recorded_at/received_at`、`specimen/assay/physiological_context refs`、`expected_version`、`request_hash`。一个 item 只代表一个原子观察/陈述，不允许将不同采样时点、不同指标或不同主体塞入一个 item。

### 14.4 原子性与部分成功

| atomicity_mode | 语义 | 失败处理 |
|---|---|---|
| INDEPENDENT_ITEMS | 每个 item 独立验证/决定/提交；默认候选 | 可出现 PARTIAL_ACCEPTED；每个 item 必须有最终或待处理回执 |
| ALL_OR_NOTHING | 业务明确要求批次整体一致时使用 | 任一 item 不能接受则不提交任何 FactVersion；保留批次决定和回执，整体 ABORTED |

不允许隐式原子性。对同一份报告的多个指标，默认逐字段独立决定；除非专业/业务 Owner 明确声明存在跨字段约束，才使用 ALL_OR_NOTHING。

### 14.5 Decision 与 Receipt 枚举

**DecisionCode（业务决定）**：ACCEPTED、NEEDS_VERIFICATION、CONFLICT、REJECTED。  
**ProcessingState（处理状态）**：RECEIVED、PROCESSING、WAIT_INPUT、WAIT_RULE、DECIDED、CANCELLED、EXPIRED。  
**CallerObservation（调用方观察）**：CONFIRMED、UNKNOWN。UNKNOWN 只表示调用方没有收到确定响应，不是服务端的业务决定，不可与 REJECTED 混用。

**ItemDecisionReceipt** 至少包含：`receipt_ref`、`batch_ref`、`item_ref`、`proposal_ref/version`、`request_hash`、`decision_ref`、`decision_code`、`reason_codes[]`、`decided_at`、`decision_actor_ref`、`validation_run_ref`、`policy_release_ref`、`schema_release_ref`、`accepted_fact_version_ref`（仅 ACCEPTED）、`verification_task_ref`（NEEDS_VERIFICATION）、`conflict_ticket_ref`（CONFLICT）、`audit_ref`、`event_ref`、`receipt_hash`、`trace_id`。

**BatchReceipt** 至少包含：`batch_receipt_ref`、`batch_ref/version`、`request_hash`、`atomicity_mode`、`batch_outcome`、`item_count`、`accepted_count`、`verification_count`、`conflict_count`、`rejected_count`、`item_receipt_refs[]`、`completed_at`、`receipt_hash`。汇总状态由 item receipts 计算，不能丢弃 item 级原因。

### 14.6 幂等与 UNKNOWN

幂等作用域候选为 `tenant + subject + producer + operation + idempotency_key_hash`。服务端对 canonical request（排除随机 trace/correlation 字段）计算 request_hash，并保存 canonicalization_release_ref。

- 同 key + 同 hash + 已完成：返回原 BatchReceipt/ItemReceipt/FactVersionRef，不重复写入。
- 同 key + 同 hash + 处理中：返回 PROCESSING/UNKNOWN 查询引用，不创建第二批。
- 同 key + 异 hash：返回 IDEMPOTENCY_KEY_REUSE，拒绝并审计。
- 新 key + 同来源版本 + 同字段：仍需 duplicate detection，不能换 key 绕过。
- expected_version 落后：STALE_VERSION，重读 head 后重新提案，不使用 last-write-wins。

UNKNOWN 时只能使用原 key/hash 调用 ReconcileProposal。MATCHED_COMMITTED 返回原回执；MATCHED_NOT_COMMITTED 才允许用原 key 安全重试；STILL_PROCESSING 继续查询；HASH_MISMATCH 拒绝；MANUAL_REVIEW/NOT_FOUND_WITHIN_RETENTION 不自动创建新写入。

#### 14.6.1 IdempotencyRecord 持久化字段与状态迁移

IdempotencyRecord 至少持久化：
- 唯一作用域：tenant_id、subject_person_id、producer_module、operation_code、idempotency_key_hash。
- 内容绑定：request_hash；同一幂等键不能绑定第二个请求内容。
- 处理中定位：operation_ref；在尚未产生最终回执时，重试方通过它查询原操作。
- 服务端状态：processing_state = RECEIVED / PROCESSING / WAIT_INPUT / WAIT_RULE / DECIDED / CANCELLED / EXPIRED。
- 结果引用：original_receipt_ref；仅 DECIDED 时非空。
- 时间：created_at；completed_at 仅在 DECIDED 时非空。

状态规则：
1. 新键：插入 PROCESSING 记录并返回 NEW + operation_ref。
2. 同 key + 同 hash + 活跃处理中状态：返回 PROCESSING + 原 operation_ref；不得返回一个尚不存在的 receipt，也不得创建第二个 operation。
3. 同 key + 同 hash + DECIDED：返回 REPLAY + original_receipt_ref。
4. 同 key + 异 hash：返回 HASH_MISMATCH/IDEMPOTENCY_KEY_REUSE，拒绝并审计。
5. CANCELLED/EXPIRED：返回终态，不得自动创建新 operation；需要显式新命令和新幂等键。
6. 完成操作必须由 HFG 完成 Port/受控函数将 processing_state 转为 DECIDED，并在同一更新中写入 original_receipt_ref/completed_at。应用角色不拥有幂等表的直接 UPDATE 权限。
7. RECEIVED/PROCESSING/WAIT_INPUT/WAIT_RULE/CANCELLED/EXPIRED 的状态迁移只能通过受控 `gdec04_transition_idempotency_state` Port；DECIDED 只能通过完成回执的 `gdec04_complete_idempotency` Port 进入。CANCELLED/EXPIRED/DECIDED 均为终态，不允许重开或覆盖。
7. M02-R/M10 只能通过 HFG Port 提交和查询，不得直接执行 HFG 幂等数据库函数。

UNKNOWN 是调用方观察状态，不是 IdempotencyRecord 的服务端 processing_state。服务端已 DECIDED 而调用方超时，必须通过原 key/hash 返回原回执；服务端仍处理中则返回原 operation_ref。


### 14.7 接口与事务

| Port | 输入 | 输出 |
|---|---|---|
| SubmitProposalBatch | ProposalBatch + ProposalItem[] + verified auth context | BatchAcceptedReceipt |
| GetBatchReceipt | batch_ref + current Purpose | BatchReceipt + item receipts |
| GetItemDecision | item_ref + current Purpose | ItemDecisionReceipt |
| ReconcileProposal | 原 key hash + request_hash | ReconciliationReceipt |
| CancelPendingBatch | batch_ref + reason + trusted actor | CancelReceipt；已提交事实不可撤销覆盖 |

ACCEPTED 的本地事务必须同时提交 FACT02 decision、FACT01 HealthFactVersion、FactHead CAS、FactVersionSource、FactRelation/生命周期事件、M00 Audit 和 Outbox、ItemDecisionReceipt。任一步失败整体回滚。外部 OCR/VLM、LLM、对象存储、专业审核和网络调用均在事务外。

### 14.8 与 M05 Receipt 的边界

HFG DecisionReceipt 是健康事实域的业务决定回执；M05 ToolExecutionReceipt 是外部工具/副作用执行回执。两者不得共用同一对象、状态机或 Owner。HFG 的 UNKNOWN 是数据库提交结果对调用方不可见时的查询/对账问题；不能借 M05 的工具回执伪装成事实已写入。

## 15. 候选合同冻结声明

本文件冻结为 **HFG Unified Proposal/Receipt Contract V1.1 Candidate Baseline**，冻结范围仅为字段语义、批次/条目关系、DecisionCode、Receipt 语义、幂等、UNKNOWN/对账和事务边界。此冻结是供 Owner/CR 审阅的设计基线，不是正式批准：

- 状态：CANDIDATE_BASELINE_FROZEN / OWNER_SIGNOFF_PENDING / CR_REQUIRED / NOT_APPROVED。
- 未经 M02、M01、M00、M08、M17 Owner 签核和对应 CR 批准，不得将其复制为正式 SingleSource、生产 Schema、OpenAPI 或 DDL。
- 任何字段、枚举、原子性默认值、幂等作用域或回执语义变化必须提交 CR；不允许在子模块文档中私自变更。
- 不批准任何临床阈值、来源权重、TTL、诊断规则或医疗行动。


---

## 16. HFG 提案批次与回执对象命名冻结（候选合同）

为避免 DecisionReceipt、ItemDecisionReceipt、BatchReceipt 在接口、数据库和事件中被混用，本候选合同统一采用以下规范名称：

| 规范对象 | 唯一语义 | 持久化/引用边界 |
|---|---|---|
| ProposalBatch | 一次提交命令的批次头，保存生产者、主体、用途、授权epoch、原子性模式、item_count、批次幂等作用域和request_hash | FACT02/HFG |
| ProposalItem | 批次中的一个原子事实候选；每项单独绑定来源版本、fact_type、payload_schema、时间/单位候选和expected_version | FACT02/HFG |
| HFGDecision | 对单个ProposalItem执行门禁后的不可变决定 | FACT02 |
| ItemDecisionReceipt | 单项决定的机器可读回执；不再使用含义不明确的通用DecisionReceipt作为另一种独立实体 | FACT02；复用 decision-receipt.schema.json 作为单项回执合同 |
| BatchReceipt | 批次汇总回执，列出所有ItemDecisionReceipt引用、各决定数量和批次最终结果 | FACT02 |
| IdempotencyRecord | 记录生产者/操作/幂等键哈希/request_hash/处理状态/原回执引用；同key同hash复用原结果，同key异hash拒绝 | FACT02 |
| ReconciliationReceipt | 对UNKNOWN操作的查询、匹配、未提交确认或人工对账结果 | FACT02 |

### 16.1 原子性语义

- INDEPENDENT_ITEMS：每个ProposalItem独立产生一个ItemDecisionReceipt；允许部分接受，BatchReceipt必须准确汇总，不得将批次整体伪装为全成功。
- ALL_OR_NOTHING：任一项未达到ACCEPTED，整个批次不得留下任何正式HealthFactVersion；所有决定/回执仍需按事务结果形成可审计的ABORTED/REJECTED结果，不得留下部分事实已提交的假象。
- BatchReceipt中的item_count必须等于ItemDecisionReceipt引用数；各结果计数之和必须等于item_count；缺项、重复引用或计数不一致均为合同失败。
- ACCEPTED的ItemDecisionReceipt必须且只能引用一个accepted_fact_version_ref；NEEDS_VERIFICATION必须引用verification_task_ref且不得引用事实版本；CONFLICT必须引用conflict_ticket_ref且不得引用事实版本；REJECTED不得引用事实版本、核验任务或冲突赢家。
- BatchReceipt是汇总回执，不是第二个事实写入决定；不得单凭BatchReceipt推导某一项事实已写入。

### 16.2 哈希与幂等

- ProposalBatch.request_hash覆盖规范化批次头和有序ProposalItem内容；不包含trace_id、随机时间戳、重试计数等非业务字段。
- ItemDecisionReceipt.request_hash应能回溯所属ProposalItem的规范化请求；BatchReceipt.receipt_hash覆盖批次结果和有序单项回执引用。
- 同key同hash且已完成：返回原BatchReceipt及全部原ItemDecisionReceipt，不再创建新事实版本或事件。
- 同key同hash且处理中：返回PROCESSING/UNKNOWN及原操作引用；不得新建批次。
- 同key异hash：返回IDEMPOTENCY_KEY_REUSE并审计；不得覆盖原记录。
- 批次内ProposalItem顺序必须稳定，item_index唯一且从1连续；重新排序视为不同请求内容。

### 16.3 JSON Schema与物理映射

- health-fact-write-proposal.schema.json：单项候选提案。
- proposal-batch.schema.json：批次头。
- decision-receipt.schema.json：单项决定回执（规范实体名ItemDecisionReceipt）。
- batch-receipt.schema.json：批次汇总回执。
- reconciliation-receipt.schema.json：UNKNOWN对账回执。

以上名称与字段为候选合同冻结，不表示已获得Owner/CR批准。正式API、表结构、唯一索引、事务边界、错误码和事件注册仍需M02/HFG、M00、M01 Owner签核及专项CR。不得把本节当作生产Schema或Codex编码授权。
