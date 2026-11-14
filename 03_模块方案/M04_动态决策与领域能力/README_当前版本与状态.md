# M04 动态决策与领域能力｜当前版本与状态

## 当前候选入口

- [M04复杂度三级路由与核心自主运行PEV架构设计V1.2候选版](03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.2候选版.md)
- [A02动态领域能力与共享循证补充规格V0.2](04_A02动态领域能力与共享循证能力架构补充规格_V0.2.md)

M04 V1.2 Markdown是当前唯一持续维护的主规格正文。V1.1的旧候选Markdown/DOCX已归档；修订前快照和SHA256清单位于90_归档与历史/20261102_deep_patches_before/。V1.2 DOCX排版快照位于90_归档与历史/20261102_交付包_DOCX快照/。这些副本只用于历史追溯，不作为当前入口。

## 版本关系

| 文件 | 定位 | 使用边界 |
| --- | --- | --- |
| M04 V1.2 | 当前可见主规格候选 | 当前审阅入口，尚未批准 |
| M04 V1.1 | V1.2深层补丁前的候选版本 | 已归档，保留修订谱系，不作为当前主入口 |
| deep_patches before快照 | 修订前原件与SHA256清单 | 只用于差异和完整性追溯 |
| M04 V0.1 | 早期动态决策和DomainCapability来源规格 | 只作历史语义参考，不能单独交给Codex当最终契约 |
| A02 V0.2 | 动态领域能力、共享循证和冲突Owner的增量补充 | 与M04主规格配套，不取代M04唯一编排职责 |

## 职责边界

- M04/A02是唯一任务编排与动态决策中心，负责目标理解、规划、能力选择、状态推进、失败恢复和停止/转交判断。
- A02可按任务动态调用领域能力、分析能力和共享基础能力；Evidence Intelligence是共享循证能力，不是第九个领域，也不是另一个主Agent。
- M05是统一工具治理与执行网关；A02/M04不得绕过M05直接访问外部MCP Server。
- M08保持确定性医疗安全门禁；M17承担独立技术验证与专业审核/决定；M11拥有正式Goal/Plan版本与激活权。
- M04内部任务计划/执行状态不等于M11正式健康计划，不得形成第二个权威计划库。

## 批准与运行边界

M04 V1.2及A02 V0.2均为候选规格。它们不证明Agent运行时、Worker、真实工具、生产MCP或完整端到端业务流程已经实现。任何公共DTO、事件、字段、表、权限或跨模块接口变更仍须按CR和Owner流程批准。


## 2026-11-10 主规格与新增候选对账（仅同步现有状态）

- **当前章节入口：** M04 V1.2主规格第16节（16.1—16.11）集中描述HIGH门禁、M02观察来源组、EvidenceGroupManifest、M16路径评估、M05通用Receipt、延迟与预算、调用账本及验收要求。此前README所称的“第13节”已过时，不得据此寻找或恢复旧规格。
- **当前机器合同：** 根级SingleSource的 `core_contracts.sql` 已有 `m04_tasks`、`m04_tool_invocations` 基础表；`core_schemas.py` 目前缺少对应的 `M04Task`、`M04ToolInvocation` 类型模型。`m04_tool_invocations.idempotency_key` 现有非空约束，但没有独立的幂等键唯一约束；不能声称所有重放/并发副作用已受控。
- **新增但未批准：** [PR #35](https://github.com/olala95/allgongnengyixue/pull/35)提出上述DTO逐字段映射、幂等键最小约束、M02 VERIFIED ObservationGroup驱动的HIGH fail-closed过渡策略及分层验收矩阵。它与主规格第16.11节存在重叠，是待审核的细化候选，不是已落入SingleSource的第二份权威合同。
- **已获范围内决议，不等于整体CR：** [Issue #18](https://github.com/olala95/allgongnengyixue/issues/18)的临时模块Owner已批准M04不接受自报组数、0/1组不得升级HIGH，并对VERIFIED、两来源组及M17重算作有条件批准；[Issue #19](https://github.com/olala95/allgongnengyixue/issues/19)已记录M04/M16/M17对双Release与路径引用的 `PARTIAL_OWNER_APPROVED`。但DB/M00/M05/Security/Privacy、M04-CR-06、正式数据关系及独立验证尚未完全批准，PR #35 DTO/幂等唯一键也只是增量候选。
- **执行与边界：** M04不得由LLM/调用方自报独立组数放行HIGH；`UNKNOWN` 外部状态未可信对账前不得盲目重试。Checkpoint/ExecutionAttempt、延迟预算、M05 Receipt适配等跨模块增量仍按M04/M00/M05/M02的对应CR审批和实测证据处理。
- **验证状态：** 本项新DTO、幂等唯一约束、M02来源组集成、HIGH重算及对应PG16并发/独立Judge验证尚不得标记为已通过。PR #34既有其他合成测试记录不自动证明PR #35候选功能已实现；生产及高风险医疗动作均未获授权。

本次仅修正README与当前主规格/候选PR的关系，不修改主规格、数据库、权限或审批状态。
