# P0-A未完成CR与ADR草案包 V1.0

状态：DRAFT / NOT_APPROVED
目的：将现有候选技术决议转成可供Owner正式提交和审阅的变更草案。
限制：本文件不分配正式CR编号、不替代变更系统、不表示任何模块已批准。

---

## 1. 草案清单与正式编号规则

| 草案 | 正式编号 | 当前来源 | Owner动作 |
|---|---|---|---|
| M04运行时持久化与Checkpoint边界 | 已有候选ID M04-CR-06；正式CR流程待确认 | m04_cr06_decision.json、M04 V1.2、DEV05跨边界补充规格 | M04/M00 Owner确认范围并正式提交 |
| DEV05 Worker对象与Fencing | ADR候选ID M00-DEV05-ADR-01；正式审批状态未通过 | m00_dev05_worker_decision.json、DEV05规格 | M00 Owner分配正式ADR/CR编号并签核 |
| AUTH03 Consent兼容 | 正式CR编号未分配 | consent_compatibility_decision.json、AUTH03 HOLD补充 | M01 AUTH03/M00迁移Owner先完成只读基线，再分配编号 |
| 生产业务Event目录 | 各业务事件源模块CR尚未提交 | DEV04 event-catalog.candidate.yaml、P0A-28 | M00只批准Envelope；各源模块分别提交Event CR |
| M16检索唯一入口与Legacy生命周期 | M16-RETRIEVAL-ADR-01候选 | m16_retrieval_owner_decision.json、m16_legacy_object_lifecycle_decision.json | M16/M00 Owner签核；涉及扩展/DDL变更时另提CR |

CR-M01-033与CR-FACT01-032已有候选材料，不重复创建新编号。不得把Decision ID当作CR编号。

---

## 2. M04-CR-06：运行时对象持久化边界

### 2.1 变更目的

将M04长期运行所需的TaskPlanVersion、ActionDecision、ExecutionAttempt、TaskCheckpoint与M00 DEV05 Worker调度/租约边界固定为唯一候选技术合同，避免M04/M00重复建表、重复维护业务状态或互相越权写入。

### 2.2 候选对象归属

| 对象 | Owner | 候选持久化 |
|---|---|---|
| AgentTask | M04 | 复用现有fm_v14.m04_tasks |
| GoalContract | M04 | m04_task_plan_versions.goal_contract_snapshot不可变快照 |
| TaskPlanVersion | M04 | fm_v14.m04_task_plan_versions |
| PlanNode/DependencyEdge | M04 | plan_graph_snapshot JSONB不可变DAG |
| ActionDecision | M04 | fm_v14.m04_action_decisions追加式决策 |
| ExecutionAttempt | M04 | fm_v14.m04_execution_attempts追加事件流 |
| TaskCheckpoint | M04 | fm_v14.m04_task_checkpoints最小引用/版本快照 |
| WorkerLease | M00/DEV05 | fm_v14.m00_worker_leases |
| WorkerDLQ | M00/DEV05 | fm_v14.m00_worker_dead_letters |
| ToolExecutionReceipt | M05 | 外部副作用Receipt、幂等与UNKNOWN对账 |

### 2.3 必须批准的约束

1. M04 owns TaskCheckpoint正文；M00只保存checkpoint_ref/checkpoint_version。
2. M04 CheckpointStorePort提交前调用M00 LeaseGuardPort验证work_id、worker_ref、lease_token、fencing_token、lease_until和状态版本。
3. Fast Path的worker_work_id与lease_fencing_token同时为空；Worker路径两者同时存在。
4. ExecutionAttempt按tenant_id + attempt_ref + event_seq追加事件；旧事件不可更新或删除。
5. 重试必须创建新attempt_ref；UNKNOWN先经M05 Receipt对账。
6. M11 HealthPlanVersion是用户正式健康计划，M04 TaskPlanVersion是内部执行计划，二者不得混同。
7. 不创建m00_agent_tasks、m00_execution_attempts、m00_task_checkpoints等第二套业务表。
8. 任何未批准扩展DDL不得进入迁移白名单。

### 2.4 验收条件

- M04五类逻辑对象均有唯一存储和Port映射；
- Checkpoint版本CAS、Hash、幂等、恢复和引用完整；
- 双Worker并发、旧fencing token、租约过期、崩溃恢复均有合成PG16证据；
- M05 Receipt、UNKNOWN与外部副作用边界通过Owner评审；
- PG16测试零SKIP，回滚验证通过。

### 2.5 审批栏

M04 Owner：待签  
M00 DEV05 Owner：待签  
M00数据库/迁移Owner：待签  
M05 Receipt Owner：待签  
QA/Security：待签  
正式CR链接：待创建/确认

---

## 3. M00-DEV05-ADR-01：Worker Lease与Worker DLQ

### 3.1 决策请求

确认M00 DEV05只负责通用异步工作领取、租约、Fencing、重试和Worker DLQ，不拥有AgentTask业务状态和Checkpoint正文。

### 3.2 候选状态机

- QUEUED → LEASED / CANCELLED / DEAD_LETTERED
- RETRY_WAIT → LEASED / CANCELLED / DEAD_LETTERED
- LEASED → QUEUED / RETRY_WAIT / WAITING / FINISHED / CANCELLED / DEAD_LETTERED
- WAITING → QUEUED / CANCELLED
- FINISHED、CANCELLED、DEAD_LETTERED为终态。

### 3.3 必须批准的技术规则

