# Outbox 状态机（候选）

## 状态

- PENDING：等待 Publisher 领取，且 available_at <= now。
- CLAIMED：被某 Publisher 使用 claim_token + claim_until 短期领取。
- PUBLISHED：已在同一事务中创建所有订阅者的 Inbox Delivery。
- FAILED：永久失败或超过批准重试预算，且已关联 DLQ。

## 合法迁移

- PENDING → CLAIMED
- CLAIMED → PUBLISHED
- CLAIMED → PENDING（可重试错误或 Claim 过期）
- CLAIMED → FAILED（不可重试错误或达到预算）
- FAILED → PENDING（仅经受控人工 Replay；追加 DLQ Action，attempt/replay 记录保留）

## 原子性

Publisher fan-out 事务必须同时：
1. 校验当前 claim_token 和 claim_until。
2. 校验 event type/schema version。
3. 读取静态订阅注册表。
4. 插入每个 consumer 的 Inbox Delivery（唯一约束去重）。
5. 将 Outbox 设为 PUBLISHED。
6. 提交。

任何一步失败则整个 fan-out 事务回滚。若无订阅者，不得静默标记 PUBLISHED；按批准策略 FAILED + DLQ 或配置阻断。

## Claim 规则

- 使用 SELECT ... FOR UPDATE SKIP LOCKED 或经过 PG16 并发测试的等效方案。
- Claim 事务只做短数据库操作，不执行 handler、不调用网络。
- claim_token 每次领取重新生成；旧 token 不能完成或释放新 Claim。
- claim_until 过期可重新领取。
- 不在 DEV04 实现通用 Worker heartbeat。
