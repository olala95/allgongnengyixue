# P0-B｜M05 ToolExecutionReceipt / ToolReconciliationReceipt 正式合同决议提案与Owner签核表

**版本：V1.0-CANDIDATE｜日期：2026-11-04**  
**状态：TECHNICAL_DECISIONS_PROPOSED / OWNER_SIGNATURES_PENDING / CR_NOT_APPROVED**  
**适用范围：M05工具执行回执、M04唯一调用账本、M00审计/事件边界**

> 本文件将技术决策收敛为可签核提案。它不是正式CR，不代替M04/M05/M01/M00/Security/Privacy Owner批准。候选JSON Schema和PG16测试通过不自动改变合同状态。

## 1. 已取得的运行证据

PG16 Run #137与Run #138均在一次性PostgreSQL 16.15合成数据库执行，P0-B相关数据库测试40项通过。覆盖成功/失败回执、UNKNOWN、追加式对账、幂等重放、异参冲突、并发重复调用、状态组合约束、身份要求、不可变性、对账attempt连续性、调用归属和越权写入拒绝。

- Run #137：https://github.com/olala95/allgongnengyixue/actions/runs/41808875726
- Run #138：https://github.com/olala95/allgongnengyixue/actions/runs/41815357032

这证明当前合成DDL/测试夹具的不变量可执行，不证明正式生产合同获批。

## 2. 建议Owner逐项批准的技术决议

| 决议 | 建议定案 | 主责Owner | 会签 | 当前状态 |
|---|---|---|---|---|
| P0B-01 权威调用账本 | M04唯一拥有Invocation/调用账本；M05只签发Receipt并返回receipt_ref；M05不得写M04表 | M04、M05 | M00、QA | 待签 |
| P0B-02 Receipt身份 | invocation_id由M04预分配且在租户范围内唯一；receipt_ref由M05生成；不得由LLM/客户端构造可信身份 | M04、M05 | M01 | 待签 |
| P0B-03 执行者身份 | actor_ref代表已验证人类Actor；service_ref代表注册工作负载；两者可同时存在仅表示受信服务代表已验证Actor执行；仅服务执行时actor_ref为空；至少一个身份必须存在 | M01、M05 | M00、安全 | 待签 |
| P0B-04 授权上下文 | 每次执行绑定authorization_ref、authorization_epoch、purpose、policy_ref、scope_fingerprint；PUBLIC调用也必须使用M01批准的显式公共授权上下文，不允许省略字段或伪造subject | M01 | M04、M05 | 待签 |
| P0B-05 外部操作身份与幂等键域 | **修订建议（取代本行旧候选，仍待签）：** M05外部操作身份按tenant + subject + 稳定且版本无关的provider_operation_namespace + M04提供的operation_intent_ref确定；M05生成/分配的external_operation_key须首次生成后持久化并跨Task/Turn/Worker/授权epoch重用。authorization_ref、authorization_epoch、scope_fingerprint、task_id、turn_id、Worker、trace_id及tool/adapter版本只作为调用证据/元数据，不参与外部键重生成；同键同canonical_args_hash复用/查询原操作，同键异hash冲突拒绝。M04任务内idempotency_key是另一层键，不与外部键混用 | M05、M04 | M01、M00、Security/Privacy | 待签 |
| P0B-06 状态轴 | transport_status、protocol_status、tool_status、side_effect_status分别表达，不互相推导；SUCCEEDED必须满足传输、协议、清洗、Schema、副作用确认及结束时间约束 | M05 | M04、QA | 待签 |
| P0B-07 UNKNOWN | 任何外部副作用结果未知时原Receipt不可变，reconciliation_status保持PENDING/UNRESOLVED；不得盲目重发不可逆副作用 | M05 | M04、M01、M00 | 待签 |
| P0B-08 对账链 | 每次对账新增ReconciliationReceipt；original_receipt_ref与invocation_id必须匹配；attempt_no从1连续递增；supersedes只能指向同一原始Receipt的上一条有效记录；不更新原Receipt | M05 | M04、QA | 待签 |
| P0B-09 重试语义 | retry_count仅统计同一M05 invocation内部的传输/协议重试；ReconciliationReceipt.attempt_no是对账轮次；M04 ExecutionAttempt重试必须新建attempt_ref；三者不可混用 | M04、M05 | M00 | 待签 |
| P0B-10 Receipt内容 | Receipt只存结果hash、受控result_ref和最小控制元数据；不得存原始健康报告、完整参数、Prompt、Token或完整工具响应 | M05 | M02、M16、M01、安全隐私 | 待签 |
| P0B-11 完整性与身份认证 | receipt_sha256按规范化字段顺序/UTF-8/时间格式计算，只证明内容摘要；生产签发身份必须另由工作负载身份、签名或受信写入通道证明，不能把SHA-256当数字签名 | M05、M00 | 安全 | 待签 |
| P0B-12 存储与生命周期 | M05 Receipt Archive是Receipt正文唯一Owner；M04只存receipt_ref与状态引用；M00 Audit只记摘要/引用；加密、RLS、留存、删除、法律保留及灾备需独立批准 | M05、M00 | M01、Security/Privacy、法务/数据Owner | 待签 |

