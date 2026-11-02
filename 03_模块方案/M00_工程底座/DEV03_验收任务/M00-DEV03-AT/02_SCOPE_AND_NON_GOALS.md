# 范围、白名单和不变式

## 本轮 IN SCOPE
- DEV03 的 PG16 真实连接、迁移版本/DDL、ORM 漂移、事务回滚、PG 集成测试、连接池、应用 health、静态检查、CI 复现性。
- 识别当前仓库是否继承 Slice0 `s0_0002`；仅测试其当前候选增量的真实数据库兼容性，不做身份/Agent 业务扩展。
- 如发现可复现 DEV03 缺陷，允许在 DEV03 文件范围内最小修复并完整回归。

## 可条件修改（先列清单、再修复）
- `backend/src/nutrition_agent/db.py`, `settings.py`, `models.py`：仅 DEV03 DB 连接、事务、配置保护。
- `migrations/**`, `backend/tests/test_dev03_database.py`, `backend/tests/test_dev03_pg_integration.py`：仅已知 DEV03 迁移/PG 验收缺陷；任何迁移涉及字段表变更需 CR；现有 `s0_0002` 不得无授权改动。
- `scripts/db_check.py`, `scripts/db_migrate.py`, `compose.dev03.yml`, `.github/workflows/dev03.yml`：PG 验收、错误脱敏和 CI 可复现性必要最小修复。
- `pyproject.toml`, `docs/DEV03_ACCEPTANCE.md`, `README.md`：必要依赖/运行说明，且不得擅自换技术栈或放宽 lint。
- 本任务包下 `08_EVIDENCE/**` 及 `07_TESTS/acceptance-matrix.csv`：只记录证据；不更改验收标准。

## 禁止修改
- `contracts/p0_candidate_openapi.yaml`（SHA256 `d95f56d24b483f30469bbdb0aced6b6b83532acf330852fa9cf4ac76cebb7688`）。
- `sandbox_mock/**`。
- `backend/src/nutrition_agent/models_slice0.py`, `slice0.py`, `backend/tests/test_slice0_*` 业务行为、`s0_0002` 的业务结构：如其 PG 验收失败，先识别是否属于候选增量缺陷，并另起 CR/单切片，不能随手调整本轮 DEV03。
- M01/M02/M03/M04/M05/M08/M11/M15A/M15B/M16/M17 业务逻辑，前端/Prompt/模型工具、旧仓库、生产部署和密钥。

## 不变式
- 数据库默认关闭；不自动迁移；staging/prod 不能误启用测试候选。
- 无真实用户/报告/支付/厨房/专业审核数据；CI 只用合成 fixtures。
- `/health/ready` 在全局关键依赖未满足时仍应为 503，不能为测试改成 200。
- 客户端输入不能跳过后端授权；历史 Slice0 的 TrustedPrincipal 仅合成测试对象，不是真实身份提供者。
- PG测试 SKIP 不等于 PASS；现有和新增测试不得被删减。
- `downgrade base` 有损，**只在确认可销毁的一次性测试 DB/CI 数据库执行**。

## 退出/转 CR 条件
1. 当前 repo 不匹配已知归档或 migration heads 意外分叉。
2. 需要公共 API/事件/schema 改动。
3. 需要新增/删除 M01、M02、M04 等领域表或更改其状态规则。
4. 缺少安全隔离的 DB 环境或无法证实数据库目标。
5. 无授权触发远端 CI/PR/push。
