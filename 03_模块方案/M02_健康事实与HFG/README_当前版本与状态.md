# M02 健康事实与HFG｜当前版本与状态

## 当前候选入口

- [M02健康事实双时态主库与假设物理分表工程规格V1.2候选版](02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版.md)
- [SingleSource契约使用说明](../../00_权威合同_SingleSource/README_契约使用与隔离运行.md)

V1.2 Markdown是当前唯一持续维护的M02升级规格正文。对应DOCX排版快照已归档至90_归档与历史/20261102_交付包_DOCX快照/，不再更新，也不构成第二份权威。

## 本目录保留文件

| 文件 | 定位 | 使用边界 |
| --- | --- | --- |
| M02 FACT01 V1.1候选修订版 | V1.2升级前的来源候选 | 保留审查和差异追溯，不与V1.2拼接 |
| V1.1跨文件一致性审查报告 | 对V1.1版本的历史审查证据 | 不能替代V1.2当前候选审查 |
| HFG完整工程规格V0.1 | 早期HFG基础规格 | 作为来源参考，不作为当前完整实现契约 |
| V1.0历史版本 | 历史候选 | 只用于追溯 |

## 重要版本边界

- 当前可见的最新M02候选规格为本目录V1.2；它仍是候选，不是已批准、已实现或生产可用。
- 部分审查材料引用FACT01 V1.3及第三轮复审原件，但当前可核对资料将其标记为SOURCE_UNAVAILABLE。不得从审查摘要反推原文，也不得声称V1.2已取代未见的V1.3。
- CR-FACT01-032仍按其审批台账状态处理；本README不批准对象权属、不关闭CR，也不代替M02/FACT01/02/04 Owner签核。
- M02负责健康事实权威写入；M04临床假设只能引用精确事实版本，不能将假设写回M02事实主库。
- OCR抽取、用户提交、报告核验和专业复核等来源状态，仍按对应模块规格和授权门禁处理。

## 开发与验收边界

在CR/Owner批准、隔离数据库、真实PG16回归、RLS/并发/撤权验证及独立审查完成前，不得把候选SQL应用到现有业务数据库。合成Python检查、静态SQL检查和文件完整性校验不能替代真实PG16验收。


## 2026-11-10 主规格第16节对账（仅同步现有状态）

- **当前候选定义：** M02 V1.2 Markdown第16节已按R03-CR-01（Issue #18）统一采用 `ObservationGroup` / `ObservationGroupMember` 作为观察来源组与事实版本关系的候选命名；不再并行建设此前第16节拟议的 `SampleGroup` 物理主表和重复指纹账本。旧版SampleGroup设计仅作为历史候选追溯，不得再被当成当前实施合同。
- **与PanelGroup的边界：** `PanelGroup`表示复合面板/动态曲线；`ObservationGroup`表示可核验的标本或采集事件等观察来源。重复报告、OCR重跑、同一标本多指标不得增加已验证组数；无法核验来源身份时保持 `UNVERIFIED`，不得据此放行M04的HIGH。
- **当前机器合同事实（PR #34候选）：** 根级SingleSource的 `core_contracts.sql` 中 `m02_health_facts.source_context_kind` 已存在，默认 `UNKNOWN` 且带受控枚举CHECK；`core_schemas.py` 的 `FactVersion`、`core_contracts.schema.json`及字段Crosswalk均已对齐。这是Issue #18首个原子批次的**开发候选实现**，不是ObservationGroup已建表，也不是来源身份已核验。`source_context_ref`仍为OpaqueValue；现有SQL未因新增kind字段就具备 `m02_observation_groups`/Member、受控HMAC、规则版本锁或M04/M17受限读取Port。
- **审批与验证分层：** [Issue #18](https://github.com/olala95/allgongnengyixue/issues/18)已由临时M02/M04/M17 Owner对DEC-18-01/02/03作 `PARTIAL_OWNER_APPROVED`（部分为带条件批准），并单独批准 `source_context_kind` 首批进入开发候选；**R03-CR-01整体仍OPEN、未获完整跨Owner实施授权**。ObserverGroup/Member、KMS/密钥轮换、DB/M00/Security/Privacy、HIGH重算及相关独立Judge/PG16仍保留阻断。本轮不得把该批准扩大解释为生产许可或所有新表的授权。旧SG-001至SG-022为SampleGroup历史验收目录，当前分组候选依第16.8节OGR-01至OGR-13及新获批测试审阅。

**分支区别：** [PR #30](https://github.com/olala95/allgongnengyixue/pull/30)是首批source_context_kind独立Draft，但其base来自另一条Issue #26旧修复线；[PR #28](https://github.com/olala95/allgongnengyixue/pull/28)是已获准的Issue #26独立最小补丁。PR #34已经含有source_context_kind候选字段，不得因为PR标题不同而重复合并或让旧SQL覆盖现行SingleSource。上述批准、实现与验收状态必须分别追踪。
