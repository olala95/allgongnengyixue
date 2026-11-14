# P1-E M03/M07 Owner决议单与CR提交准备包 V1.0（候选版）

**日期：2026-11-04**  
**状态：OWNER_DECISION_DRAFT / NOT_SIGNED / CR_NOT_SUBMITTED**  
**项目阶段：PRE_DEVELOPMENT_SPECIFICATION_ONLY**  
**适用分支：p1/unified-specifications-v2**  
**数据范围：SYNTHETIC_ONLY**

## 0. 使用规则

本文件把P1E-OD-03至P1E-OD-09转成可逐项审议的决议单。每一项均由所列Owner确认，必要时再由架构/安全/数据库/QA批准。以下“推荐候选”是供Owner讨论的设计建议，不是已批准合同。

- 不代替Owner签字，不虚构CR编号、批准人或批准日期。
- 不因Owner口头同意就直接修改SingleSource；涉及Schema、DDL、授权、持久化和跨模块事件的改动必须走正式CR/ADR。
- 当前不启动产品编码，不执行生产DDL，不使用真实患者数据。
- 如Owner选择“暂不新增字段/Receipt”，必须给出可验证的等价合同和正负向验收，不得仅写“后续处理”。

## 1. P1E-OD-03：M02ReadReceipt签发及M03读取链

**决策Owner：** M01、M02、M03、M04

### 现状与问题

M03TrendRequest和M03TrendSummary均有m02_read_receipt_ref，但当前审计的core_schemas.py没有完整M02ReadReceipt模型，core_contracts.sql也没有对应持久化表。M02候选资格视图不是读取回执。

### 必须回答

1. M02是否为个人事实读取回执的唯一签发者？
2. Receipt是否绑定tenant、subject、purpose、field scope、mode、查询窗口、known_at/as_of和精确fact_version_refs？
3. Receipt如何绑定M01 authorization_epoch、guard_receipt_ref、Consent/Policy版本？
4. M03凭Receipt如何从M02取得精确值并验证签发者、Scope、有效期、撤回和完整性？
5. Receipt是否短期签名、可回源引用，还是需要经CR批准的持久化对象？
6. 一个Receipt是否允许用于同一查询重试/分页/重建？是否禁止跨Subject/Purpose/窗口复用？

### 推荐候选

- M02作为事实读取回执签发者；M01只签发/验证授权上下文，两者职责不合并。
- Receipt是“读取来源与范围证明”，不是授权令牌；每次敏感读取仍需当前M01 Guard。
- Receipt绑定精确fact_version_refs、subject、purpose、field scope、mode、时间窗、known_at/as_of、authorization_epoch、guard_receipt_ref、policy/consent版本、签发/过期时间和完整性Hash。
- 首选不新增持久化表：M02返回短期可验证Receipt引用，M03通过M02 Owner ReadPort按Receipt回取精确版本。若M02 Owner认为必须持久化，提交CR说明留存、撤回、RLS、删除和版本生命周期。
- M04只负责顺序编排和Receipt引用传递，不复制健康原文、不伪造Receipt。

### 选择结果

- [ ] 采纳推荐候选
- [ ] 采纳但需修改
- [ ] 采用其他方案（必须附接口/状态/验收合同）
- [ ] 暂不批准（填写阻断原因和重新审议条件）

**Owner结论：** 待填写  
**CR/ADR编号：** 待Owner/变更委员会分配  
**证据/附件：** 待填写  
**签核人/日期：** 待填写

### 未决时阻断

M03真实Trend Port保持BLOCKED；不得让M04/LLM构造Receipt，不得把HFG回执、事实版本ID或SQL视图当作ReadReceipt。

## 2. P1E-OD-04：TrustedContext内部Port传输

**决策Owner：** M01、M03、M07、M04；安全Owner复核

### 现状与问题

