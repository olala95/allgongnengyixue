# P1-A至P1-E｜Owner决议与CR边界清单

**版本：V1.0-CANDIDATE｜状态：READY_FOR_OWNER_REVIEW / NOT_APPROVED**

| 决议ID | 主责Owner | 必须确认的事项 | 可复用的现有合同 | 新CR条件 |
|---|---|---|---|---|
| P1A-OD-01 | M04/A01 | A01-A17完整Action Registry的权威文件、版本、Owner和action_ref | M04 ActionDecision、PEV、ActionExecutionContract、F01 47动作 | 若确实缺少注册表或必要字段无法表达，提交CR；不得AI虚构ID |
| P1A-OD-02 | M04/M17/QA | NBA基线、Golden Set、预算与预注册收益阈值 | 现有EVOI/PEV与M17 Judge | 仅新增持久化字段/接口时CR |
| P1B-OD-01 | M04/M02/M16/M08 | 假设依赖引用和变更事件来源是否完整 | ClinicalHypothesis、M04PathwayHypothesisProposal、M02/M16/M08/M07回执 | 不新建HypothesisReview表；缺失依赖Port时才提交CR |
| P1B-OD-02 | M11/M17 | 假设失效到正式计划HOLD/重审的唯一交接 | M11 HealthPlanVersion、M17 ReviewWorkItem | 需改M11状态/字段/事件时CR |
| P1C-OD-01 | A02/M04 | 动态Registry发布、能力ScopeGrant、最小能力集和并行规则 | DomainCapabilityContract、A02 V0.2、M04预算 | 不新建Domain ID；新增能力/Port时CR |
| P1C-OD-02 | M08/M16/M17 | 安全、证据冲突、专业分歧的停止/交接规则 | M08 RuleReceipt、M16 KnowledgeRelease、M17 Review | 需新增规则/证据状态或审查权威时CR |
| P1D-OD-01 | M17/M00 | 90天场景ID、Seed、Oracle/Judge隔离和运行配额 | 原10 VU/30天Manifest、P0-D四角色架构 | 不改原25项P0；P1场景另册注册 |
| P1D-OD-02 | M04/M00 | 90天任务/Worker/Checkpoint/恢复是否复用同一运行时 | M04-CR-06候选、DEV05 Lease/Fencing | 未批准M04-CR-06/DEV05前不得运行真实Worker集成 |
| P1E-OD-01 | M03/M07 | 分析意图、读取字段、算子和回执是否可由现有合同表达 | M03TrendRequest/Summary、M07CalculationRequest/Receipt | 只有无法表达的必要能力才CR |
| P1E-OD-02 | M01/M08/M17 | Purpose/Field Scope、安全门禁和独立复算范围 | AUTH03、M08、M17 Judge | 不新增绕过授权的分析身份/SQL工具 |

## 签核状态

| Owner | P1-A | P1-B | P1-C | P1-D | P1-E | 签核证据 |
|---|---|---|---|---|---|---|
| A01 | PENDING | N/A | PENDING | N/A | N/A | 待填 |
| A02 | PENDING | N/A | PENDING | N/A | PENDING | 待填 |
| M01 | PENDING | PENDING | PENDING | PENDING | PENDING | 待填 |
| M02 | PENDING | PENDING | PENDING | N/A | PENDING | 待填 |
| M03 | N/A | N/A | N/A | N/A | PENDING | 待填 |
| M04 | PENDING | PENDING | PENDING | PENDING | PENDING | 待填 |
| M07 | N/A | PENDING | N/A | N/A | PENDING | 待填 |
| M08 | PENDING | PENDING | PENDING | N/A | PENDING | 待填 |
| M11 | N/A | PENDING | N/A | N/A | N/A | 待填 |
| M16 | N/A | PENDING | PENDING | N/A | PENDING | 待填 |
| M17 | PENDING | PENDING | PENDING | PENDING | PENDING | 待填 |
| M00 | PENDING | PENDING | PENDING | PENDING | PENDING | 待填 |
| QA/Security/Privacy | PENDING | PENDING | PENDING | PENDING | PENDING | 待填 |

**任何PENDING均不得由AI或文档作者代签。**
