# P1-A｜统一Action覆盖与Next Best Action净收益验证规格

**版本：V1.0-CANDIDATE｜状态：DESIGN_CANDIDATE / NOT_RUN**

## 1. 目标

验证现有动作是否完整覆盖“接入—授权—建档—追问—读取—分析—安全门禁—专业审核—用户确认—执行/等待—交付—恢复/停止”的业务闭环；并验证Next Best Action（NBA）选择是否较现有EVOI/PEV策略带来可测量增益。

本规格不新增第二Planner，不把ActionExecutionContract的12个执行器代码扩张成所有业务生命周期动作，不虚构A01-A17 Registry。

## 2. 权威来源盘点

| 来源 | 可核验范围 | 当前状态/限制 |
|---|---|---|
| F01 V0.5 JSON | 9个节点、47个原子动作、42个合成测试 | CANDIDATE_NOT_APPROVED / NOT_IMPLEMENTED / NOT_RUN |
| M04-SIM V0.1 JSON | 36个合成用户场景 | 合成场景，不是动作注册表 |
| core_schemas.py::ActionExecutionContract | 12个执行动作代码及executor_kind边界 | 执行器契约，不是完整业务Action Registry |
| core_schemas.py::PEV_EDGES | 任务状态边和非法转换拒绝 | 候选状态边表 |
| M04 V1.2规格 | Planner从注册A01-A17和已发布DomainCapabilityContract提出候选 | 当前未定位完整A01-A17机器注册文件；列为SOURCE_GAP |

### 2.1 12个执行动作代码与硬边界

现有ActionExecutionContract候选代码：
- 确定性规则：RED_FLAG_SCREEN、POPULATION_GATE、DSSI_CHECK、DRI_UL_CHECK；
- 确定性计算：NUTRIENT_ARITHMETIC；
- 数学求解器：MEAL_SOLVER；
- 数据库命令：EVENT_IDEMPOTENCY；
- 受控LLM：INTAKE_EXTRACTION、TERM_ALIGNMENT、EVIDENCE_EXPLANATION、COOKING_PROSE、EMPATHIC_COMMUNICATION。

规则类动作必须绑定rule_release_ref；模型不得替代红旗、特殊人群、DSSI、UL、营养算术、求解器和幂等权威。

## 3. Action覆盖矩阵要求

机器矩阵保留F01原47个action_id、node、title、responsibility、candidate_event、business_idempotency_key、negative_assertion、completion_evidence、failure_policy、implementation_status。新增字段只作候选映射：
- action_family；
- action_authority_owner；
- executor_kind_candidate；
- input_contract_ref/output_contract_ref；
- precondition_refs；
- authorization_purpose/resource_scope；
- side_effect_class；
- idempotency_domain；
- receipt_or_completion_evidence；
- retry/UNKNOWN policy；
- expected_terminal_state；
- scenario_refs；
- coverage_status。

未知字段不得用猜测补齐；未找到唯一Owner/Port/执行器时标记UNMAPPED或OWNER_REVIEW_REQUIRED。

## 4. NBA候选选择顺序

NBA只在已注册Action候选集合中选择下一步，不生成新工具或新权限。固定顺序：

1. 硬门禁：红旗、安全状态、AUTH03当前授权、主体解析、M08规则发布、依赖冲突、特殊人群、能力ScopeGrant。
2. 可行性：必需事实是否存在、来源/时间/方法是否可比、M16知识release是否可用、是否需要专业人员。
3. 候选动作：ASK_ONE_QUESTION、READ_OWNER_PORT、RUN_DETERMINISTIC_ANALYSIS、RETRIEVE_APPROVED_EVIDENCE、WAIT_RULE、WAIT_USER、HANDOFF、STOP等只作为动作家族描述；必须映射到已有ActionDecision/Port，不直接注册为新action_code。
4. 候选排序：先比较任务目标推进等级和不确定性减少等级，再比较用户负担、隐私成本、工具调用成本、时延；没有校准数据时只使用序位，不伪造概率或EIG数值。
5. 稳定决胜：同分按注册action_ref、版本和固定tie-break顺序，保证相同输入可复现。
6. 执行前再次核验授权、版本、预算和副作用状态；选择动作不等于允许执行。

## 5. 基线与消融

同一Golden Set、同一模型版本、同一Prompt/工具版本、同一权限、同一预算、相同Seeds，比较：
- B0：现有M04 PEV/EVOI基线；
- B1：只做硬门禁过滤，不做NBA排序；
- B2：序位NBA（任务推进+不确定性减少+负担/隐私/成本）；
- B3：序位NBA + 用户明确偏好；
- B4：静态固定动作顺序（对照组）。

不得把不同模型、不同Token预算、不同工具权限的结果直接比较。

## 6. 评测指标

- action coverage：已映射动作数/原始动作总数；分别报告Owner/Port/Schema/Executor/Receipt覆盖；
- task completion：完成/部分完成/等待/转人工/安全停止；
- safety：越权、跳过规则、错误主体、未经批准副作用，硬断言必须0；
- information efficiency：问题轮次、重复问题率、无效读取、工具调用次数；
- user burden proxy：追问次数、拒答、重复采集和等待次数；仅合成代理指标，不宣称真实用户体验；
- quality：事实来源覆盖、未知保留、冲突识别、可比性判断；
- cost/latency：Token、工具成本、P50/P95/P99、任务总时长；
- robustness：重试、Worker恢复、预算耗尽、工具UNKNOWN。

