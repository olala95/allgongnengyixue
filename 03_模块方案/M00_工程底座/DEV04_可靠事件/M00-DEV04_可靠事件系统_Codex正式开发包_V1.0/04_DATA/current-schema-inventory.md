# DEV04 当前数据库结构核对清单

此文件不是对当前仓库的断言。Codex 必须从实际仓库和实际隔离 PG16 数据库获取结果。

## 已知原始 DEV03 模型

`m00_outbox_events`：
- event_id UUID PK
- event_type
- schema_version
- aggregate_type
- aggregate_id
- aggregate_version
- payload JSONB
- status（当前约束：PENDING / PUBLISHED / FAILED）
- attempt_count
- created_at
- published_at
- 唯一约束：aggregate_type + aggregate_id + aggregate_version + event_type
- pending 索引

`m00_inbox_receipts`：
- consumer_name
- event_id
- processed_at
- PK：consumer_name + event_id

`m00_idempotency_records`：
- scope
- key
- request_hash
- state
- created_at
- updated_at
- PK：scope + key

## 已知 Slice0 候选增量

`m00_0001` 后存在候选 `s0_0002`，新增：
- m01_subject_grants
- m01_consents
- m04_intake_sessions
- m04_agent_tasks
- m04_task_checkpoints
- m00_audit_events

该迁移属于合成候选增量，不等于正式 M01/M04 冻结。DEV04 不得修改或依赖这些业务候选表。

## 必须输出的实际核验

- `alembic heads`、`alembic current`、`alembic history`
- 所有 migration revision/down_revision
- ORM metadata 表名与实际 PG `information_schema` 对照
- 表、索引、约束、数据行数
- Outbox 各 status 数量
- Outbox 是否存在无 sequence_no 的历史待投递记录
- Inbox receipts 数量与重复性
- Idempotency 记录状态分布
- 当前数据库是否明确为可丢弃的 DEV04 测试库

任何真实业务数据或生产连接迹象：立即停止。
