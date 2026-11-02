# 验收门禁：PASS / FAIL / BLOCKED / SKIP / NOT_RUN / BLOCKED_FOR_PRODUCTION

## 状态语义
- PASS：真实执行，退出码与断言/日志可复查。
- FAIL：已执行，结果不符合断言。
- BLOCKED：依赖/权限/环境阻断；不可算 PASS。
- SKIP：测试被跳过；关键 PG 用例若 SKIP 则不能 RELEASE。
- NOT_RUN：没有执行；必须如实写明。
- BLOCKED_FOR_PRODUCTION：独立生产门禁尚未完成（例如 AUTH/专业审核），不与测试环境 PG 门禁混淆。

## 逻辑门禁
必须同时满足：
1. 当前仓库基线被识别并记录，不存在未裁决的关键 Schema/契约冲突。
2. PG server_version_num 对应 PostgreSQL16，目标独立且可丢弃。
3. `upgrade head`、`db_check.py` 和 Alembic 实际 schema 均通过；CI 一次性库 downgrade/re-upgrade 通过。
4. `pytest --collect-only -m pg` 收集到的所有 PG 用例：PASSED == collected，FAILED == SKIPPED == XFAILED == 0（任何预期失败不能暗作通过）。
5. 非 PG、全量 pytest、compileall、合同校验、Ruff、alembic check 全部通过。
6. GitHub Actions `dev03.yml` 真实成功，run_id 和 commit 可复查。
7. 原 OpenAPI 哈希不变、sandbox Mock 不变、ready fail-closed、禁止生产与真实个人资料均成立。
8. 技术验收人与执行人（可以是不同人员；不能 AI 自批）完成签字/确认。

输出 `RELEASE DEV04` 仅表示下一候选切片可开发；**不表示 M00 全部完成、M01/M02 可处理真实数据、P0 冻结或生产上线**。