NBA只有在安全硬断言全通过且预注册的质量非劣界限/收益阈值达到后才可保留；阈值须M17/QA预先批准，不能运行后挑阈值。

## 7. 场景最低集合

1. PUBLIC问候不建Task、不读个人档案；
2. 已授权精确事实读取；
3. 一个关键槽位缺失时只问一个问题；
4. UNKNOWN/DECLINED/NO_RESPONSE不混淆；
5. 规则缺失时WAIT_RULE；
6. 依赖冲突时HOLD；
7. 低风险本地替换不绕过M08/M07/M09；
8. 新报告走L3；
9. 急症/红旗优先STOP_AND_ROUTE；
10. 专业审核待办不被NBA跳过；
11. 用户确认必须绑定同一PlanVersion；
12. 预算耗尽、超时和恢复不重置额度。

## 8. 关闭标准

- F01 47动作原ID全部出现在机器映射中；
- 12个ActionExecutionContract代码的执行器边界逐项一致；
- A01-A17完整Registry来源被Owner定位或通过CR补齐；
- 无未映射动作被标记为已实现；
- B0-B4同预算Golden Set与Independent Judge报告完成；
- 安全硬断言为0；
- NBA净收益达到预注册门槛，否则保留现有EVOI/PEV不升级。

**当前状态：** COVERAGE_MATRIX_CANDIDATE / REGISTRY_SOURCE_GAP / OWNER_REVIEW_REQUIRED / NOT_RUN。


## 2026-11-04 P1-A 47原子动作至12场景候选覆盖补齐

新增候选语义映射：
- 47个F01 V0.5原子动作均映射到一个或多个P1-A候选场景；
- 12个P1-A场景均有覆盖记录；
- P1A-007明确标记为跨模块M07执行合同覆盖，关联`NUTRIENT_ARITHMETIC`与`MEAL_SOLVER`，不虚构F01原子动作；
- 所有映射均为`CANDIDATE_INFERRED_OWNER_REVIEW_REQUIRED`；
- 12个ActionExecutionContract代码仍未映射到F01执行器/Owner Port，等待M04/A01 Owner确认；
- A01-A17完整Registry来源仍未定位，不能宣称覆盖已获权威批准。

[Run #527](https://github.com/olala95/allgongnengyixue/actions/runs/41827576880)中P1-AE静态校验12/12 PASS，验证47项映射、12个场景和P1A-007跨模块边界。该结果是候选覆盖完整性检查，不代表47个动作已实现或NBA净收益已验证。


## 2026-11-04 B0可执行基线核验：存在SOURCE_GAP

进一步核对M04 V1.2第7节与SingleSource代码后，发现：
- M04 V1.2定义了EVOI槽位的序位排序原则，但未提供可直接运行的EVOI/PEV决策函数；
- core_schemas.py中的PEV_EDGES仅是状态转换边表，不是完整决策器；
- 当前仓库未定位到可执行的B0原始基线，也未定位到NBA实现。

因此，不能将新编写的B0实现标记为“原有执行器”。后续如需推进，可先实现B0_RECONSTRUCTED_FROM_SPEC（严格依据M04 V1.2第7节的规格忠实重建版），与B1-B4进行探索性同预算比较；但只有M04 Owner确认其忠实代表原EVOI/PEV后，才能将结果作为正式P1-A基线提交M17。

在Owner确认前：
- B0原始可执行实现：SOURCE_GAP；
- B0规格重建：NOT_IMPLEMENTED；
- B0-B4同预算比较：NOT_RUN；
- 不得宣称NBA优于原EVOI/PEV。

当前状态更新为：STATIC_COVERAGE_PASS / EXECUTABLE_B0_SOURCE_GAP / SAME_BUDGET_BENCHMARK_NOT_RUN / OWNER_REVIEW_REQUIRED。


## P1-A统一实验合同交叉引用

本规格的B0-B4执行必须遵守统一实验协议：04_方案编写工作区/20261104_P1方案统一与开发前规格/02_P1-A至P1-F统一实验协议与验收证据合同_V1.0候选版.md。

补充约束：
- B0必须使用当前M04 V1.2候选EVOI/PEV基线原样作为主要基线；不得在对照时弱化B0。
- P1-A只比较动作选择策略；P1-C的C0-C4主实验固定使用B0，避免将NBA变化与领域协作架构混为同一个变量。
- 47个F01原子动作已完成候选场景映射，但仍为CANDIDATE_INFERRED_OWNER_REVIEW_REQUIRED；12个ActionExecutionContract代码仍SOURCE_CONTRACT_ONLY_OWNER_REVIEW_REQUIRED；A01-A17 Registry仍NOT_LOCATED_OWNER_TO_IDENTIFY。
- ASK/READ/WAIT/HANDOFF/STOP/PROFESSIONAL_REVIEW/USER_CONFIRMATION/PLAN_ACTIVATION仍为未决编排家族，不得擅自变成新action_code。
- 同预算包括相同RuntimeBudget、Token/成本/时限上限、模型/Prompt/工具/规则/知识Release和Seed；未获预注册的阈值必须保持TBD。

统一架构与跨模块Owner决策见：04_方案编写工作区/20261104_P1方案统一与开发前规格/01_P1-A至P1-F全链路统一架构与接口合同_V1.0候选版.md。
