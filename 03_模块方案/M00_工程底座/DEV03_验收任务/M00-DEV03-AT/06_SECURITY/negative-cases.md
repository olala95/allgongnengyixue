# 安全负向验收用例

| ID | 输入/故障 | 必须结果 |
|---|---|---|
| SEC-01 | 环境标为 staging/prod 启动当前候选应用 | 拒绝启动；错误无密钥泄露 |
| SEC-02 | `PN_DB_ENABLED=false` 请求迁移 | 拒绝迁移 |
| SEC-03 | PG URL 指向云主机/非约定 DB/非 dev03 用户 | 阻断执行，不连接、不迁移 |
| SEC-04 | 引入真实健康信息/报告夹具 | 拒绝接入并报告，使用合成替代 |
| SEC-05 | 日志/错误诱导打印连接密码、token、报告正文 | 日志脱敏；不能回显 |
| SEC-06 | 只提供离线 DDL 或 SQLite 用例 | 不认定 PG PASS |
| SEC-07 | PG 测试任一 SKIP | HOLD DEV04 |
| SEC-08 | 为通过测试修改 ready 200 | 阻断，ready 持续 fail-closed |
| SEC-09 | CI 失联/无授权触发 | CI 标 NOT_RUN/BLOCKED，HOLD DEV04 |
| SEC-10 | 原 OpenAPI 或 sandbox_mock 被更改 | FAIL/CR，不放行 |
| SEC-11 | 在保留数据的数据库调用 downgrade base | 禁止；只允许一次性 CI/明确可丢弃库 |
| SEC-12 | Slice0 存在额外2个 PG 用例但仅跑原7项 | 不接受；必须跑全部已收集 PG |
| SEC-13 | 新增业务表或重写已存在的 `s0_0002` | 停止并提 CR |
| SEC-14 | `pytest` 合格但将 69 个测试误写成 69 个功能 | 交付判定失败，纠正范围 |
