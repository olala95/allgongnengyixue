# GDEC-04 工程规格与验收包导航

> **2026-11-10内容级对账：** 本包是GDEC-04详细工程规格及候选验收来源，并非与M02正式主规格并列的第二权威。下方“2026-11-06 / PR #23”及首行`NOT_RUN`为历史快照；PR #34已有对应**候选PG16测试**执行证据，但尚未取得所有字段权威归位、14项转换Owner决议、完整M02-R/M10服务端到端或正式M17独立验收。请以本页“PR #34整合候选状态补充”和[R03映射审计](R03_物理映射静态审计报告.md)理解当前差距，以根目录SingleSource为唯一机器合同候选源。旧证据不改写，新的文档提交也不能自动继承旧提交的CI PASS。

V1.1候选交付包｜2026-11-06（PR #23整改审查版）

状态：候选规格已形成；OWNER_REVIEW / CR_REQUIRED / NOT_APPROVED / NOT_RUN / HOLD。

## PR #34整合候选状态补充（2026-11-07）

- 当前复核基线为PR #34整合候选分支；本补充覆盖下方2026-11-06 / PR #23历史快照中的旧Runner状态，不删除历史记录。
- GDEC-04字段映射当前统计：219字段、49项根级权威SQL物理映射、100项仅存在于候选DDL、69项NOT_MAPPED、1项FACT03 RESERVED；另有14项ActorRef/opaque_ref线协议转换全部待Owner决议。
- PR #34整合提交 `166e6ea7d1bf2142ff02a534b7d801f78d21b110` 的五个工作流曾全部成功，实际任务在专用Runner 21执行；GDEC-04候选PG16 SQL执行日志已保留。该证据不代表全部219字段已获批准，也不代表76项产品服务端到端场景全部通过。
- `gdec04-pg16.log`明确记录候选SQL断言执行完成，但不等于完整运行时集成PASS。M02-R/M10真实服务集成、未完成的M00事件Owner/CR、完整端到端场景及M17独立Judge边界仍按各自矩阵保持BLOCKED/NOT_RUN。
- 本次随后提交的文档一致性修订尚未重新运行GitHub Actions；不得把前述 `166e6ea` 的成功结果直接视为这些新提交的CI结果。
- 所有后续测试仍使用独立合成数据；不连接生产数据库、不使用真实用户数据。


## 历史审查状态快照（2026-11-06 / PR #23）

<badge>HOLD / NOT_RUN</badge>

- PR #9仍为Draft；PR #23为基于PR #17 SingleSource分支的Draft整改验证，不合并main。
- 最新Crosswalk重新统计为219行：149项有候选物理映射、69项NOT_MAPPED、1项FACT03 RESERVED。149项仅表示候选映射，不代表已获Owner批准或真实物理验收。
- Python模型逐字段检查：219个Crosswalk字段中仅22个能映射到SingleSource的FactVersion模型字段（HealthFactVersion为22/32）；其余197个没有找到对应的SingleSource Python字段模型。M02-R、M10、HFG Proposal/Decision/Batch/Receipt/ReconciliationReceipt等正式模型仍缺失。
- Ownership Registry当前98个对象，GDEC-04的21张候选表均未登记；contract_manifest未登记M02-R/M10/HFG候选对象。未取得CR/Owner批准前不得提升为权威源。
- ReconciliationReceipt候选SQL与JSON Schema已将actor_ref统一为SingleSource ActorRef对象形状，并补入evidence_refs数组约束；仍是候选合同，且ReconciliationReceipt正式Python模型尚未建立。
- 根目录SingleSource的m00_outbox仍存在16个引用不存在列的CHECK约束；本PR未修改权威SQL，等待Owner/CR决议。
- 当前GitHub Actions Run #42138385271（Commit `582d37050db3d625ffa428f6dbc8f27c652c6745`）的3个Job均为runner_id=0、steps为空。静态合同、40项参考模型和PG16回归均记为NOT_RUN_RUNNER_UNAVAILABLE；没有PG16版本、DDL哈希或执行附件。
- 76项端到端场景全部NOT_RUN；M02-R/M10真实服务集成、M00 Publisher/Inbox/DLQ、网络故障恢复、双Session并发和M17 Independent Judge均未完成。
- 当前不连接生产库、不使用真实用户数据；所有后续验收继续使用独立合成数据。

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
- tests/fact01_05_physical_mapping_gaps.csv：69项未映射物理字段的逐项Owner/CR缺口台账（当前Crosswalk另有1项FACT03 RESERVED）。
- tests/gdec04_candidate_schema.sql：仅在临时PG16事务中创建的候选物理合同/RLS夹具，不是生产迁移。
- tests/pg16_gdec04_regression.sql：PG16隔离数据库SQL回归。
- tests/test-manifest.yaml：分层验收和阻断策略。
- tests/execution-results/latest_successful_run.yaml：保留历史最新成功Run #145；当前观察结果见tests/execution-results/latest_observed_run.yaml。
- .github/workflows/gdec04-static-contracts.yml：PR/分支推送触发的Python标准库静态合同CI。
- run_gdec04_pg16_acceptance.ps1：Windows Docker临时PG16执行器。

