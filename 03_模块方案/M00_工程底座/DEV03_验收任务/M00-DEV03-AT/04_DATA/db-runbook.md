# PostgreSQL16 验收运行手册（Windows 11 / PowerShell）

> 命令用于 **Codex 在用户本地经确认后执行**，本文档中的命令尚未运行。假设工作目录为当前仓库的 `M00_DEV03_project/`；否则须先定位正确根目录。

## 0. 必须先看 Stage A 报告
- 通过 `git status --short` 判断是否有未提交改动；如有先报告、不得覆盖。
- 使用 `Get-FileHash .\contracts\p0_candidate_openapi.yaml -Algorithm SHA256` 比较 `d95f56d24b483f30469bbdb0aced6b6b83532acf330852fa9cf4ac76cebb7688`。
- 确认本轮测试是 7 个 PG 还是 9 个 PG 或更多，**不能以固定数字覆盖 pytest collect-only**。
- 当前 repo 中 `s0_0002` 若存在，检查 migration 链是否正确，不能自动删掉。

## 1. 创建隔离 Python 环境（只安装本工程依赖）
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest --collect-only -q -m pg
```
如果依赖下载失败，记录 BLOCKED，不把没有执行的测试记 PASS。

## 2. 先审 Docker Compose 再启动
```powershell
docker compose -f compose.dev03.yml config
docker compose -f compose.dev03.yml ps
```
检查 `ports: 127.0.0.1:55432:5432`、`POSTGRES_USER: dev03`、`POSTGRES_DB: nutrition_dev03`。**检查数据卷属于独立可丢弃测试环境**；如果历史卷已有需要保存数据，停止，另外建立一个独立测试卷/数据库，不清除旧卷。
经确认后才执行：
```powershell
docker compose -f compose.dev03.yml up -d db
docker compose -f compose.dev03.yml ps
```

## 3. 连接数据库前的保护检查
```powershell
$env:PN_ENVIRONMENT = 'local'
$env:PN_DB_ENABLED = 'true'
# DB_USER 和 DB_PASSWORD 为占位符；运行前从本地受保护配置注入，勿提交真实连接串。
$env:PN_DATABASE_URL = 'postgresql+psycopg://<DB_USER>:<DB_PASSWORD>@127.0.0.1:55432/nutrition_dev03'
```
命令历史和 CI 日志不得泄露任何生产凭据；如果目标与 `127.0.0.1:55432/nutrition_dev03/dev03` 不符立即停止。实际版号与 DB user/database 需用 postgres 的 `SELECT` 查询核对；**只可打印非敏感的版本和 DB 用户名，不显示 URL/密码**。

## 4. 执行唯一的非破坏检查序列
```powershell
.\.venv\Scripts\python.exe -m compileall -q backend/src scripts migrations
.\.venv\Scripts\python.exe scripts\check_contract.py
.\.venv\Scripts\python.exe -m pytest -q -m 'not pg'
.\.venv\Scripts\python.exe scripts\db_migrate.py upgrade
.\.venv\Scripts\python.exe scripts\db_check.py
.\.venv\Scripts\python.exe -m pytest -q -m pg
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m ruff check backend/src backend/tests scripts migrations
.\.venv\Scripts\python.exe -m pytest -q
```
每条记录准确的退出码、passed/failed/skipped 数量和脱敏日志文件路径。`db_check.py` 要核验实际 migration head；如果当前代码有 Slice0 `s0_0002`，不应仍强行要求 head 为 `m00_0001`。

## 5. 专属一次性 CI 数据库才允许 destructive 演练
`.github/workflows/dev03.yml` 中历史定义包含 `alembic downgrade base`。**只允许在 GitHub Actions 的一次性 CI PG16 service 或明确确认可销毁的隔离测试库执行**，绝不可向日常工作库运行；CI 接续 `upgrade head` 和 `db_check.py`。正式通过需要实际 workflow run 结果和 SHA。

## 6. 质量门禁
- `Get-FileHash` 原 OpenAPI 候选 SHA256 未改变。
- `sandbox_mock/**` 无改动（对比 git diff 或归档清单）。
- Ready 仍按未实现依赖 fail-closed；仅 live=200 不能声称全局 ready。
- CI 如无法授权触发，结果填 NOT_RUN/BLOCKED，保持 HOLD DEV04。

## 7. 不得进行的操作
- 自动清理 volume、`docker compose down -v`、批量删除 DB、连接远程旧库、任意 push/PR。
- 将 `pytest -m pg` 的 7/9 SKIP 记录成成功。
- 仅看到离线 DDL 就声称数据库迁移实际成功。
