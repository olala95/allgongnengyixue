# DEV04 增量迁移候选方案（不得未经批准直接执行）

## 原则

- 只追加新 Alembic revision。
- 不原地修改旧 revision。
- 不删除、不重建 DEV03 三张基础表。
- 不清空历史 Outbox/Inbox。
- Slice0 候选业务表原样保留。
- 迁移前做数据预检；有历史待投递数据且无法安全解释时，先 CR。

## 候选扩展

### A. 扩展 `m00_outbox_events`

候选新增字段：
- `producer` VARCHAR(80)
- `sequence_no` BIGINT NULL（旧记录允许 NULL；新写入服务必须要求正整数）
- `occurred_at` TIMESTAMPTZ
- `available_at` TIMESTAMPTZ
- `claim_owner` VARCHAR(100) NULL
- `claim_token` UUID NULL
- `claim_until` TIMESTAMPTZ NULL
- `last_error_code` VARCHAR(80) NULL
- `last_error_at` TIMESTAMPTZ NULL
- `correlation_id` VARCHAR(120) NULL
- `causation_id` VARCHAR(120) NULL
- `trace_id` VARCHAR(120) NULL
- `replay_count` INTEGER NOT NULL DEFAULT 0

保留已有 `event_id`、`event_type`、`schema_version`、aggregate 字段、payload、status、attempt_count、created_at、published_at 和原有唯一约束。

候选状态仍可兼容现有 CHECK：
- PENDING：可领取
- CLAIMED：已被 Publisher 短租约领取
- PUBLISHED：已完成 Inbox 扇出
- FAILED：永久失败/超过预算，已关联 DLQ

可重试失败不需要永久状态；回到 PENDING 并设置未来 `available_at`。Claim 过期可由下一轮 Publisher 重新领取。

### B. 新建 `m00_inbox_deliveries`

候选字段：
- delivery_id UUID PK
- consumer_name VARCHAR(100)
- event_id UUID FK → m00_outbox_events.event_id（RESTRICT）
- status：PENDING / CLAIMED / PROCESSED / FAILED
- attempt_count INTEGER
- available_at TIMESTAMPTZ
- claim_owner VARCHAR(100) NULL
- claim_token UUID NULL
- claim_until TIMESTAMPTZ NULL
- last_error_code VARCHAR(80) NULL
- created_at / processed_at TIMESTAMPTZ

约束：
- UNIQUE(consumer_name, event_id)
- attempt_count >= 0
- claim fields 之间一致性检查
- claimable、expired claim 查询索引

### C. 保留 `m00_inbox_receipts`

原表继续作为“成功消费回执”：
- 不改 PK 语义。
- 不允许失败消费先写 Receipt。
- Receipt 与消费者业务数据库副作用、Delivery PROCESSED 在同一事务内提交。
- 重复消息命中唯一 Receipt 后不得再次执行 handler。

### D. 新建 `m00_inbox_cursors`

候选字段：
- consumer_name
- aggregate_type
- aggregate_id
- last_sequence_no BIGINT
- updated_at

PK：consumer_name + aggregate_type + aggregate_id。

用途仅为事件消费顺序游标，不是业务聚合状态。sequence_no 由事件生产方在权威业务事务中分配；M00 不替业务模块生成业务版本。

### E. 新建 `m00_dead_letters`

候选字段：
- dead_letter_id UUID PK
- source_kind：OUTBOX / INBOX_DELIVERY
- source_id UUID
- event_id UUID FK → outbox
- consumer_name NULLABLE
- reason_code
- attempt_count
- status：OPEN / ASSIGNED / REPLAYED / RESOLVED
- assigned_to NULLABLE
- first_failed_at / last_failed_at
- replay_count
- created_at / updated_at

不复制 payload；通过 event_id 回查受控事件记录。

### F. 新建 `m00_dead_letter_actions`

追加式操作记录：
- action_id UUID PK
- dead_letter_id FK
- action：ASSIGN / REPLAY / RESOLVE / REJECT_REPLAY
- actor_ref
- reason
- occurred_at
- metadata_safe JSONB

禁止 UPDATE/DELETE 普通历史动作。此表只记录 DLQ 操作，不替代 DEV06 通用审计。

## 顺序保护

- 新事件必须提供正整数 sequence_no。
- 每个 aggregate 的 sequence_no 单调递增。
- 建议唯一索引：(aggregate_type, aggregate_id, sequence_no) WHERE sequence_no IS NOT NULL。
- 同一 aggregate_version 可以包含多个事件，靠 sequence_no 排序。
- Consumer cursor 只在 handler 与 receipt 同事务成功时前进。
- sequence_no > last_sequence_no + 1：缺口，等待/有限重试，不可跳过。
- sequence_no <= last_sequence_no：重复/陈旧，依据 receipt 与批准策略处理，不可执行副作用。
- 旧事件缺 sequence_no 时，不得根据 created_at 或 UUID 猜测补号。

## 迁移预检停止条件

以下任一情况必须停止迁移并提交 CR：
- 当前 Outbox 非空且存在 PENDING/FAILED 旧事件。
- 旧事件缺少可验证的聚合顺序。
- 当前 Inbox 有无法映射的处理中记录。
- 当前 migration chain 存在多 heads 或未知分支。
- 现有表结构与 ORM/migration 不一致。
- 发现非合成/生产数据。
- DEV03 没有真实验收放行证据。

## 回滚

不得在含需保留数据的库上执行 destructive downgrade。优先使用一次性 PG16 数据库验证迁移；回滚脚本只在 disposable CI/test database 运行。