## 重要边界
- 本包不是正式批准的生产Schema、数据库迁移或API，不授权Codex直接编码。
- FACT03正式定义须由M02 Owner对照原始规格签核；本包不伪造既有名称。
- M00领域事件须由Owner CR注册；现有候选目录只登记测试事件。
- PR #9旧分支曾修改旧嵌套路径的core_contracts.sql；该修改没有进入当前根目录SingleSource。当前根目录00_权威合同_SingleSource/core_contracts.sql的m00_outbox仍有16个CHECK约束引用不存在列，属于P0阻断，必须经M00/M02 Owner与CR批准后再修复。
- 所有测试仅使用合成数据。2026-11-04 Run #145的PG16.15/tmpfs证据属于旧嵌套SQL基线，不能证明当前根目录SingleSource通过PG16。当前PR #23的GitHub Actions Job均未分配Runner（runner_id=0、steps为空），因此本轮静态、合成和PG16测试均为NOT_RUN。


## 第二轮工程补齐说明
- M02-R 增加 ReportDocument/Artifact 层级、字段字典、核验状态、Port、错误码与恢复规则。
- M10 明确 DailyRecord 与 DeviceSyncBatch 边界；高频数据由 M02 Telemetry 权威保存。
- HFG 候选合同冻结为 ProposalBatch/Item + ItemDecisionReceipt/BatchReceipt，仍待 Owner/CR 批准。
- M02 FACT01—05 字段映射纠正：SourceEvidenceRef/FactVersionSource 属于 FACT01/F04；FACT03 暂未定义；F01—F08 是 FACT01 子规格。
- M00 补充事件注册门禁、三层幂等、Outbox/Inbox 恢复矩阵。
- 新增 40 项合成参考模型验收；76 项端到端矩阵仍独立 NOT_RUN。


## 历史成功验收快照（2026-11-04 Run #145；非当前基线）

- GitHub Actions：整体PASS；59/59静态合同测试、40/40合成参考模型测试、16项既有M02/M01 PG16断言、40个GDEC-04 PG16命名断言全部通过。
- PostgreSQL：16.15；一次性 `fm_v14_synthetic_gdec04_ci` 数据库；tmpfs；仅合成数据；不连接生产库。
- 历史Run #145字段盘点：219行；147项明确物理映射；71项NOT_MAPPED。该数字已被2026-11-06重新统计覆盖。
- 证据：[Run #145](https://github.com/olala95/allgongnengyixue/actions/runs/41860109149)；[PG16执行证据](https://github.com/olala95/allgongnengyixue/actions/runs/41860109149/artifacts/13338364908)。
- 40项合成测试属于参考模型/合同验证，不是产品服务E2E、临床有效性或真实用户试验。
- 76项端到端场景仍全部NOT_RUN；M02-R/M10真实服务集成、M00领域事件Owner/CR注册、Publisher/Inbox/DLQ全链路、长周期仿真和Independent Judge仍未执行。
- 历史Run #145时71项物理映射缺口、FACT03 RESERVED、Owner/CR批准和专业安全审核均保持OPEN/HOLD；不得据此生成生产迁移或授权Codex正式编码。
