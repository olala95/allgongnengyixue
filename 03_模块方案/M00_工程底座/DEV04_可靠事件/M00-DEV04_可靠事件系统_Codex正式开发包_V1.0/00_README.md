# M00-DEV04｜Outbox / Inbox 可靠事件系统

版本：V1.0  
交付类型：Codex 正式开发包（含候选架构决策与实施门禁）  
前置阶段：M00-DEV03-AT  
目标：PostgreSQL 16 上的可靠事件写入、投递、消费、幂等、顺序保护、重试与死信治理。

## 重要状态声明

本包是工程执行规格，不代表 M00-DEC-03 / M00-DEC-04 已批准，也不代表 DEV03 已通过真实验收。

**Codex 必须先执行只读基线检查。** 如果 DEV03 缺少真实 PostgreSQL 16 放行证据，或 M00-DEC-03 / M00-DEC-04 没有签核证据，Codex 必须停止在设计/CR 阶段，不得执行数据库迁移或合并运行时代码。

所有数据必须是完全合成的虚拟事件。禁止使用真实用户、真实健康资料、真实报告、真实支付、真实厨房或生产数据库。

## 文件导航

- `01_CODEX_TASK_PROMPT.md`：Codex 总任务指令，先只读、再按门禁实施。
- `02_SCOPE_AND_GATES.md`：范围、非目标、前置门禁和文件修改白名单。
- `03_CONTRACTS/`：事件 Envelope、候选事件目录、错误码、订阅注册示例。
- `04_DATA/`：现有结构核对要求、增量迁移方案、候选 DDL（不得直接执行）。
- `05_STATE/`：Outbox、Inbox Delivery、DLQ 状态机。
- `06_SECURITY/`：威胁模型与负向安全测试。
- `07_TESTS/`：测试清单、合成夹具、验收矩阵。
- `08_EVIDENCE/`：Codex 最终执行报告模板。
- `09_CHANGE_CONTROL/`：M00-DEC-04 CR 草案与 ADR 草案。

## 事件系统的实现边界

1. 使用 PostgreSQL Outbox + Inbox；首期不引入 Kafka、RabbitMQ、Redis、Celery、Temporal 或 Kubernetes。
2. Outbox 业务记录与事件记录必须在同一数据库事务提交。
3. Publisher 只负责将 Outbox 事件可靠扇出到已登记的 Inbox Delivery，不直接执行业务处理。
4. Inbox Handler 的数据库业务副作用、Inbox Receipt 和 Delivery 完成状态必须在同一事务中提交。
5. 事件至少一次投递；数据库消费者副作用通过事务 + 唯一 Receipt 实现幂等。不得宣称端到端 exactly-once。
6. DEV04 只实现事件管道所需的短事务 Claim/Lease；通用 Worker Runtime、Heartbeat、Checkpoint 属于 DEV05。
7. 消费者不得在数据库事务中调用外部网络、支付、模型、OCR、厨房或通知服务。外部副作用必须由后续受控工具/任务模块处理。
8. 不创建 M01/M02/M04 业务状态机，不开放业务 HTTP API，不把健康明文放进事件载荷。

## 版本继承

当前已知存在两种源码包形态：

- DEV03 原始包：迁移 `m00_0001`，基础表 `m00_outbox_events`、`m00_inbox_receipts`、`m00_idempotency_records`。
- Slice0 候选增量包：在 `m00_0001` 后增加 `s0_0002`，其中包含 M01/M04/M00 审计候选表。此增量不能自动视为已批准。

Codex 必须从实际仓库读取 Alembic heads、迁移文件、ORM metadata、表结构和数据量，不能根据本包猜测当前版本。

## 推荐执行顺序

G0 仓库与分支识别 → G1 DEV03 放行证据 → G2 DEC-03/DEC-04 签核 → G3 数据库迁移预检 → G4 文件白名单批准 → 实现 → PostgreSQL 16 验收 → CI → 独立复核。

任一门禁未满足：标记 `BLOCKED` 或 `HOLD DEV04`，不得把 SKIP / NOT_RUN 写成 PASS。