## 3. 明确的状态映射提案

| Receipt条件 | M04 Invocation投影 | 是否允许自动重试 |
|---|---|---|
| tool_status=SUCCEEDED且副作用已确认/不适用 | SUCCEEDED | 否 |
| 明确未执行副作用、可安全重试且预算允许 | FAILED/RETRYABLE（由M04规则判定） | 仅经M04决策 |
| side_effect_status=UNKNOWN | UNKNOWN / RECONCILIATION_REQUIRED | 不允许盲目重发 |
| 对账RESOLVED_EXECUTED | 派生为已执行 | 否 |
| 对账RESOLVED_NOT_EXECUTED | 派生为未执行，是否重试由M04重新决策 | 仅经M04决策 |
| 对账UNRESOLVED / MISMATCH | HOLD / MANUAL_REVIEW | 否 |

最终枚举与映射由M04/M05批准后进入SingleSource；本表不自动更改现有M04 external_state。

## 4. 必须补齐的合同细节

1. receipt_sha256规范化算法、字段排序、null表达、时区统一、Unicode规范化和版本升级规则。
2. invocation_id唯一范围：全局唯一或tenant-scoped唯一；建议由M04主键生成并确保跨租户不可碰撞。
3. authorization_ref在PUBLIC工具场景的受控表达，禁止空授权或默认授权。
4. idempotency_key的生成者、熵、长度、敏感度、保留期及重复冲突处理。
5. result_ref的目标Owner、对象授权、数据分类、版本、过期与撤权行为。
6. Receipt Archive put_once失败、外部副作用已发生但Receipt未落盘时的补偿和人工核对流程。
7. 对账来源可信度、供应商API版本、响应hash、重复/乱序响应与证据保留。
8. 对账最终投影的唯一派生函数/Port及并发读取一致性。
9. 多租户RLS、跨主体拒绝、租户迁移、备份恢复与删除例外。
10. 40项现有PG16测试以外的故障注入：Receipt写入中断、进程崩溃、外部服务已执行后断网、对账API超时、重复回调、供应商状态反转。

### 4.1 P0B-05与M04-CR候选唯一键的跨层差异（2026-11-10对账）

