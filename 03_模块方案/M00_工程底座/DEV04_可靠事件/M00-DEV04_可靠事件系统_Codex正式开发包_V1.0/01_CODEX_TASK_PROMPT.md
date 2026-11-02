# Codex 执行指令｜M00-DEV04

你现在只处理 `M00-DEV04：Outbox / Inbox 可靠事件系统`。你不是在重写 M00，也不是在开发业务 Agent。

## A. 不可违反的总规则

1. 所有测试数据仅使用完全合成的虚拟事件。
2. 不连接生产数据库、阿里云旧 PHP 商城数据库、真实健康档案、真实报告、真实模型、真实支付或厨房系统。
3. 不推送 GitHub、不创建 PR、不触发远端写操作，除非用户另行明确授权。
4. 不修改原候选 OpenAPI 文件，不改写 `sandbox_mock/`。
5. 不创建第二套事件总线，不引入 Kafka/RabbitMQ/Redis/Celery/Temporal。
6. 不开发 M01、M02/HFG、M04、M05、M17 业务功能。
7. 不把 DEV04 的短事务 Claim 发展成 DEV05 的通用 Worker Runtime。
8. 未批准的 Schema、DDL、错误码、重试预算、租约参数只能作为候选，不得自行冻结。
9. 不以 SQLite 代替 PostgreSQL 16 集成验收。
10. 不得声称 exactly-once；目标是 at-least-once delivery + 数据库消费者副作用事务幂等。

## B. 第一轮：只读识别，禁止修改

首先确认：

- 仓库根目录、分支、HEAD Commit、`git status`。
- README、Python 版本、依赖锁、SQLAlchemy/Alembic 版本。
- 全部 Alembic revisions、当前 revision、所有 heads。
- Outbox、Inbox、Idempotency ORM 模型和迁移 DDL。
- `m00_outbox_events`、`m00_inbox_receipts`、`m00_idempotency_records` 的真实表结构、索引、约束和行数。
- 是否存在 `s0_0002`、`m00_audit_events`、M01/M04 候选表。
- DEV03-AT 的真实 PostgreSQL 16 执行报告、CI Run、PG 测试 PASS/FAIL/SKIP 数量。
- 当前契约文件 SHA256；原文件只读。
- 当前是否有 Outbox / Inbox 数据。不得清空或重置。

输出 `DEV04_BASELINE_REPORT.md`，包含实际版本、迁移链、表结构、数据量、已有能力、差距、拟修改文件白名单、回滚计划和阻塞项。

### G1：DEV03 前置门禁

只有取得可核验的 DEV03 放行证据，才可进入真实 DEV04 集成实现。证据至少包括：

- PostgreSQL 16 真实连接与版本核验。
- 当前所有 PG 集成测试 100% PASS、0 SKIP、0 FAIL。
- Alembic upgrade 与 `alembic check` 通过。
- Ruff 通过。
- 完整回归通过。
- CI 真实运行成功，保留 Run ID/链接与日志。
- 现有安全默认和业务 API 阻断保持有效。

如果只有原始 7 项 PG 测试或 Slice0 增量 9 项测试的离线说明，而没有当前仓库的真实执行证据，必须 `BLOCKED_G1`。

### G2：DEC-03 / DEC-04 签核门禁

检查仓库中是否有正式批准的：

- M00-DEC-03：数据库锁、Claim、租约、退避与重试策略。
- M00-DEC-04：Event Envelope、事件 Schema、订阅/投递语义、幂等范围和外部副作用边界。

若没有正式签核证据：
- 可以完善候选 ADR/CR 和纯单元测试；
- 可以输出实施计划与 DDL diff；
- 不得执行 Alembic migration；
- 不得启用 Publisher/Consumer 真实数据库运行；
- 不得把候选 Schema 写入正式契约目录。

本包中的候选设计不得被视为批准。

## C. 第二轮：批准后实施

只有 G1/G2/G3 均通过，且文件白名单得到确认，才实施以下功能。

### DEV04-01 Event Contract
- 统一 Event Envelope。
- 事件类型必须注册；Schema 版本明确。
- 严格校验 payload；额外字段拒绝。
- 每个事件有稳定 event_id、producer、aggregate、aggregate_version、sequence_no、occurred_at、trace/correlation/causation 引用。
- `sequence_no` 由权威聚合拥有者在业务事务内分配；M00 不替业务模块生成聚合版本。
- 事件 payload 仅放最小必要对象引用/版本，不放健康明文、报告原文、姓名、身份证、Token 或完整对话。

### DEV04-02 Outbox 原子写入
- 提供事务内 `append_event()` 服务。
- 业务状态变更和 Outbox Event 必须由调用方在同一个 Unit of Work/Session 中提交。
- 事务回滚时事件必须一起回滚。
- 事件 ID 在重试时保持稳定。
- 禁止通过独立 HTTP 请求先写业务、再写事件。

