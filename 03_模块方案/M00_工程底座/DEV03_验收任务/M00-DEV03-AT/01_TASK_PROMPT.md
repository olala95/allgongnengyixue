# 可直接交给 Codex 的唯一任务 Prompt | M00-DEV03-AT V1.0

你是负责工程实现的 Codex。**本轮只处理 M00-DEV03-AT，禁止开始 M00-DEV04 或任何其他模块**。
请完整读取本包 `00_README.md` 到 `09_CHANGE_CONTROL` 的文件，优先遵守实际仓库安全默认与当前被批准的架构基线；不要把任务包中历史测试数字当作现状。

## Stage A：只读审查、版本归属与差异报告
1. 显式确认当前 repo 路径，输出 `pwd`, `git status --short`, `git branch --show-current`, `git rev-parse HEAD`；若无 Git 或工作区非干净，报告而不是覆盖。
2. 只读识别 `migrations/versions/` 所有迁移 ID、parent、heads；识别 `m00_0001` 单一基线还是 `m00_0001 + s0_0002` 增量基线，或者第三种不匹配情况；任何第三种情况提出 CR。
3. 统计 PG marked tests，分别报告 `test_dev03_pg_integration.py`、`test_slice0_postgres.py` 及其他新增测试；使用 pytest --collect-only 验证真实用例数量，**不以文件名或旧数字代替收集结果**。
4. 核对 `contracts/p0_candidate_openapi.yaml` SHA256 是否等于 `d95f56d24b483f30469bbdb0aced6b6b83532acf330852fa9cf4ac76cebb7688`；核对 `sandbox_mock/**` 仍隔离于正式应用。
5. 检查 `compose.dev03.yml` 端口、用户名、数据库、volume；读取 CI `dev03.yml` 与数据库配置，核实无生产地址。
6. 审查 DEV03 只有基础设施 DB、迁移、health 等已授权实现；Slice0 如果已有 M01/M04 候选表，仅做当前基线数据库连通性验证，不能自动升级为业务模块验收。
7. 输出《只读基线报告》：仓库类型、heads、模型清单、测试清单、拟执行命令、拟修改文件白名单、风险、是否具备 PG16 环境。**不要立刻修改代码、迁移或数据库**。

## Stage B：核准测试目标后执行
只使用明确可丢弃本地 PostgreSQL16 或 CI 一次性 PG16；核对目标为 `127.0.0.1:55432/nutrition_dev03`、用户 `dev03`，不是阿里云/旧商城；敏感连接 URL 不写入日志。先完成 venv/install，然后按 `04_DATA/db-runbook.md` 逐项运行；给出每个命令的退出码。
1. compileall 通过。
2. `scripts/check_contract.py` 通过且原始 SHA256 不变。
3. `pytest -q -m 'not pg'` PASS，无未解释 SKIP。
4. Alembic `upgrade head` 在真实 PostgreSQL16 成功，`scripts/db_check.py` 返回 READY，核验 PG16 版本和实际迁移 head；若为 Slice0 则允许 `s0_0002` 为 head（但须与 ORM/CR 一致）。
5. **所有收集到的 PG 测试 100% PASS、0 SKIP、0 FAIL**，最低要求：DEV03 基线 7 项、Slice0 增量 9 项；新增测试一律计入。
6. `alembic check` 与 Ruff 通过；完整 `pytest -q` 再次通过。
7. GitHub Actions `dev03.yml` 全流程真实绿色；只在一次性数据库上 `alembic downgrade base` 后重新 `upgrade head`、`db_check.py`。不将本地成功冒充 CI 成功。
8. 检查 `/health/live` 和 `/health/ready`：ready 不应绕过尚未实现的完整认证与 Worker 全局依赖；保留 503 fail-closed。

## Stage C：故障处理与最小修复
- 首次失败，保存脱敏命令、退出码和日志，定位原因后按 `02_SCOPE_AND_NON_GOALS.md` 白名单最小修复；未复现不改。
- 重大 Schema/API/事件/权限冲突，先写 `09_CHANGE_CONTROL/CR-template.md` 的变更请求并 HOLD；未经批准不动。
- 修复后必须重新跑失败项、完整非 PG、全部 PG、漂移、Ruff、CI；禁止通过 `skip`, `xfail`, `noqa`, `ignore`, 删除测试，虚报通过。
- 只使用完全合成数据，不调用真实模型、支付、专业人员或厨房。
- **未获用户明确许可不得 push、触发改远端分支操作、创建 PR**。如 CI 需要远端触发，报告 BLOCKED/NOT_RUN；不得据此放行。

## Stage D：固定报告
输出 `08_EVIDENCE/execution-report-template.md` 格式报告，并完整填写 `07_TESTS/acceptance-matrix.csv` 与 `08_EVIDENCE/commands.csv`（仅根据真实执行记录更新）。
需要：OS/Python/PG版本、分支/commit、迁移 head、测试收集数与通过数、0 SKIP 证明、迁移前后 schema、Ruff、CI run ID/链接、降级重升级证据、OpenAPI SHA256、Mock 不变证据、改动文件和差异、当前 HOLD/RELEASE 建议、独立验收人签字位。

**放行判断**：真实 PG16、全部 PG tests 0 SKIP、迁移/漂移/Ruff/CI 全通过且无契约越界，方建议 `RELEASE DEV04`。缺任一项明确 `HOLD DEV04`。M00/P0/生产环境仍不等于通过。

现在开始 Stage A，只读核验当前工作区，先报告基线，不要未经授权修改文件。