M03TrendRequest和M07CalculationRequest没有完整TrustedContext字段。M03请求缺tenant/epoch/guard；M07请求含tenant/subject/purpose，但缺epoch/guard。不得由客户端/LLM补齐授权字段。

### 推荐候选

- 采用服务端到服务端认证上下文传递，不在用户Payload中传输可伪造的授权字段。
- M01签发当前TrustedContext；M04只转发已验证上下文。
- M03/M07 Adapter从可信上下文读取tenant、subject、purpose、authorization_epoch、guard_receipt_ref、allowed_scopes、policy/consent版本和expires_at。
- M03/M07请求中的subject/purpose/tenant等业务字段必须与可信上下文完全一致；不一致直接DENY。
- 内部上下文应绑定接收方Audience，防止把M03调用上下文重放到M07或其他服务。
- 每次恢复、敏感展示/出站和重要提交前重新Guard；旧Epoch不能因缓存或Receipt仍在而继续有效。

### 选择结果

- [ ] 采纳推荐候选
- [ ] 采纳但需修改
- [ ] 采用其他方案（附认证/防重放/撤权合同）
- [ ] 暂不批准

**可信上下文载体：** 待Owner确认  
**Audience/防重放规则：** 待Owner确认  
**AUTH03/AUTH04关联CR：** 待填写  
**签核人/日期：** 待填写

### 未决时阻断

真实个人健康读取DENY；不得把请求DTO中的subject_ref或tenant_id视为授权凭据。

## 3. P1E-OD-05：M02EligibilityReceipt权威合同

**决策Owner：** M02、M07、M08、M04

### 现状与问题

M07CalculationRequest要求m02_eligibility_receipt_refs。当前DeliveryEligibilityRequest是资格评估请求，不是资格结果回执；M08 RuleEvaluationReceipt也不是M02事实资格回执。

### 推荐候选

- M02签发FactEligibilityReceipt，证明一组精确fact_version在指定Purpose、算子/动作、时间和策略下是否具备事实资格。
- M08独立签发RuleEvaluationReceipt，证明当前规则对指定任务/动作的适用性；M02资格与M08规则适用性不得合并。
- FactEligibilityReceipt绑定subject、tenant、fact_version_refs、purpose、operator/action、policy_release_ref、authorization_epoch、guard_receipt_ref、status、reason_codes、issued_at、expires_at和撤回引用。
- Receipt只作为计算前置证明，不直接授予外部动作权限。
- 首选短期可验证/可回源引用；是否持久化由M02 Owner决定，不擅自增加表。

### 选择结果

- [ ] 采纳推荐候选
- [ ] 采纳但需修改
- [ ] 采用其他方案
- [ ] 暂不批准

**Receipt签发者：** 待填写  
**M02资格与M08规则边界：** 待填写  
**Receipt模型/CR：** 待填写  
**签核人/日期：** 待填写

### 未决时阻断

M07不得把DeliveryEligibilityRequest、HFG写入回执或M08回执冒充M02EligibilityReceipt；资格未证明则阻断计算。

## 4. P1E-OD-06：M07 Pydantic DTO与SQL持久化字段/数值精度对齐

**决策Owner：** M07、M00_DB_MIGRATION、QA；数据库Owner批准

### 现状与问题

SQL候选表包含idempotency_key、unit_dictionary_release_ref、rounding_policy_ref、purpose、output_schema_ref、output_payload；M07CalculationReceipt DTO未逐一表达。DTO result_decimal字符串与SQL result_value NUMERIC(38,12)没有明确的精度/舍入映射。

### 推荐候选

