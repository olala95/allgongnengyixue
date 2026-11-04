# GDEC-04 工程规格与验收包导航

V1.1候选交付包｜2026-11-04

状态：候选规格已形成；OWNER_REVIEW / CR_REQUIRED / NOT_APPROVED / NOT_RUN / HOLD。

## 六项交付

1. [M02-R报告接收与抽取完整工程规格](01_M02-R_报告接收与抽取子系统完整工程规格_V1.0候选版.md)
2. [M10日常健康记录与设备数据采集完整工程规格](02_M10_日常健康记录与设备数据采集完整工程规格_V1.0候选版.md)
3. [HFG统一写入提案、决定回执与对账合同](03_HFG_统一写入提案决定回执与对账合同_V1.0候选版.md)
4. [M02 FACT01—05对象、字段与读写权威映射矩阵](04_M02_FACT01-05对象字段与读写权威映射矩阵_V1.0候选版.md)
5. [M00 DEV04业务事件、幂等与对账集成补充规格](05_M00_DEV04_GDEC04业务事件幂等与对账集成补充规格_V1.0候选版.md)
6. [端到端验收与PG16独立测试实施规格](06_GDEC04_端到端验收与PG16独立测试实施规格_V1.0候选版.md)

## 机器可读合同
- contracts/report-artifact.schema.json
- contracts/extracted-field.schema.json
- contracts/daily-record.schema.json
- contracts/health-fact-write-proposal.schema.json
- contracts/decision-receipt.schema.json
- contracts/reconciliation-receipt.schema.json
- contracts/proposal-batch.schema.json
- contracts/batch-receipt.schema.json
- contracts/gdec04-event-map.candidate.yaml

## 测试资产
- tests/gdec04_acceptance_matrix.csv：76项正负向场景，初始全部NOT_RUN。
- tests/gdec04_synthetic_fixtures.json：完全虚构测试夹具。
- tests/test_gdec04_contracts.py：Python标准库静态合同检查。
- tests/test_gdec04_40_synthetic.py：40项合成参考模型验收（不等于真实服务E2E）。
- tests/40_synthetic_acceptance_matrix.csv：40项逐条测试与原76项矩阵的映射。
- tests/fact01_05_field_crosswalk.csv：FACT01—05逐字段机器可读映射。
- tests/gdec04_candidate_schema.sql：仅在临时PG16事务中创建的候选物理合同/RLS夹具，不是生产迁移。
- tests/pg16_gdec04_regression.sql：PG16隔离数据库SQL回归。
- tests/test-manifest.yaml：分层验收和阻断策略。
- tests/execution-results/latest_successful_run.yaml：11项静态测试、16项既有PG16断言和31项GDEC-04候选PG16断言（历史运行；新增40项套件等待本轮CI）的执行回执。
- .github/workflows/gdec04-static-contracts.yml：PR/分支推送触发的Python标准库静态合同CI。
- run_gdec04_pg16_acceptance.ps1：Windows Docker临时PG16执行器。

## 重要边界
- 本包不是正式批准的生产Schema、数据库迁移或API，不授权Codex直接编码。
- FACT03正式定义须由M02 Owner对照原始规格签核；本包不伪造既有名称。
- M00领域事件须由Owner CR注册；现有候选目录只登记测试事件。
- 本分支对core_contracts.sql做了一处确定性候选修正：删除误放入m00_outbox的M02事实列约束，等待真实PG16验证。
- 所有测试仅使用合成数据。2026-11-04 GitHub Actions已在一次性PG16.15/tmpfs数据库中通过候选DDL回归；76项端到端矩阵、真实服务集成和Independent Judge仍NOT_RUN。


## 第二轮工程补齐说明
- M02-R 增加 ReportDocument/Artifact 层级、字段字典、核验状态、Port、错误码与恢复规则。
- M10 明确 DailyRecord 与 DeviceSyncBatch 边界；高频数据由 M02 Telemetry 权威保存。
- HFG 候选合同冻结为 ProposalBatch/Item + ItemDecisionReceipt/BatchReceipt，仍待 Owner/CR 批准。
- M02 FACT01—05 字段映射纠正：SourceEvidenceRef/FactVersionSource 属于 FACT01/F04；FACT03 暂未定义；F01—F08 是 FACT01 子规格。
- M00 补充事件注册门禁、三层幂等、Outbox/Inbox 恢复矩阵。
- 新增 40 项合成参考模型验收；76 项端到端矩阵仍独立 NOT_RUN。
