# DEV04 范围、边界与门禁

## 1. 目标

构建基于 PostgreSQL 16 的可靠事件基础设施：Outbox 原子写入、Publisher 扇出、Inbox 持久化投递、消费者幂等、顺序保护、有限重试、DLQ 与受控人工重放。

## 2. 范围内

- 事件 Envelope 与 Schema 校验。
- 事件类型/版本代码注册表。
- Outbox 事务内写入。
- Publisher 并发 Claim、过期回收、投递扇出。
- Inbox Delivery 持久化与消费回执。
- 消费者幂等和数据库副作用原子提交。
- 聚合 sequence_no / consumer cursor。
- Retry、DLQ、受控 Replay。
- Trace / Correlation / Causation 传递。
- PostgreSQL 16 迁移、集成、并发和故障注入测试。

## 3. 明确非目标

- 通用 Worker Runtime、Heartbeat、Checkpoint、任务 DAG：DEV05 / M04。
- M01 Account / Subject / Consent / AccessDecision。
- M02 HealthFact / HFG / Snapshot。
- M04 AgentTask / GoalContract / PlanNode。
- M05 Tool Gateway。
- M17 专业审核。
- 公共 HTTP 事件发布/订阅 API。
- 前端管理台。
- Kafka / RabbitMQ / Redis / Celery / Temporal。
- 真实外部服务副作用。
- 通用审计系统与备份恢复：DEV06；DEV04 仅为 DLQ 操作提供最小追加记录/审计接口。
- 调度器与通知可靠性：M00-F14，后续单独切片。

## 4. 前置门禁

| Gate | 内容 | 通过证据 | 未通过处理 |
|---|---|---|---|
| G0 | 仓库/分支/版本识别 | baseline report | 只读报告 |
| G1 | DEV03 真实放行 | PG16、migration、Ruff、CI 证据 | BLOCKED_G1 |
| G2 | DEC-03 锁/退避签核 | ADR/CR 签核 | 仅候选设计 |
| G3 | DEC-04 事件契约/幂等签核 | ADR/CR 签核 | 禁止 DDL/运行时启用 |
| G4 | 现有数据预检 | 表结构、行数、旧事件兼容报告 | 有风险即 HOLD |
| G5 | 文件修改白名单 | Codex 明确列出并获准 | 不修改 |

## 5. 源码版本兼容

必须兼容两种已知包型，但不能推断当前仓库是哪一种：

- 原始 DEV03：revision `m00_0001`；三张 M00 表。
- Slice0 候选：`m00_0001` → `s0_0002`；附带 M01/M04/M00 Audit 候选表。

如果实际迁移链、heads、表结构与上述都不匹配，先停止并提交基线差异报告。

## 6. 文件白名单建议

允许（仅在门禁通过且实际必要时）：
- `backend/src/**/core/m00/outbox*`
- `backend/src/**/core/m00/inbox*`
- `backend/src/**/core/m00/events*`
- `backend/src/**/core/m00/dlq*`
- `backend/src/**/models.py` 或独立 M00 模型文件
- `migrations/versions/**`（仅新增 DEV04 migration）
- `tests/unit/**`
- `tests/contract/**`
- `tests/integration/**`
- `tests/chaos/**`
- `pyproject.toml`（仅必要依赖）
- `docs/M00_DEV04/**`
- `.github/workflows/**`（仅 DEV04 专用或兼容扩展）

默认禁止：
- `contracts/p0_candidate_openapi.yaml`
- `sandbox_mock/**`
- M01/M02/M02-R/M03/M04/M05/M08/M09/M11/M15A/M15B/M16/M17 业务代码
- 前端、Prompt、生产密钥、生产环境变量
- 已有 migration 的原地修改
- 删除或重命名 DEV03 表/字段/约束
- 对 Slice0 候选 migration 做“顺手整理”

## 7. 放行标准

DEV04 所有 P0 验收通过，PG16 集成测试 0 SKIP，迁移检查无漂移，Ruff/类型检查/完整回归/CI 通过，负向安全用例零失败，人工重放生产入口默认关闭，才可 `RELEASE DEV05`。