- work_id与task_id语义不同；
- lease与heartbeat以数据库时钟为准；
- Claim递增fencing_token与claim_attempt；
- state_version采用CAS；
- 离开LEASED必须清空worker_ref、lease_token、lease_until和heartbeat_at；
- WAITING/HANDOFF立即释放租约；
- WorkerDLQ不保存原始健康资料、payload正文、报告、Prompt或Token；
- Replay创建新work_id并保留source_dead_letter_ref；
- Worker不直接访问M04 Repository；
- 不承诺外部副作用exactly-once。

### 3.4 前置条件

DEV03/DEV04 PG16证据、M00 DEC-03/04批准、M04-CR-06批准、M05 Receipt合同批准、DEV05 40项验收零SKIP。任何前置条件未满足，保持HOLD。

### 3.5 审批栏

M00架构Owner：待签  
M00 DEV05 Owner：待签  
M04 Owner：待签  
M05 Owner：待签  
数据架构/QA/Security：待签  
正式ADR/CR编号：待M00 Owner分配

---

## 4. M01 AUTH03 Consent Compatibility CR草案

### 4.1 编号状态

正式CR编号尚未分配。M01 AUTH03与M00迁移Owner应先审阅本草案并分配正式编号。M01-AUTH03-COMPAT-01只是候选Decision ID，不是CR编号。

### 4.2 变更目的

在不破坏既有Consent/Grant历史语义的前提下，确定逻辑ConsentRecord与既有物理表之间的唯一兼容路线，并与AUTH04撤权epoch、事件传播、消费者ACK形成闭环。

### 4.3 强制前置证据

- m01_consents与m01_subject_grants真实只读Schema；
- 字段类型、NULL、默认值、约束、索引、触发器、RLS、GRANT；
- 行数与脱敏状态分布；
- Alembic heads及应用revision；
- 历史Grant来源、有效期、撤销语义和可追溯性；
- ConsentRecord逻辑字段与物理字段双向映射。

### 4.4 变更决议选项

由Owner在取得基线后选择，不预先指定：

1. 保留既有表并增量扩展；
2. 新Canonical表加兼容层；
3. 仅在确认不存在同名表且有完整回滚方案时新建Canonical表。

不得自动把Legacy Grant转换成ACTIVE Consent；不得创建同名表覆盖旧对象；不得在AUTH04撤权传播未验收前宣称完整撤权。

### 4.5 验收

- 旧表与候选Schema逐字段映射；
- 历史Grant来源和语义可追溯；
- Consent拒绝、撤销、epoch失效、旧Worker与缓存失效测试通过；
- 合成PG16迁移、回滚与权限验收通过；
- 真实旧库只读基线有Owner复核；
- 安全与隐私Owner批准。

### 4.6 审批栏

M01 AUTH03：待签  
M01 AUTH04：待签  
M00数据库/迁移：待签  
M02/M04/M05 ConsumerGuard：待签  
Security/Privacy：待签  
正式CR编号：待Owner分配

---

## 5. 生产业务Event CR模板

### 5.1 不能混淆的两层审批

M00-DEC-04只负责基础Event Envelope、Outbox/Inbox、投递与幂等边界；它不自动批准M01/M02/M04等业务事件。

当前明确出现的未注册业务事件示例：

| Event示例 | 候选源Owner | 当前状态 |
|---|---|---|
| consent.revoked | M01/AUTH04 | UNREGISTERED / CR_REQUIRED |
| fact.accepted | M02/FACT | UNREGISTERED / CR_REQUIRED |
| task.created | M04 | UNREGISTERED / CR_REQUIRED |

这些名称只用于指出目录缺口，不代表其Payload、版本或生产语义已确定。

### 5.2 每个业务Event必须提交

- event_type、schema_version；
- producer、aggregate_type、aggregate_id；
- aggregate_version与sequence_no生成责任；
- 最小payload字段与Schema；
- tenant/subject引用与隐私分类；
- 消费者、订阅状态和历史回填策略；
- event_id、consumer_name幂等键；
- Retry、DLQ、Replay权限和审计；
- 失效/撤权传播、消费者ACK和补偿；
- 正向、负向、重复投递、乱序和崩溃恢复测试；
- 源模块Owner与M00 DEV04 Owner签核。

没有源模块CR批准前，不得将业务事件加入生产allowlist。

---

## 6. M16 Retrieval ADR补充核对项

已有M16-RETRIEVAL-ADR-01候选提案。Owner需确认：

- 唯一Canonical入口为m16_retrieval_extensions.sql；
- retrieval_extensions.sql保持RETAIN_DISABLED_NO_EXECUTION；
- pgvector、pg_search/ParadeDB、中文Tokenizer、Embedding模型版本与维度均固定；
- RLS、tenant、knowledge release和revocation过滤通过；
- 递归查询深度、结果数、循环检测和超时有界；
- Recall、Precision、Latency/P95和回滚有真实合成证据；
- m16_knowledge_chunks、kg_nodes、kg_edges逐对象完成Legacy生命周期决议。

涉及表、索引、扩展版本、存储或迁移路径变化时，另提正式CR。

---

## 7. CR提交和变更冻结规则

1. 模块Owner确认变更范围与影响模块；
2. 分配正式CR/ADR编号；
3. 附当前基线Commit、变更文件清单和差异；
4. 附数据迁移、回滚、权限、隐私和安全分析；
5. 附自动化正向/负向测试；
6. 由QA、安全/隐私及受影响模块Owner审阅；
7. 批准后才可更新正式Registry、Manifest、Schema、SQL、Port/Event合同；
8. 更新Crosswalk、Change Impact Map和CI测试；
9. 独立复核后才能关闭相应P0-A阻断。

任何CR未批准，正式契约与DDL保持冻结；不得用本草案、GUC、空签名或CI作业成功代替审批。
