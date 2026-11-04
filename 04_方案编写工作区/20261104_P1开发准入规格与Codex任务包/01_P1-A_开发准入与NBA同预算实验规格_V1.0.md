# P1-A｜开发准入与NBA同预算实验规格 V1.0

**状态：SPEC_COMPLETE_CANDIDATE / B0_SOURCE_GAP / OWNER_REVIEW_REQUIRED / EXPERIMENT_NOT_RUN**  
**阶段：PRE_DEVELOPMENT_SPECIFICATION_ONLY；本文件不授权产品编码。**  
**数据：仅合成Persona、合成事实、合成报告、合成设备数据。**

## 1. 目标与边界

P1-A回答两个问题：第一，现有业务动作是否覆盖完整健康管理闭环；第二，在相同候选动作、模型、工具、权限和预算下，Next Best Action（NBA）是否比原EVOI/PEV带来可测量净收益。

本项只改变“下一步动作选择策略”，不重建Planner，不新增常驻Agent，不扩大权限，不改变M04 PEV状态机，不将动作家族描述自动注册为action_code。

## 2. 权威资产与当前缺口

| 资产 | 已知内容 | 当前效力 |
|---|---|---|
| F01 V0.5 | 47个原子动作、9个节点 | 候选，不代表已批准或实现 |
| ActionExecutionContract | 12个执行器代码及executor_kind边界 | 执行器契约，不是完整业务Action Registry |
| A01-A17 | M04规格引用的业务动作注册体系 | 完整权威机器Registry尚未定位 |
| P1-A映射 | 47个原子动作映射至12个候选场景 | 静态覆盖12/12；仍需Owner复核 |

12个执行器代码必须逐项保持原边界：RED_FLAG_SCREEN、POPULATION_GATE、DSSI_CHECK、DRI_UL_CHECK、NUTRIENT_ARITHMETIC、MEAL_SOLVER、EVENT_IDEMPOTENCY、INTAKE_EXTRACTION、TERM_ALIGNMENT、EVIDENCE_EXPLANATION、COOKING_PROSE、EMPATHIC_COMMUNICATION。

规则类动作必须绑定已发布rule_release_ref；模型不得替代红旗筛查、特殊人群门禁、DSSI、UL、营养算术、配餐求解和幂等权威。

## 3. 47动作映射交付要求

机器映射必须保留原47个action_id及原始字段：node、title、responsibility、candidate_event、business_idempotency_key、negative_assertion、completion_evidence、failure_policy、implementation_status。

候选补充字段包括action_family、authority_owner、executor_kind_candidate、input/output_contract_ref、precondition_refs、authorization_purpose/resource_scope、side_effect_class、idempotency_domain、receipt/completion_evidence、retry/UNKNOWN policy、expected_terminal_state、scenario_refs、coverage_status。

每项映射状态只能为OWNER_APPROVED、OWNER_REVIEW_REQUIRED、UNMAPPED或SOURCE_GAP等真实状态。未知Owner、Port、Schema、Executor或Receipt不得推断。ASK、READ、WAIT、HANDOFF、STOP、PROFESSIONAL_REVIEW、USER_CONFIRMATION、PLAN_ACTIVATION均是编排家族描述，不是未经批准的新action_code。

## 4. NBA选择合同

执行前顺序固定为：

1. **硬门禁**：红旗、安全状态、主体解析、当前授权Epoch/Scope、M08规则、依赖冲突、特殊人群、能力ScopeGrant。
2. **可行性过滤**：必需事实是否存在；来源、时间、方法、单位是否可比；M16 Release是否可用；是否需要专业人员介入。
3. **候选集合**：只从已批准Action Registry取值。未注册动作不进入执行候选。
4. **排序**：先比较任务推进等级与不确定性减少等级，再比较用户负担、隐私成本、工具成本和时延。
5. **无校准数据时**：只使用序位，不伪造EIG、概率或效用小数。
6. **稳定决胜**：按注册action_ref、版本和固定tie-break顺序，保证同输入可复现。
7. **执行前复核**：重新检查授权、依赖、预算、副作用状态、幂等键和回执。选择动作不等于执行许可。

## 5. 五组实验定义

