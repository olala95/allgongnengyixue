# P0-C业务事件候选目录与CR拆分表 V0.1

状态：CANDIDATE_EVENT_INVENTORY / NOT_REGISTERED / CR_REQUIRED  
适用：P0-C跨模块依赖失效与安全挂起联动

## 1. 机器目录

候选事件目录文件：`p0c_business_event_candidates.json`。

该文件从P0-C第4节提取15个候选事件及其最小Payload字段。所有事件当前：
- schema_version=null；
- payload_schema_ref=null；
- consumer_candidates=[]；
- consumer_inventory_status=NOT_SCANNED；
- event_approval_status=PENDING_CR；
- execution_status=NOT_RUN。

它不是DEV04正式Event Catalog，不得加入生产allowlist。

## 2. 15个候选业务事件

| # | Event Type | 源Owner | 候选权威来源 |
|---:|---|---|---|
| 1 | m01.authorization.barrier_raised | M01/AUTH04 | authorization_barriers / cancellation_signals |
| 2 | m01.consent.revoked | M01/AUTH03/AUTH04 | consents / revocation propagation |
| 3 | m01.authorization.scope_changed | M01/AUTH02/AUTH03 | relationship / eligibility / policy / scope |
| 4 | m02.fact.lifecycle_changed | M02/FACT01/FACT02 | fact_lifecycle_events / fact_heads |
| 5 | m02.fact.conflict_changed | M02/FACT04 | conflict_tickets / members / decisions |
| 6 | m08.rule.release_published | M08 | rule_releases / seals |
| 7 | m08.rule.release_revoked | M08 | release_revocations |
| 8 | m16.knowledge.release_published | M16 | knowledge_releases / seals |
| 9 | m16.knowledge.release_revoked | M16 | release_revocations |
| 10 | m16.evidence.source_withdrawn | M16 | evidence_sources / curation / revocation |
| 11 | m17.credential.revoked | M17 | credential_revocations |
| 12 | m17.review_decision.revoked | M17 | decision_revocations |
| 13 | m05.server.paused | M05 | Server Registry manifest |
| 14 | m05.tool_binding.revoked | M05 | ToolBinding manifest |
| 15 | m04.capability.release_changed | M04 Registry Owner | Domain/Analysis Capability manifest |

## 3. CR拆分原则

事件CR必须由权威源Owner提出。可按同一模块、同一版本变更批次合并，但不得由M00代替源Owner定义业务语义。

| 源模块/切片 | 事件数 | 需要确认 |
|---|---:|---|
| M01 AUTH02/AUTH03/AUTH04 | 3 | 主体/授权/撤权语义、epoch、scope及最后Sink屏障 |
| M02 FACT01/FACT02/FACT04 | 2 | 事实生命周期、资格、冲突票据和版本 |
| M08 | 2 | 规则发布/撤回、release hash及高水位 |
| M16 | 3 | 知识/图发布、撤回、来源撤销和检索过滤 |
| M17 | 2 | 专业资质/专业决定撤销与计划绑定 |
| M05 | 2 | Server暂停、ToolBinding撤回、在途UNKNOWN处理 |
| M04 | 1 | Capability版本发布/撤回及任务依赖失效 |
| M00 DEV04 | 15项公共基础 | Envelope、Schema注册、Outbox/Inbox、消费者白名单、幂等、DLQ和回放；不批准业务Payload本身 |

## 4. 每个Event CR必须补齐的字段

- event_type与schema_version；
- source_owner、producer、aggregate_type、aggregate_id；
- aggregate_version、sequence_no的生成与比较范围；
- 最小Payload字段、类型、必填/可空、隐私分类；
- payload_schema_ref与兼容/弃用策略；
- source transaction与Outbox原子性；
- consumer_name、订阅状态、Owner ReadPort和重建策略；
- event_id幂等、乱序、版本缺口和重复投递处理；
- Retry/DLQ/Replay授权与审计；
- 撤权/失效传播、消费者ACK和补偿；
- 正向、负向、崩溃、乱序、隐私和跨租户测试；
- 源模块Owner、M00 DEV04 Owner、消费者Owner、QA/Security签核。

## 5. 全局安全约束

- Event只包含必要opaque refs、版本、hash、受控scope和控制元数据；
- 不包含姓名、电话、完整健康报告、诊断叙述、完整药物明文、Prompt、Token或密钥；
- 源Owner业务状态与Outbox同事务提交；
- Consumer按consumer_name + event_id幂等；
- 同一aggregate只在自己的version/sequence域内排序；
- 未知Schema、来源身份不可信或Payload越权时BLOCKED/DLQ；
- Event Handler事务内外部网络调用数必须为0；
- 安全关键动作执行前必须重新读取当前源Owner状态，事件通知不能替代授权/事实/规则重验。

## 6. M00与业务Owner审批边界

M00 DEV04可以批准公共Envelope、可靠投递、幂等、订阅、DLQ和回放合同；但M00不能替M01/M02/M08/M16/M17/M05/M04批准业务事件语义。业务事件必须先取得源Owner CR，再由M00完成目录注册和基础设施验收。

## 7. 当前状态

15个事件均为候选未注册；消费者目录尚未全量盘点；没有PG16、DEV04、跨模块E2E或撤权传播实测。任何候选Event不得被当作已存在的生产API。
