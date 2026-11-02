# Dead Letter Queue 状态机（候选）

状态：
- OPEN：待处理。
- ASSIGNED：已分派负责人。
- REPLAYED：已授权重新投递。
- RESOLVED：已核对并关闭。

合法动作：
- OPEN → ASSIGNED：记录操作者和分派原因。
- OPEN / ASSIGNED → REPLAYED：必须通过可信操作者、明确原因和审计适配器。
- OPEN / ASSIGNED → RESOLVED：记录解决依据，不代表原业务事实被修改。
- REPLAYED → OPEN：若再次失败，更新失败快照并追加 Action 历史。

重放约束：
- 不提供公共 HTTP Replay API。
- 无 M01 身份适配器/DEV06 审计能力时生产 Replay 默认关闭。
- 测试环境可使用固定的 synthetic operator fixture。
- Replay 不能绕过 Schema、授权、版本、幂等检查。
- 若外部副作用状态未知，禁止盲目 Replay；先由业务 owner 对账。
- 不删除 DLQ 记录，不覆盖 Action 历史。
