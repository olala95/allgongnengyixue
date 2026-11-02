# M00-DEV-03 — PostgreSQL基础设施验收与证据要求

## 本轮结果记录（2026-10-31，受限执行环境）

| ID | 门禁 | 本轮结果 | 证据与说明 |
| --- | --- | --- | --- |
| DEV03-AT-01 | 工程继承DEV-02且不引入业务端点 | PASS（单元） | `pytest` + `check_contract.py` |
| DEV03-AT-02 | 数据库默认关闭、生产拒绝 | PASS（单元） | Settings验证 + create_engine guard |
| DEV03-AT-03 | PostgreSQL URL/密码安全 | PASS（单元） | 无效URL拒绝、SecretStr不回显 |
| DEV03-AT-04 | SQLAlchemy事务提交/回滚 | PASS（SQLite仅框架测试） | 不能代表PG事务/并发行为 |
| DEV03-AT-05 | 迁移结构可生成Postgres SQL | PASS（离线DDL） | `alembic upgrade head --sql`，未执行DDL |
| DEV03-AT-06 | 明确拒绝未启用数据库的迁移 | PASS（离线） | PN_DB_ENABLED=false时返回错误 |
| DEV03-AT-07 | 应用Readiness保持503 | PASS（HTTP本地） | 未接入鉴权/Worker；不能宣称ready |
| DEV03-AT-08 | 实际PostgreSQL16 SELECT 1 + Alembic revision | NOT RUN | 需DockerDesktop/PG16/psycopg |
| DEV03-AT-09 | Alembic升级成功、版本匹配 | NOT RUN | 需真实PG16 |
| DEV03-AT-10 | Alembic降级+重升级演练 | NOT RUN | 仅可丢弃测试库（有删表风险） |
| DEV03-AT-11 | PG唯一约束、JSONB、事务原子性 | NOT RUN | 真实PG7项集成测试 |
| DEV03-AT-12 | PG连接池/恢复/错误隔离 | NOT RUN | DB健康+生产故障场景仍需实测 |
| DEV03-AT-13 | Ruff静态检查 | NOT RUN | 本环境未安装ruff；CI具备命令 |
| DEV03-AT-14 | GitHub CI证据与负责人签核 | NOT RUN | 没有运行GitHub Actions |
| DEV03-AT-15 | 生产数据与审批门禁 | BLOCKED | 真实鉴权、M17、权益、厨房与P0决策未冻结 |

## 本轮开发环境信息

- Python 3.13.5。
- SQLAlchemy 2.0.50、Alembic 1.18.4（运行环境实测版本；不是生产锁版结论）。
- PostgreSQL服务/psycopg：缺失；pip下载因网络DNS不可用失败。
- 本地自动测试：49 PASS / 7 SKIP。
- 实际PG验收应由用户本地Windows/DockerDesktop或GitHub Actions执行，保留原始pytest和Alembic日志（禁止包含凭据）。

## 复核清单

- 迁移前确认`SELECT current_database(), current_user, inet_server_addr()`目标确为可丢弃DEV03库；不连接阿里云/生产数据库。
- 在测试库运行`python scripts/db_migrate.py upgrade`；不可在真实生产库跑迁移。
- 执行`python scripts/db_check.py`，确认`DEV03_DB_CHECK=READY`。
- 执行`python -m pytest -q -m pg`，要求全部7项PASS，不允许SKIP或异常重试。
- 从GitHub Actions保留PostgreSQL16服务启动、迁移、测试、降级重建的CI证据。
- 检查ORM模型与迁移DDL一致性（建议CI执行`alembic check`）。
- 任何一项失败，不宣布DEV03数据库集成验收完成；如涉及迁移失败，先定位并人工修复，不自动重试上线。

## 下一阶段

DEV04：Outbox与业务事务同提交、Worker Claim/Lease、Inbox去重、幂等并发、死信/补偿与Worker重启恢复。现阶段仅有对应存储表和候选配置，不具备运行能力。