- 建立唯一字段映射表：每个Receipt字段明确DTO字段、SQL列、来源、是否必填、精度、Hash和读取用途。
- 将unit_dictionary_release_ref、rounding_policy_ref、purpose、idempotency_key纳入可追溯Receipt/Request合同；是否增加DTO字段由M07 Owner与CR决定。
- 当前SQL NUMERIC(38,12)作为候选持久化边界时，DTO应执行同等数值边界：最多26位整数、12位小数；超界明确拒绝，不允许静默截断。
- 如某算子必须保留高于12位小数的中间精度，内部计算可使用Decimal高精度，但最终Receipt按已批准rounding_policy_ref确定输出；若需要持久化高精度结果，必须修改候选DDL并提交CR，禁止DTO与SQL各自舍入。
- output_payload与result_decimal/result_value只能有一个规范数值来源；其余为经过Hash验证的结构化补充，禁止双份数值冲突。
- SQL m07_calculation_fact_inputs与DTO fact_version_refs必须双向精确一致。

### 选择结果

- [ ] 采用NUMERIC(38,12)最终Receipt边界
- [ ] 修改候选SQL精度（附精度分析和CR）
- [ ] 采用其他规范存储策略（附转换/舍入/溢出合同）
- [ ] 暂不批准

**精度/舍入策略：** 待填写  
**输出Payload映射：** 待填写  
**CR/DDL审查编号：** 待填写  
**签核人/日期：** 待填写

### 未决时阻断

真实CalculationPort不得开发；不得假设Decimal字符串与NUMERIC(38,12)天然无损。

## 5. P1E-OD-07：专用算子Receipt类型映射

**决策Owner：** M07、M04

### 现状与问题

M07CalculationRequest的operator_code含CHANGE_RATE、METABOLITE_RATIO；代码还存在M07PathwayRatioReceipt与LongitudinalChangeReceipt专用回执。

### 推荐候选

| 算子类别 | 推荐Receipt |
|---|---|
| BMI、EGFR、HOMA1_IR、RMR、TDEE、DAILY_NUTRIENT_BOUNDS | M07CalculationReceipt |
| KYN_TRP、SAM_SAH、LACTATE_PYRUVATE、FT3_RT3 | M07PathwayRatioReceipt |
| 纵向变化、个人基线、RCV | LongitudinalChangeReceipt |

推荐由M07 Port返回带明确contract_kind/discriminator的已批准类型；M04按类型路由，调用方不得根据operator_code自行猜测字段。若统一包装为M07CalculationReceipt，必须保留专用Receipt的全部精度、采样可比性、基线窗口和RCV字段，不允许信息损失。

### 选择结果

- [ ] 采纳推荐映射
- [ ] 统一Receipt并定义discriminator
- [ ] 独立Port/Endpoint
- [ ] 采用其他方案
- [ ] 暂不批准

**最终算子—Receipt矩阵：** 待填写  
**Schema/CR：** 待填写  
**签核人/日期：** 待填写

### 未决时阻断

P1-E不得调用未明确响应类型的算子；不能将专用回执强转为通用回执。

## 6. P1E-OD-08：M03档案投影的M02读取证明覆盖

**决策Owner：** M02、M03、M01、M04

### 现状与问题

M03PersonProfileProjection有guard_receipt_ref和source_version_vector，但没有显式m02_read_receipt_ref。M03ProjectedField有source_version_ref与fact_version_refs。

### 推荐候选

- 一次档案投影请求按subject、purpose、字段白名单和授权Epoch向M02读取；M02返回覆盖该请求全部M02字段的读取证明及精确版本清单。
- M03投影必须保留Receipt引用和每字段精确source_version/fact_version_refs。
- 如果现有DTO不能表达该证明，提交CR增加明确的可选/必需引用字段；不得把Receipt塞进source_version_vector伪装成数据版本。
- M01字段、M02事实字段和M11计划字段分别保留各自Owner版本，不能用一个最大版本号代表跨Owner一致快照。

### 选择结果

- [ ] 一个M02 Receipt覆盖本次全部M02字段
- [ ] 按字段/来源拆分多个Receipt
- [ ] 采用其他可验证证明合同
- [ ] 暂不批准

**DTO/CR调整：** 待填写  
**跨Owner一致性语义：** 待填写  
**签核人/日期：** 待填写

### 未决时阻断