### DEV04-03 Publisher
- PostgreSQL `FOR UPDATE SKIP LOCKED` 或经实测等效机制。
- 多 Publisher 并发时不得重复扇出。
- 使用短事务 Claim，不实现 DEV05 通用 Worker/Heartbeat。
- Claim 过期后可重新领取。
- Inbox Delivery 插入与 Outbox 标记 PUBLISHED 必须在同一事务内。
- 每个事件仅投递给代码注册表中明确订阅的消费者。
- 无订阅者、未知事件类型、未知 Schema 版本不得静默丢弃；按已批准错误策略拒绝或进入 DLQ。

### DEV04-04 Inbox Delivery / Consumer
- 建立持久化 Inbox Delivery。
- 唯一约束至少覆盖 `(consumer_name, event_id)`。
- Consumer Handler 必须在事务内执行。
- Receipt、业务数据库副作用、Delivery 完成状态在同一事务中提交。
- 同事件重复投递不得重复产生数据库副作用。
- 消费者只能读权威对象引用，不得把事件 payload 当成业务真相。
- Handler 不得在事务内进行外部网络调用。

### DEV04-05 顺序与版本保护
- 使用聚合 `sequence_no` 保序；按消费者/聚合保存处理游标。
- 旧序号不得覆盖新状态。
- 序号缺口不得跳过；进入等待/重试或经批准的人工处理。
- 同一个 aggregate_version 可对应多个事件，必须依赖 sequence_no 区分事件顺序。
- 旧数据中没有 sequence_no 的事件，不得猜测顺序；若旧 Outbox 表非空且缺少可安全映射的序号，停止并提交 CR。

### DEV04-06 Retry / DLQ / Replay
- 错误必须分类为 retryable / non-retryable。
- 有界指数退避 + jitter；参数来自批准配置。
- 达到最大次数进入 DLQ。
- DLQ 保存事件引用、失败原因码、尝试次数、时间、责任状态，不复制敏感 payload。
- 人工重放必须有可信操作者引用、原因、审计回执。
- 没有 M01 身份适配器/DEV06 审计能力时，生产重放入口必须关闭；仅可在合成测试环境使用测试操作者。
- 外部副作用状态未知时禁止盲目重放。

## D. 数据库与迁移约束

1. 只做增量 Alembic migration，不重建 DEV03 表。
2. 保留 `m00_outbox_events`、`m00_inbox_receipts`、`m00_idempotency_records` 的既有主键和数据。
3. 保留已有 `m00_inbox_receipts` 作为成功消费回执；如需新增 Delivery Queue，新增独立表，不改变 receipt 语义。
4. Slice0 候选表不得删除、重命名、改义或作为 DEV04 的前置业务依赖。
5. 迁移前检查 Outbox/Inbox 现存行。若存在旧事件、FAILED 状态、缺少 sequence_no 的待投递事件，先输出数据影响报告；未经 CR 不得自动补序号、重放、清空或迁移状态。
6. 不执行破坏性 downgrade。回滚演练只允许在明确可销毁的一次性 PG16 数据库/CI service。
7. 迁移应支持空库升级、从当前合法 head 升级、重复执行检查、schema diff 和可恢复部署。
8. 所有数据库表、索引、约束、状态枚举必须有 ORM 与 migration 一致性测试。

## E. 必须交付的代码能力

- Event Envelope Pydantic Schema。
- Event Type / Schema Registry（第一版可用代码注册表，不擅自增加数据库 registry）。
- Outbox Repository / append_event service。
- Publisher claim + fan-out service。
- Inbox Delivery Repository。
- Consumer registry / handler protocol。
- Inbox receipt transactional processor。
- Aggregate sequence cursor。
- Retry policy。
- DLQ repository / operator replay service（默认关闭生产操作）。
- 统一错误码。
- 结构化日志字段与脱敏。
- Alembic 增量迁移。
- 单元、契约、PG16 集成、并发、故障注入和回归测试。
- README / 运维说明 / ADR / CR / 执行报告。

## F. 验收与结果报告

使用 `07_TESTS/acceptance-matrix.csv` 中所有用例。每项只能标记：
`PASS / FAIL / BLOCKED / SKIP / NOT_RUN`。

PASS 必须有命令、退出码、测试报告或数据库断言。SKIP 不算通过。

最后输出：
- `DEV04_BASELINE_REPORT.md`
- `DEV04_IMPLEMENTATION_REPORT.md`
- `DEV04_ACCEPTANCE_REPORT.md`
- Migration diff 与最终 revision
- 测试日志和 CI 证据
- 修改文件清单
- Commit SHA（如有）
- 未解决问题与 HOLD/RELEASE 建议

**没有完成全部 P0 验收，不得宣布 DEV04 完成，不得进入 DEV05。**
