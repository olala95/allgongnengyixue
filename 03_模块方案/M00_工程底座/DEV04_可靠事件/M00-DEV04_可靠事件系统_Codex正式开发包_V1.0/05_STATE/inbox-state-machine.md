# Inbox Delivery / Receipt 状态机（候选）

## Delivery 状态

- PENDING：等待消费。
- CLAIMED：消费者短租约领取。
- PROCESSED：handler、Receipt、数据库副作用同事务提交成功。
- FAILED：永久失败或超过批准重试预算，关联 DLQ。

可重试错误将状态从 CLAIMED 返回 PENDING，并设置未来 available_at。达到最大尝试次数后进入 FAILED。

## 消费事务

1. Claim Delivery（短事务，生成 claim_token，增加 attempt_count）。
2. 开始消费事务并锁定 Delivery。
3. 验证 claim_token 未过期。
4. 查询 `(consumer_name,event_id)` Receipt。
5. 若 Receipt 已存在，不再运行 handler；将 Delivery 规范化为 PROCESSED。
6. 校验 consumer aggregate cursor / sequence_no。
7. 执行仅数据库内的 handler。
8. 插入 Inbox Receipt。
9. 推进 aggregate cursor。
10. 将 Delivery 设为 PROCESSED。
11. 同一事务提交。

若 7–10 任一步失败，业务副作用、Receipt、cursor 和 PROCESSED 更新必须一起回滚。失败状态与 retry schedule 在独立恢复事务中记录。

## 顺序规则

- sequence_no 必须由聚合 owner 产生，M00 不生成业务版本。
- sequence_no = cursor + 1：允许处理。
- sequence_no > cursor + 1：缺口，等待/有限重试，不可越过。
- sequence_no <= cursor：必须结合 Receipt 判断为已处理重复或陈旧事件，不得重新执行副作用。
- 新订阅者的 start cursor/backfill 需独立 CR；不自动把历史事件投递给新订阅者。
