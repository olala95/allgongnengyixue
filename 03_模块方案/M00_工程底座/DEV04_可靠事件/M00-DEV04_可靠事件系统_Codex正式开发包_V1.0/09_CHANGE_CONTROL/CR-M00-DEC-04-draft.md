# CR 草案｜M00-DEC-04：Outbox / Inbox Event Contract 与幂等边界

状态：DRAFT / NOT APPROVED  
审批人：待指定  
适用范围：仅 M00 DEV04，不自动批准任何 M01/M02/M04 业务事件。

## 决策请求

批准或修改以下候选决策：
1. Event Envelope 字段及类型。
2. event_id、aggregate_version、sequence_no 的唯一性与生成责任。
3. 事件 payload 只允许最小对象引用/版本，禁止健康明文。
4. 事件类型和 Schema 版本采用显式注册表 allowlist。
5. Outbox + Inbox 基于 PostgreSQL 同库事务。
6. Publisher 将事件扇出为持久化 Inbox Delivery。
7. Inbox Receipt 唯一键为 consumer_name + event_id。
8. 消费者数据库副作用、Receipt、cursor、Delivery 完成状态原子提交。
9. 至少一次投递；不承诺端到端 exactly-once。
10. 事件顺序由聚合 owner 提供 sequence_no，M00 不代生成业务版本。
11. 未注册消费者、无订阅者、未知 Schema 版本的处理策略。
12. DLQ 状态、人工重放权限、审计要求。
13. 外部副作用禁止在 Inbox Handler 数据库事务内执行。

## 候选技术方案

详见：
- `03_CONTRACTS/event-envelope.schema.json`
- `04_DATA/additive-migration-plan.md`
- `05_STATE/`
- `07_TESTS/acceptance-matrix.csv`

## 必须明确的批准参数

- Claim lease duration:
- Publisher batch size:
- Consumer batch size:
- Max attempts:
- Backoff base / cap:
- Jitter:
- DLQ retention:
- Payload size cap:
- Event retention:
- Replay authorization:
- Subscription activation/backfill policy:

这些参数不得由 Codex自行定为生产值。测试可使用固定测试参数，但须与生产配置分离。

## 影响模块

M00、后续 M01/M02/M04/M05/M17，以及未来 M15A/M15B。当前 CR 不批准这些模块的业务事件或业务状态转换。

## 风险

- 重复投递不可避免，必须幂等。
- 事件顺序需要 producer 正确分配 sequence_no。
- 新消费者订阅历史事件需要明确 backfill。
- 外部副作用不在数据库事务保证范围内。
- 迁移时若旧 Outbox 非空且缺少 sequence_no，不能自动补号。

## 验收条件

DEV04-AT-01..28 全部达到批准标准；PG16 集成 0 SKIP；完整 CI 通过；安全负向测试零失败。
