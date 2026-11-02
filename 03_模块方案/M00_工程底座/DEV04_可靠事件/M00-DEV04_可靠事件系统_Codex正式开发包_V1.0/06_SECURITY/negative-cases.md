# 必须通过的负向安全用例

1. 未注册 event_type：拒绝，不写 Outbox。
2. 未支持 schema_version：拒绝或进入受控 DLQ，不执行 handler。
3. payload 多余字段：拒绝。
4. payload 包含 `patient_name`、`id_card`、`diagnosis_text`、`report_text`、`access_token` 等敏感键：拒绝测试夹具；生产不得依赖字符串扫描代替 Schema allowlist。
5. payload 超过批准大小：拒绝。
6. 无可信 producer：拒绝。
7. 无订阅者：不允许静默 PUBLISHED。
8. 同一 event_id 不同 payload：冲突，不覆盖原事件。
9. 同一 consumer/event 重复投递：handler 仅一次。
10. 旧 claim_token 完成新 Claim：拒绝。
11. sequence gap：不推进 cursor。
12. stale sequence：不执行副作用。
13. permanent error：不重试。
14. transient error：有限重试。
15. retry budget 耗尽：进入 DLQ。
16. 未提供 operator_ref / reason / audit adapter：Replay 拒绝。
17. 外部状态未知：Replay 拒绝。
18. 生产环境配置启用 synthetic replay：启动/操作拒绝。
19. 数据库不可用：不伪报发布/消费成功。
20. 日志中不得出现连接串密码、Token、payload 明文。
