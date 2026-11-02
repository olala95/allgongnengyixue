# ADR 草案｜M00-DEV04 可靠事件管道

状态：PROPOSED / NOT APPROVED

## 背景

DEV03 目前提供最小 Outbox、Inbox Receipt 与 Idempotency 表，但没有真实 Publisher/Consumer 运行能力。后续 M01、M02/HFG、M04、M17 等模块需要跨模块可靠通知。

## 决策候选

采用 PostgreSQL 作为首期事件持久化和投递协调基础：
- Outbox 与业务写入同事务。
- Publisher 使用 `FOR UPDATE SKIP LOCKED` 短事务领取。
- Publisher 在同一事务内创建 Inbox Delivery 并标记 Outbox PUBLISHED。
- Consumer 使用持久化 Delivery、短租约和 claim token。
- Handler 的数据库副作用、Inbox Receipt、聚合 cursor 与 Delivery PROCESSED 同事务。
- Retry 有界，失败进入 DLQ。
- 人工 Replay 必须可信操作者 + 原因 + 审计。
- 只提供内部服务接口，不开放公网事件 API。

## 为什么首期不引入消息中间件

当前为模块化单体、单 PostgreSQL 权威事务边界；引入 Kafka/RabbitMQ 会增加运维和跨系统一致性复杂度。未来吞吐、隔离或多服务需求出现时，另行 CR 评估。

## 不承诺

- 不承诺端到端 exactly-once。
- 不承诺数据库事务覆盖外部网络副作用。
- 不替业务模块决定状态机、授权或健康事实语义。
- 不自动处理历史事件 backfill。

## 后果

优点：依赖少、事务边界清晰、可用 PG16 集成测试。  
代价：事件吞吐受 PostgreSQL 读写与轮询影响；需治理表膨胀、索引、保留和归档；跨服务扩展时需重新评估。

## 签核

- Architecture Owner:
- Technical Owner:
- Security/Privacy Owner:
- Date:
