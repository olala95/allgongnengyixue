# 个性化精准营养管理 Agent｜M00-DEV-03 PostgreSQL 数据底座

> **交付性质：候选工程切片，非生产环境；沿用 M00-DEV-02 骨架。**
> 项目总体基线 V1.4-P0 / OpenAPI V0.1 仍为候选；本代码**不能**处理真实健康数据、支付、专业审核或厨房履约。

## 1. 这次真正实现了什么

- 保留 DEV-02 的 FastAPI 应用、结构化日志、统一错误、请求追踪、安全默认阻断与原16接口合成Mock隔离。
- PostgreSQL **16** 数据库连接配置（`postgresql+psycopg`）、SQLAlchemy 2.0 连接池（`pool_pre_ping`、容量/超时）与独立事务上下文（正常提交、异常回滚）。
- Alembic 迁移首版 `m00_0001`，创建 **3张 M00基础设施表**：Outbox结构、Inbox去重结构、幂等记录结构。仅创建DDL；**没有Worker投递或业务端点**。
- 只从**显式环境变量**读取连接地址。若数据库启用，应用生命周期在启动阶段真实检查数据库和Alembic版本；不符合要求则拒绝启动。**不会自动迁移**。
- `scripts/db_migrate.py` 仅开放 `upgrade|current`；不提供一键`downgrade`，因为降级有删表和数据丢失风险。
- GitHub Actions `dev03.yml` 为PostgreSQL16服务配置了真实集成测试与迁移升/降级演练；**此交付环境尚未运行该CI**。

## 2. 在 Windows（PowerShell）运行

要求：Windows、Python **3.13**、Docker Desktop（已启动、支持 Linux 容器）。下载ZIP、解压后进入 `M00_DEV03_project` 根目录：

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q -m "not pg"
```

启动**仅绑定本机回环**的开发数据库：

```powershell
docker compose -f compose.dev03.yml up -d db
$env:PN_ENVIRONMENT = 'local'
$env:PN_DB_ENABLED = 'true'
$env:PN_DATABASE_URL = 'postgresql+psycopg://dev03:dev03_only_local@127.0.0.1:55432/nutrition_dev03'
.\.venv\Scripts\python.exe scripts\db_migrate.py upgrade
.\.venv\Scripts\python.exe scripts\db_check.py
.\.venv\Scripts\python.exe -m pytest -q -m pg
```

预期：`DEV03_MIGRATION=UPGRADE_OK`、`DEV03_DB_CHECK=READY`，随后7项PostgreSQL专项测试执行。仅当你实际跑过并确认结果时才算**真实PG验收**。本轮生成环境无法访问PostgreSQL实例，因此这些测试均尚未执行。

最后可启动开发应用：

```powershell
.\scripts\run_local.ps1
```

另一个PowerShell：

```powershell
.\scripts\check_local.ps1
```

`GET /health/live = 200`；**`GET /health/ready = 503`仍是正确结果**：M00 Worker、鉴权、业务与生产安全门禁未完成，不能因数据库连通就宣称整个Agent系统Ready。

**停止数据库**：`docker compose -f compose.dev03.yml stop db`。清除卷的 `down -v` 会永久删除这个本地数据库数据，操作前确认仅是**可丢弃合成测试数据**。

### PowerShell运行的注意事项

- `$env:PN_DATABASE_URL` 只在当前终端生效；换一个新终端须重新设置；不要写入Git。
- 官方Docker Desktop未安装或启动时，不能执行真实PG集成测试；不会改用SQLite冒充PG。
- 若端口 `55432` 已占用，修改Compose映射及当前终端 URL，避免误连正式数据库。
- 默认 `PN_DB_ENABLED=false`，未启用时工程仍可按DEV-02骨架运行，数据库连接不自动建立。

## 3. 目录

```text
backend/src/nutrition_agent/  正式FastAPI骨架、settings、db、models
backend/tests/               DEV-02回归、DEV-03单元与真实PostgreSQL专项测试
migrations/                   Alembic env.py、可逆DEV-03结构迁移（仅可丢弃库降级）
compose.dev03.yml             本地 PostgreSQL16（127.0.0.1:55432）
alembic.ini                   无凭据、无隐式数据库URL
scripts/db_migrate.py         显式本地升级、当前版本命令（无自动降级）
scripts/db_check.py           SELECT 1 + alembic_version 真实检查
contracts/                    原候选OpenAPI原样保存，不接入正式API
sandbox_mock/                 DEV-02旧合成数据Mock独立项目（永不import入正式App）
.github/workflows/dev03.yml   待GitHub实际执行的PG16集成测试模板
```

## 4. 数据库表与设计边界

| 表 | 实际落地对象 | 本次用途及限制 |
| --- | --- | --- |
| `m00_outbox_events` | event_id、event_type、aggregate refs、payload(JSONB)、status、attempt_count | 事件写入结构、唯一约束候选；**尚无投递Worker** |
| `m00_inbox_receipts` | consumer_name + event_id复合主键 | 去重凭据结构；**尚无真实消费者** |
| `m00_idempotency_records` | scope + key复合主键、request_hash、state | 幂等记录候选；**尚无业务接口使用** |

下一切片 `DEV-04` 再实现原子Outbox写入、Claim/Retry、Inbox消费、失败恢复和对账。当前DDL没有任何Health Fact、PlanVersion、Order、Payment、ReviewDecision或厨房业务对象。

## 5. 已运行验证 vs 未运行验证

| 项目 | 本地交付环境结果 |
| --- | --- |
| 旧DEV-02及DEV-03无DB自动测试 | **49项通过** |
| 真实PostgreSQL16集成用例 | **7项跳过（缺Docker/数据库/驱动）** |
| Alembic PostgreSQL离线DDL生成 | **通过**（仅静态SQL，不代表数据库执行） |
| 原OpenAPI候选契约检查 | **16个Operation通过结构检查** |
| compileall语法校验 | **通过** |
| Ruff静态检查 | **未在本轮环境执行**（未安装Ruff） |
| GitHub Actions/PostgreSQL升级回滚 | **未执行**（仅交付工作流） |

无法执行真实PG测试的原因：本运行容器没有Docker/PostgreSQL server，也没有`psycopg`驱动；外部软件包下载不可用。**本次不宣称M00-DEV-03真实PG验收通过。**

## 6. 必须守住的门禁

- staging/production环境强制拒绝创建应用；`Settings`不从`.env`自动读取真实密钥。
- 应用只有 `/health/live`、`/health/ready`、`/meta/build` 三个工程接口。没有鉴权前不得注册业务接口。
- 数据库连接池必须是显式启用、显式SecretURL、PostgreSQL psycopg 驱动；禁止运行时SQLite降级。
- 所有数据库升级都由人工/CI明确发起，**绝不在应用启动时执行迁移**。
- 真实健康数据严禁进入当前Mock、CI数据库或开发日志；测试只使用合成内容。
- 本地开发密码仅为可丢弃示例，生产绝不能沿用，也不能把本代码当成已审批环境。

## 7. 开发切片验收

先完成 `DEV-03` 的真实PG与迁移升降级演练（只在可丢弃测试库），再进入 `DEV-04` Outbox/Inbox Worker与幂等/故障恢复。详见 `docs/DEV03_ACCEPTANCE.md` 和本次Word验收报告。
