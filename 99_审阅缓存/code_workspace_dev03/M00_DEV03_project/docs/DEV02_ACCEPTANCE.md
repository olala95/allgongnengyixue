# M00-DEV-02 验收记录（2026-10-31）

- 依据：V1.4-P0 候选基线、M00 V1.0规格、P0 16接口候选契约。
- 交付范围：本地项目结构、配置、统一错误、安全日志、请求标识、健康检查、单元/API测试与CI模板。
- 排除：正式数据库、鉴权、迁移、Outbox/Inbox、Worker、真实业务接口与P0商业/专业签核。
- 状态：**DEV-02代码骨架本地测试通过**（测试脚本和执行结果见下方实际日志）；**M00模块整体仍未验收**。
- 本文件不构成真实生产就绪、医疗服务资质确认或平台上线授权。

## 本轮实际执行记录（非生产验收）

2026-10-31（当前隔离环境，Python 3.13.5）执行：

- `python -m pip install -e . --no-deps --no-build-isolation`：成功（仅验证本机可编辑安装，不代表依赖锁定/干净环境重建）。
- `python -m pytest -q`：**28 passed**；正式工程骨架单元与TestClient API测试。
- `cd sandbox_mock && python -m pytest -q`：**28 passed**；隔离候选16接口合成数据Mock测试，**不能抵扣M00真实业务验收**。
- `python scripts/check_contract.py`：**16个operationId唯一；原候选OpenAPI SHA256 = d95f56d24b483f30469bbdb0aced6b6b83532acf330852fa9cf4ac76cebb7688**。
- `python -m compileall -q backend/src scripts`：通过。
- 本地Uvicorn + HTTP烟测：`GET /health/live`=200、`GET /health/ready`=503、`GET /openapi.json`=200、`POST /v1/intakes`=404；正式OpenAPI仅列3个工程接口。
- `PN_ENVIRONMENT=production python -c 'from nutrition_agent.main import app'`：明确拒绝启动。
- GitHub Actions未运行；Ruff工具在当前离线环境无法安装，因此**未执行Ruff静态检查**，必须在联机CI上补跑。

## 门禁检查

| 验收项 | 判定 |
|---|---|
| 入口可作为Python包导入 | 本地自动化已通过（参见测试结果） |
| local/test启动，production/staging明确拒绝 | 本地自动化已通过（参见测试结果） |
| live=200, ready=503且错误结构一致 | 本地自动化已通过（参见测试结果） |
| 404/405/422/500公共错误不泄露输入与内部堆栈 | 本地自动化已通过（参见测试结果） |
| request/trace id 校验、替换和响应传播 | 本地自动化已通过（参见测试结果） |
| 日志无请求体、Authorization、query和动态路径 | 本地自动化已通过（参见测试结果） |
| 原16接口候选YAML原样保留，正式服务未暴露 | 本地自动化已通过（参见测试结果） |
| 本地pytest全通过 | 本地自动化已通过（参见测试结果） |
| GitHub Actions模板 / Ruff | 仅生成，未在GitHub运行；Ruff未执行 |
| 数据库/Worker/权限/实际业务 | 尚未实现，不属于DEV-02通过范围 |