| 组别 | 策略 | 必须保持不变的内容 |
|---|---|---|
| B0 | 原EVOI/PEV基线 | 原槽位排序、最多3轮自然语言追问、M04 PEV与Verifier |
| B1 | 仅硬门禁过滤 | 安全过滤外不引入NBA排序 |
| B2 | 序位NBA | 任务推进、不确定性减少、用户负担、隐私和工具成本 |
| B3 | 序位NBA+用户明确偏好 | 偏好只参与安全可行候选的排序 |
| B4 | 静态固定动作顺序 | 非自适应负对照 |

**B0关键阻断：** 当前M04 V1.2提供EVOI槽位排序规格，但尚未定位可直接运行的原始EVOI/PEV决策函数。不得把新写的参考函数伪装成原始基线。优先由M04 Owner定位原始实现；若只能按规格重建，必须标记B0_RECONSTRUCTED_FROM_SPEC，先由M04 Owner确认忠实性，只能作探索性比较，不能作为正式结论。

## 6. 场景分母与主要指标

沿用12个候选场景，不改变原分母：PUBLIC问候不读档案；已授权精确读取；关键槽位缺失单问；UNKNOWN/DECLINED/NO_RESPONSE区分；规则缺失WAIT_RULE；依赖冲突HOLD；低风险替换门禁；新报告走L3；红旗STOP_AND_ROUTE；专业审核待办；同PlanVersion用户确认；预算耗尽与恢复。

主要指标由M17/QA在运行前预注册：安全硬断言违规数（必须0）、目标完成/正确等待/正确转人工/正确停止联合正确率、Independent Judge任务质量及非劣界限。次要指标包括问题轮次、重复问题、无效读取、工具调用、事实版本回源、来源覆盖、成本、Token、P50/P95/P99时延、UNKNOWN对账和恢复次数。

同一场景、Seed、Fixture、Oracle、模型、Prompt、工具、权限、规则/知识/算子Release、RuntimeBudget和Judge版本必须配对。3个固定Seed只保证基础可复现，不自动代表统计功效；样本量不足时结论为INCONCLUSIVE。

## 7. 实验输出

- 47动作覆盖矩阵及Owner复核状态；
- 12个执行器映射及边界差异表；
- B0-B4冻结Run Manifest；
- 每组逐场景原始结果、Token/成本/时延和失败记录；
- Independent Judge逐断言结果；
- 配对效应量、95%区间、样本量/功效说明；
- 结论：保留B0、局部保留NBA或通过预注册门槛升级NBA。

## 8. 开发准入门禁

| 门禁 | 通过条件 | 未通过行为 |
|---|---|---|
| A-G0 Registry | A01-A17权威来源、版本、Schema、Owner已定位 | 未注册动作不得执行 |
| A-G1 Mapping | 47动作与12执行器映射由M04/A01/Executor Owner裁决 | UNMAPPED保持不可执行 |
| A-G2 Baseline | 原EVOI/PEV实现定位，或B0重建方案获Owner确认 | 正式B0-B4实验BLOCKED |
| A-G3 Experiment | 预算、阈值、主要终点、统计方案和Judge预注册 | 只能探索性运行 |
| A-G4 Evidence | 同预算运行、硬断言0失败、完整Artifact | 不得宣称NBA净收益 |

## 9. 回退

任何安全硬断言失败、B2/B3质量低于非劣界限、成本增加但无预注册收益、统计证据不足或B0不可复现时，保留原EVOI/PEV。不得为追求NBA结论而改变样本、预算或权重。

**当前结论：** 静态映射12/12通过；B0可执行来源缺口；B0-B4同预算实验NOT_RUN；P1-A未完成正式验收。


## 10. V1.1独立审查整改附录

- 13号文件按ID对F01 V0.5原始47条动作与P1-A候选映射逐条关联，完整保留source_detail、candidate_input_fields、baseline_refs等字段。
- 47/47只表示源动作与候选映射逐ID关联，不表示12个执行器已完成Owner/Port/Receipt批准。
- 原12/12应解释为12个场景覆盖静态检查，不是12个ActionExecutionContract全部通过。
- 原始EVOI/PEV可执行基线仍未定位；若按规格重建，必须标记B0_RECONSTRUCTED_FROM_SPEC并由M04 Owner批准，正式比较仍BLOCKED。