**已核实的两种候选作用域不是等价表达：** 本文件P0B-05早期草案曾拟采用 `authorization_ref + authorization_epoch + tool_binding_ref + scope_fingerprint + idempotency_key` 作为M05外部执行/副作用重放身份；该旧候选现已由本文件P0B-05修订行及第4.1.1节的稳定`external_operation_key`建议取代，仍待Owner签核。[PR #35的M04-CR候选](https://github.com/olala95/allgongnengyixue/pull/35)第3.1节拟采用SQL `UNIQUE(tenant_id, task_id, turn_id, idempotency_key)`，约束的是M04任务内Invocation身份。当前根级SingleSource的`m04_tool_invocations`并不存在后一个独立UNIQUE。一个键的唯一性不能代替另一层的授权、Receipt/外部去重或UNKNOWN对账。

| 待决合同层 | 必须回答的最小问题 | 批准前安全默认 |
| --- | --- | --- |
| M04调用身份 | 相同tenant/task/turn/key是否严格指向同一tool_binding/tool/version/canonical_args_hash？冲突如何分类？历史键是否重复？ | 同键异参/工具为冲突，不启动下一次外部调用；既有SQL组合UNIQUE不冒充P0B-05约束 |
| M05外部操作身份 | M04稳定Invocation与M05幂等键之间是一对一还是派生关系？授权epoch发生变化时只允许查询旧Receipt还是可受控再次执行？ | 撤权或epoch变化先DENY新动作；原UNKNOWN只能可信查询/对账，不能以新epoch产生重复外部副作用 |
| Receipt映射与跨模块校验 | `invocation_id`、`receipt_ref`、`external_operation_ref`、`canonical_args_hash`与M04 SQL列的tenant/task/turn主体如何绑定？M05如何保证同键异参拒绝？ | 任何hash/subject/tool不匹配均HOLD，不能把SQL唯一索引冲突当成已签发或已核实的Receipt |
| 物理实现与保留 | 唯一索引是M04基础表、M05外部去重存储，还是两级各自必要？Receipt Archive谁写、如何put-once、回收、保留及恢复？ | 不新增第二个Invocation/Receipt权威库；Owner确定精确Before/After、DDL/Schema、迁移、负向/并发测试后才能实施 |

**建议的设计收敛次序（非批准）：** 先冻结同一业务意图的M04 Invocation身份与键稳定性，再冻结M05外部operation/Receipt去重映射；将当前M01 Guard作为每次执行前置判断，不允许权限epoch变化自动生成新的外部副作用；最后按Owner批准的两级约束做同键并发、异参、UNKNOWN、撤权、外部已执行但Receipt写入失败的合成验收。P0B-05、P0B-10、P0B-12与M04-CR-06/DEC-M04-06必须共同裁决，12项机器签核仍保持PENDING。

### 4.1.1 双层幂等身份与授权版本隔离（2026-11-14；推荐裁决，未批准）

本节把M04-CR候选与P0B-05进一步收敛为两个不同的身份合同。**不能把M04任务内调用去重键直接等同于M05外部副作用幂等键，也不能把授权版本变化作为同一外部操作生成新幂等键的理由。**

| 层级 | 要识别的对象 | 推荐身份与作用域 | 同键冲突/重放语义 |
|---|---|---|---|
| M04 Invocation | 一次Agent任务中的工具调用账本记录 | 保留PR #35候选 `UNIQUE(tenant_id, task_id, turn_id, idempotency_key)`；该key绑定subject、tool/binding、tool_version、canonical_args_hash及调用节点 | 同键同内容返回原Invocation；同键异工具、异主体、异参数或异版本返回`IDEMPOTENCY_KEY_REUSE_CONFLICT`，不得发起M05调用。现有canonical_args唯一约束冲突也必须读取并比较原记录，不可把SQL冲突当作Receipt成功 |
| M05外部操作 | 一笔可能产生外部副作用的业务意图 | 单独定义稳定的`external_operation_key`；推荐以tenant、subject、稳定且版本无关的`provider_operation_namespace`和M04提供的`operation_intent_ref`确定。Provider账户/逻辑操作类型属于命名空间；Adapter、ToolBinding和协议版本仅记入Receipt，不参与同一业务操作键的重生成。可用M05受控HMAC派生，但首次生成后必须持久化并跨密钥轮换保持原值；不得纳入`authorization_ref`、`authorization_epoch`、动态`scope_fingerprint`、task/turn/worker/trace | 同一业务意图在新Worker、新Turn或新Task恢复时沿用同一外部键；同键同canonical_args_hash只能复用/查询既有操作，不得再产生一次副作用；同键异参必须拒绝并进入冲突审查。Provider账户或操作语义发生实质变化时HOLD并人工裁决，不得悄悄换命名空间重发 |

**P0B-05旧候选的处理：** 原`authorization_ref + authorization_epoch + tool_binding_ref + scope_fingerprint + idempotency_key`组合会因授权版本或Binding版本变化而改变外部键，不能保证同一业务意图跨Task/Turn/Worker保持单一副作用身份。上表After建议替代该旧候选；这是技术建议的修订，不是机器签核或Owner批准。授权变化仍必须阻止未获许可的新副作用，但不得把它转化为一笔新的外部操作身份。

**字段命名建议：** M04继续使用`idempotency_key`表达任务内Invocation重放身份；M05候选Receipt中的同名字段建议改为或明确别名为`external_operation_key`，避免误认为二者具有相同作用域。`external_operation_key`是调用方提供给Provider的稳定去重身份；`external_operation_ref`是Provider执行后返回的外部操作引用；`receipt_ref`是M05签发的不可变回执引用，三者不能互换。若M04现有`idempotency_key`不能保证同一业务意图跨Task/Turn复用，则需由M04/M05 Owner决定在既有DTO中增加逻辑`operation_intent_ref`；不先建第二套Invocation/Receipt表。

**授权版本边界：** `authorization_ref`、`authorization_epoch`、`scope_fingerprint`必须保留在每次调用的授权证据/Receipt上下文中，但不参与稳定外部操作键的重新生成。每次新副作用仍必须由M01重新Guard；epoch或scope变化时先DENY/HOLD，不得因换epoch产生新外部键。原操作为UNKNOWN时，只能在M01批准的只读Reconciliation purpose/Port下查询原操作；若该读取也未获授权，继续UNKNOWN/HOLD，不得重发。Provider不支持幂等且不能可靠查询状态的不可逆工具，不允许自动重试。

**最小验收向量（全部合成）：**

1. 同一tenant/task/turn/key与相同tool/version/hash并发提交，只产生一个M04 Invocation。
2. 同一M04 key改主体、工具、版本或args hash，返回冲突且M05调用次数为0。
3. 同一业务意图跨Worker重启、重规划、Task/Turn变化，M05仍得到同一个external_operation_key；已执行操作只返回/查询原结果。
4. 同一external_operation_key但不同canonical_args_hash，M05拒绝，不覆盖原Receipt。
5. 外部执行后本地断网或Receipt写入失败，恢复后仍使用原external_operation_key并先对账，不产生第二次副作用。
6. authorization_epoch/scope_fingerprint变化，外部键保持不变；M01拒绝新副作用，只有单独获批的只读对账可继续。
7. 新的、明确独立的用户业务意图才生成新operation intent key；不得仅因新Task、新Turn、新Worker或模型重试就生成新键。

**Owner裁决责任：** M04确认本地key的生成者、稳定期及跨Task/Turn复用；M05确认外部key派生、Provider命名空间和Receipt Archive唯一约束；M01确认执行与只读对账分别适用的Guard；M00确认审计/事件不承担业务幂等权威；Security/Privacy确认HMAC密钥、日志与留存；QA/M17确认上述正负向和并发验收。P0B-05/08/10/12与M04-CR候选须联合裁决。**本节是推荐After，不是Owner签核；当前12项机器签核仍保持PENDING。**
### 4.2 两份候选Receipt JSON Schema与根级SQL的实际差异（2026-11-10静态核对）

本次逐项读取 `p0b_m05_tool_execution_receipt.schema.candidate.json` 与 `p0b_m05_tool_reconciliation_receipt.schema.candidate.json`，并与PR #34根级`core_contracts.sql`的`m04_tool_invocations`比较。下表仅列可复核的**Schema/业务语义差异**，不是新增已批准字段；两份Schema都仍是P0-B隔离候选。

| 差异位置 | 现有合同表现 | 必须通过P0B决议明确的最小After/验证 |
| --- | --- | --- |
| 租户身份与复合主键 | 两份M05候选Schema均无显式tenant_id/tenant_ref字段；ExecutionReceipt含可空subject_ref，ReconciliationReceipt不含subject_ref。M04 invocation的SQL主键实际为 `(tenant_id, invocation_id)`，`invocation_id`并非单独全库唯一保证 | P0B-02/10/12须决定是增加受信tenant绑定字段还是用不可伪造的Owner受控查询上下文关联；无论哪种，原回执、Invocation和每次对账都必须同tenant/subject/task，跨租户或无唯一匹配立即DENY；不能仅凭自由文本invocation_id跨库查询 |
| 已成功调用的结束时间 | ExecutionReceipt的`allOf`中`tool_status=SUCCEEDED`仅在`then.properties.ended_at`约束类型/格式，**没有把`ended_at`加入该分支`required`**；所以省略ended_at仍可能通过Schema结构验证，与本文件P0B-06“SUCCEEDED要求结束时间”不一致 | P0B-06确认成功终态结束时间的必填性，并同步Schema/生成器/黄金向量和成功缺失ended_at负向测试；在批准前不能声称Schema已强制此不变量 |
| Actor/Service身份不能为空 | ExecutionReceipt的anyOf要求actor_ref或service_ref为字符串，但两者属性仅有类型与maxLength，没有非空minLength，因此空字符串可通过该类型检查；仅凭Schema无法证明是可信注册身份 | P0B-03/04冻结非空身份、M01注册/授权、delegation与PUBLIC场景；拒绝空身份、伪造service及不受信代表行为，最终由认证端口校验，不将hash当签名 |
| Hash规范跨合同不一致 | ExecutionReceipt的receipt_sha256/canonical_args_hash、ReconciliationReceipt的response_hash均接受大小写hex（`[a-fA-F0-9]`）；M04 SQL的canonical_args_hash CHECK只接受小写hex（`[0-9a-f]`） | P0B-05/11先裁定共同规范化字节、大小写、签发算法、版本及兼容输入；SQL/Python/JSON Schema做同输入黄金向量与大小写负向测试，不能由字符串小写转换伪造有效签发 |
| 跨文档和事件顺序 | 两份Schema只能做单对象结构与部分状态轴判别；不能验证`original_receipt_ref`与Invocation属于同租户/主体，或对账attempt_no连续、supersedes链不分叉、UNKNOWN未重发 | P0B-07/08/09/12决定受控Owner Port、唯一键和追加式事务/幂等规则；故障注入覆盖副作用已执行但回执未入档、重启后重放、错租户旧Receipt和并发对账竞争 |

**实现范围门禁：** 这里不修改候选JSON Schema或SingleSource。先由P0B-02/03/05/06/07/08/09/10/11/12 Owner逐项确认After和受信Port，再统一处理同一套候选Schema与测试；P0B机器签核文件中12项`approval_status=PENDING`不变。历史PG16合成测试不能证明上述新增Schema边界、真实供应商操作或生产身份认证已通过。
## 5. 已有测试与未覆盖项

| 测试组 | 当前结果 | 说明 |
|---|---|---|
| 成功/失败/已确认副作用/UNKNOWN | PASS | PG16合成环境 |
| 幂等同参重放/异参冲突 | PASS | 含并发竞争 |
| 对账追加、连续attempt、原回执不可变 | PASS | PG16合成环境 |
| 状态组合、身份约束、权限拒绝 | PASS | 候选表/角色 |
| 进程崩溃与外部副作用后Receipt持久化失败 | NOT_RUN | 需要故障注入器 |
| 真实供应商回调/查询一致性 | NOT_RUN | 需批准Mock契约与测试供应商 |
| M04生产Invocation映射 | NOT_RUN | M04 Owner/CR前置 |
| 留存/删除/法律保留/灾备 | NOT_RUN | Security/Privacy/数据Owner决议 |

## 6. Owner签核记录

| Owner | 签核范围 | 账号/签名 | 结果 | 证据/CR | 日期 | 状态 |
|---|---|---|---|---|---|---|
| M04 | P0B-01/02/05/09及M04状态映射 | 待填写 | 待决 | 待分配CR | — | PENDING |
| M05 | P0B-01至12 Receipt/对账合同 | 待填写 | 待决 | 待分配CR | — | PENDING |
| M01 | 身份/授权/PUBLIC调用/撤权 | 待填写 | 待决 | 待分配CR | — | PENDING |
| M00 | Audit/Worker/事件/存储边界 | 待填写 | 待决 | 待分配CR | — | PENDING |
| Security/Privacy | 敏感字段/加密/RLS/留存/删除 | 待填写 | 待决 | 待分配CR | — | PENDING |
| QA/M17 | 断言与证据映射 | 待填写 | 待决 | 待分配CR | — | PENDING |

## 7. 放行条件

P0-B正式合同只有在上述Owner签核、正式CR批准、Schema进入SingleSource、M04映射通过、故障注入测试补齐、数据库与权限验收通过后才能标记APPROVED。当前状态仍为CANDIDATE / NOT_APPROVED；不得创建生产表、API或开放不可对账的副作用工具。

## 8. 2026-11-04 PG16补充故障恢复证据

最新PG16 Run #170 在PostgreSQL 16.15一次性合成数据库执行成功：

- Run：https://github.com/olala95/allgongnengyixue/actions/runs/41817976497
- 本批PG16工作流合计97项测试通过，包含原始40项PG16集成测试、18项新增Release Gate测试、6项P1-F PG16参考测试、15项P0-C事件测试、11项SyntheticActivationAdapter测试和7项虚拟用户/Independent Judge测试。
- 新增的18项Release Gate测试中，2项专门验证外部Mock Provider已提交副作用、M05 Receipt Archive写入失败、相同幂等键恢复查询和追加式ReconciliationReceipt，确认不会再次执行外部副作用；另1项验证相同幂等键异参冲突拒绝。
- Evidence report SHA-256：1867980212bea0e7bed4cefcd046ab4426bcdfd1015e2eef7bf6b31f607e7b23。
- Artifact ID：13316165223。
- 900节点Independent Judge仍为PASS / INDEPENDENT_900_NODE_ORACLE_MATCH。

这补上了“外部服务已执行但Receipt存储失败”的合成恢复路径。它仍是Mock Provider和候选合同测试，不是实际第三方服务或生产Receipt Archive故障演练。

## 9. 当前决议状态

- 技术决议提案与测试证据已形成；M05/M04/M01/M00/Security/Privacy/QA的Owner签核和正式CR仍未完成。
- 因此本文件仍为CANDIDATE / NOT_APPROVED；不得将测试通过解释为正式Receipt合同已批准。


## 10. 机器签核登记

12项决议的机器状态登记已单独建立：
- 文件：p0b_m05_receipt_owner_signoff_register.json
- 当前：12/12决议PENDING；M04/M05/M01/M00/Security/Privacy/QA全局签核均PENDING；正式CR编号为空；production_contract_enabled=false。
- 机器登记由CI校验，避免只改Markdown文字而遗漏审批状态。任何Owner签字都必须记录真实账号、正式CR、证据引用和签署时间。
