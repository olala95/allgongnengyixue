# M00-DEV03-AT | PostgreSQL16 真实验收补齐 | 正式 Codex 执行包 V1.0

版本：2026-10-31 / 状态：**候选任务包已编制；尚未对用户当前仓库运行验收**。
这是可交给 Codex 使用的「实施+验证规范」，不是测试已经通过的证明。

## 唯一目标
在**当前实际仓库**中核准源代码基线，使用专属、可丢弃的 PostgreSQL 16 数据库完成真实迁移、测试、静态检查、CI 与迁移往返；必要时仅修复复现的 DEV03 缺陷。**不得开始 DEV04/05/06/M01/M02 的开发**。

## 已核验的两个历史 ZIP 内容（静态检查，不是当前仓库实测）
- DEV03 V1.0 源码归档：49 个归档条目；有 `m00_0001` 迁移；7 个 `test_dev03_pg_integration.py` PG 测试。
- Slice0 V0.2 继承增量源码归档：56 个归档条目；额外有 `s0_0002` 迁移；7 个 DEV03 PG 测试 + 2 个 Slice0 PG 测试，共 9 个。
- 两个源归档中 `contracts/p0_candidate_openapi.yaml` 静态 SHA256 均为 `d95f56d24b483f30469bbdb0aced6b6b83532acf330852fa9cf4ac76cebb7688`。
- 历史日志分别报告 `49 PASS / 7 SKIP` 与 `69 PASS / 9 SKIP`；**这些是历史记录，绝非本次验收结果**。
- 当前工程如果是 Slice0 增量版，不能为了符合 DEV03 任务书删掉 s0_0002 或丢掉新增测试；基线必须先识别再验收。新增模块候选对象不因 PG 测试通过就被视为 M01/M04 正式合规实现。

## 默认安全限制
1. 仅完全合成数据；不得使用真实用户、真实报告、去标识化真实健康记录。
2. 禁止访问阿里云、旧商城/微擎、支付、合作厨房或任何业务生产环境。
3. 禁止修改原始 OpenAPI 候选 YAML、`sandbox_mock/**`、生产密钥、业务域与旧仓库。
4. 不得修改未批准的迁移/业务 Schema；涉及 s0_0002、对象所有权、授权策略、公共契约变更，先出 CR 而不是自动修复。
5. `/health/ready` 的方法及实际路径以仓库为准；当前就绪性仍应 fail-closed（未满足全局依赖时返回 503）；不能为了验收伪造 200。
6. 不允许 Codex 自动执行 git push、远端分支修改或创建 PR；需要 CI 触发则先提出具体方法，由用户许可。
7. DB 实例必须为 `127.0.0.1:55432`、`nutrition_dev03`、`dev03`，且必须核对容器/数据卷的隔离性；如不一致立即 BLOCKED，不自动迁移。

## 依赖与阶段门禁
- 入场：现有源码+`pyproject.toml`、Python3.13、可用 PostgreSQL16、Docker/CI 或隔离 PG 服务。
- Stage A：只读冻结实际基线（必须先完成）。
- Stage B：环境核验/可丢弃数据库真实联通（显式核准目标）。
- Stage C：迁移/全量测试/Ruff/漂移/CI/降级再升级。
- Stage D：提交证据并独立判定 `RELEASE DEV04` 或 `HOLD DEV04`。
- 只要任何 PG 用例 SKIP、未完成 CI 或无法核对迁移头，均不得 RELEASE。

## 本执行包文件
- `01_TASK_PROMPT.md`: 直接粘贴给 Codex 的完整任务提示词。
- `02_SCOPE_AND_NON_GOALS.md`: 范围与允许修改白名单。
- `03_CONTRACTS/baseline-candidates.json`: 两种历史候选基线识别数据。
- `04_DATA/db-runbook.md`: Windows PowerShell 人工批准后执行命令，显式隔离检查。
- `05_STATE/acceptance-gates.md`: 完整放行公式和状态语义。
- `06_SECURITY/negative-cases.md`: 敏感信息、生产数据库、就绪性等安全反例。
- `07_TESTS/test-manifest.json`: 7/9 条 PG 真实测试追踪 + 验收条件。
- `07_TESTS/acceptance-matrix.csv`: DEV03-AT-01~15 与 P0-DB-01~06；初始全为 NOT_RUN 或 BLOCKED_FOR_PRODUCTION。
- `08_EVIDENCE/execution-report-template.md`、`commands.csv`: 证据待填，不预设成功。
- `09_CHANGE_CONTROL/CR-template.md`: 重大变更请求模板。
- `scripts/readonly-preflight.ps1`: 只读核对脚本；不启动 Docker，不连数据库，不写业务文件。

## 进入下一阶段的唯一方式
只有 `DEV03-AT-08~14` 全部真实 PASS，其他对应安全断言成立，P0-DB-01~05 真实 PASS，CI 绿色且数据库迁移可复现，独立验收人签署，才将建议改为 RELEASE DEV04。`P0-DB-06` 生产放行继续 BLOCKED_FOR_PRODUCTION，不影响继续 DEV04 的测试环境研发。
