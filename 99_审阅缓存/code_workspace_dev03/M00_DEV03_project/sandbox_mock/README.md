# Precision Nutrition Agent M00 · P0 候选接口 Mock（非生产）

**这是设计验证工程，不是可上线的健康管理系统。** 原候选OpenAPI共16个操作（`contracts/p0_candidate_openapi.yaml`），无修改保存；本项目仅合成数据T0 intake和对应task status的内存演示，其他涉及个体化健康事实、风险、审核、支付权益、厨房产能/生产的写操作全部返回`423 SAFETY_BLOCKED`。

## 本地运行（Windows）

- 安装Python **3.13**，在解压目录打开PowerShell。
- `py -3.13 -m venv .venv`
- `.\.venv\Scripts\python.exe -m pip install -r requirements-mock.txt`
- `.\.venv\Scripts\python.exe -m pytest -q`
- `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765`
- 只在本机访问 `http://127.0.0.1:8765/docs` 或 `http://127.0.0.1:8765/sandbox/health`。

**限制**：`docs`是由Mock框架生成的接口浏览页，不是正式候选OpenAPI文档；正式候选内容以`contracts/p0_candidate_openapi.yaml`为准。Mock需要`Authorization: Bearer mock-dev-token`，写操作必须有`Idempotency-Key`（至少8字符）。该令牌只是演示字符串，无安全性，**不能用于任何正式环境**。

## T0合成请求样例

PowerShell:

```powershell
$body = '{"goal":"合成数据：了解一般膳食知识","mode":"T0_GENERAL","context":{"request_id":"fixture-r001","expected_version":0,"trace_id":"fixture-trace-01"}}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/v1/intakes -Headers @{Authorization='Bearer mock-dev-token';'Idempotency-Key'='fixture-key-0001'} -ContentType 'application/json' -Body ([System.Text.Encoding]::UTF8.GetBytes($body))
```

仅当`request_id`以`fixture-`开头且不包含个人健康字段时，T0才可创建内存合成任务。此操作不会产生数据库、权益或真实外部事件。重复幂等键/同请求体返回同一响应；同键不同请求体报409。

## 项目边界

- `/v1/intakes` 的T1模式一律拒绝。
- `/v1/health-fact-proposals`等写接口全部`423`。
- `/v1/tasks/{task_id}`仅能读取本次进程里合成T0任务。
- 无PostgreSQL连接、无Alembic迁移、无RBAC/ABAC、无Outbox/Inbox、无真实Worker、无审计存储、无模型/支付/检测/厨房API；这些是M00未来实现与验收项。
- `docker-compose.dev.yml`只定义隔离开发PostgreSQL 16服务模板，尚未在本环境启动或集成测试，密码必须改为私有环境变量并经审查；切勿使用真实健康数据。

## 工程化后续

1. 冻结Windows/WSL2/Docker环境和Python3.13、PostgreSQL16版本矩阵；产出带哈希的锁文件与镜像摘要。
2. 批准M00数据模型/DB权限/迁移方案，建立PostgreSQL真实集成测试环境。
3. 实现M00核心：事务内Outbox、Inbox去重、Worker租约/心跳/恢复、trace日志脱敏、审计、备份恢复与灾备。
4. 经授权逐步接通M01/M02/M04/M17，敏感接口仍需业务与专业门禁正式签核。

## 验证状态

本项目测试只证明Mock候选接口的受限行为。**不能据此认定M00生产能力、16接口功能或P0业务决策已验收通过。**