M03不能输出缺少精确M02来源版本/读取证明的当前健康档案投影。

## 7. P1E-OD-09：M07 CalculationRequest幂等键与重试

**决策Owner：** M04、M07

### 现状与问题

M07 SQL表要求idempotency_key且有主体内唯一约束，但M07CalculationRequest DTO没有显式幂等键字段。

### 推荐候选

- M04为一个逻辑计算节点生成稳定Opaque idempotency_key，并在TaskPlanVersion/ExecutionAttempt中保存引用。
- M07将idempotency_key绑定tenant、subject、purpose、operator_release_ref、canonical_input_sha256及精确事实版本。
- 同键同Hash：返回原Receipt，不重复计算/写入。
- 同键异Hash：拒绝并审计，返回明确冲突码。
- 输入事实版本、算子Release或舍入策略改变时，必须产生新的逻辑计算意图和新幂等键；不能用旧键覆盖。
- Worker重启、超时和网络重试不得重置幂等键；UNKNOWN不能盲目重复执行。

### 选择结果

- [ ] 采纳推荐候选
- [ ] M07生成稳定幂等键（附调用方恢复规则）
- [ ] 采用其他方案
- [ ] 暂不批准

**幂等键格式/生成方：** 待填写  
**同键异Hash错误码：** 待填写  
**Request DTO/SQL映射：** 待填写  
**签核人/日期：** 待填写

### 未决时阻断

真实CalculationPort不得接入自动重试；禁止每次重试生成新键导致重复计算和Receipt。

## 8. 七项决议与开发准入关系

| 决议 | 未批准时阻断 | 可接受证据 |
|---|---|---|
| OD-03 | M03真实Trend ReadPort | M02/M03合同、Receipt正负向、版本/撤权测试 |
| OD-04 | M03/M07真实敏感读取 | M01 Guard上下文、Audience、防重放、Epoch撤权测试 |
| OD-05 | M07真实计算 | M02资格Receipt与M08回执分离测试 |
| OD-06 | M07真实持久化 | DTO/SQL映射、Decimal边界、舍入、溢出、幂等PG16测试 |
| OD-07 | 特定算子调用 | 每个operator的输入/输出类型、Receipt和失败状态Golden |
| OD-08 | M03档案投影 | 字段级来源、Receipt覆盖、版本向量与重建测试 |
| OD-09 | M07自动重试/恢复 | 同键同Hash、同键异Hash、Worker恢复和重复提交测试 |

只有七项决议完成、适用CR/ADR批准、AUTH03/AUTH04门禁通过，才能把P1-E接口合同标记为OWNER_APPROVED/CR_APPROVED。此后仍需L0/L1合同检查、L2隔离合成PG16真实Owner Port测试及M17 Independent Judge，不得跳级。

## 9. 统一签核页

| 模块/角色 | 审议范围 | 结论 | 签核人 | 日期 | 证据/CR |
|---|---|---|---|---|---|
| M01 Owner | OD-03/04/08 | 待填写 | 待填写 | 待填写 | 待填写 |
| M02 Owner | OD-03/05/08 | 待填写 | 待填写 | 待填写 | 待填写 |
| M03 Owner | OD-03/04/08 | 待填写 | 待填写 | 待填写 | 待填写 |
| M04 Owner | OD-03/04/05/07/09 | 待填写 | 待填写 | 待填写 | 待填写 |
| M07 Owner | OD-04/05/06/07/09 | 待填写 | 待填写 | 待填写 | 待填写 |
| M08 Owner | OD-05 | 待填写 | 待填写 | 待填写 | 待填写 |
| M00 DB Migration Owner | OD-06 | 待填写 | 待填写 | 待填写 | 待填写 |
| QA / Security | 全部适用安全/测试门禁 | 待填写 | 待填写 | 待填写 | 待填写 |

**当前结论：** 七项Owner决议全部未签核；本文件只是决议准备包，不是批准记录、CR提交证明或开发许可。
