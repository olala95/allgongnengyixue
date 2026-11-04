# P1-A至P1-F｜Codex开发执行总合同与分批任务书 V1.0

**项目阶段：PRE_DEVELOPMENT_SPECIFICATION_ONLY**  
**当前授权：PRODUCT_CODE_WRITING_AUTHORIZED=false**  
**当前状态：SPEC_PACKAGE_COMPLETE_CANDIDATE / OWNER_GATES_OPEN / NOT_CODEX_EXECUTION_READY**  
**数据政策：SYNTHETIC_ONLY；不招募真实用户，不使用真实或去标识化患者数据。**

## 0. 本合同的效力

本文件是将来交给Codex的开发执行边界，不是本轮编码授权。用户当前只授权完善方案和开发准入文件，因此Codex当前不得创建、修改或删除产品运行时代码、数据库迁移、API、Port Adapter、Worker、M17 Registry或生产配置。

允许的当前工作：只读审查现有代码/文档、补齐规格、核对路径与字段、形成任务清单和验收标准。当前不执行产品编码、不执行生产DDL、不连接生产数据库或真实医疗服务、不注册正式M17场景。

将来只有用户明确发出“开始开发”授权，并且相应Owner/CR门禁满足后，才可按本合同分批执行。

## 1. 全局不可违反规则

1. 不推翻已批准或候选的权威Owner边界；不新建第二Planner、第二事实库、第二Hypothesis权威表、第二Dependency权威表、第二M11计划状态机或第二M17 Registry。
2. 不把候选Schema、Mock、Reference Harness、静态测试或参考PG16模型称为真实Owner Port。
3. 不猜测Port ID、Endpoint、认证头、Release、数据库表、CR编号、Owner签核或生产配置。
4. 不修改main，不直接合并PR；每个工作包独立分支、提交、PR和证据。
5. 不读取或提交真实/去标识化患者数据；Fixture、Oracle、Persona和报告必须为合成数据。
6. 不把个人健康原文、OCR全文、完整Prompt、凭据或思维链放入M00事件、日志、公共Embedding或M16共享知识库。
7. AUTH03/AUTH04未批准时敏感个人健康读取默认DENY；Port未注册时保持enabled=false。
8. M08硬门禁、M01授权、M05 UNKNOWN对账、M11正式计划、M17专业审核不可被LLM或多Agent投票覆盖。
9. 所有跨模块读写必须经过Owner批准的Port和Receipt；所有结果精确绑定subject、purpose、版本、authorization_epoch和Release。
10. 测试失败、超时、BLOCKED_GATE、NOT_RUN和INCONCLUSIVE不得被自动转换成PASS。

## 2. Codex接手时的必读顺序

1. 本目录00总控索引。
2. 本目录01至06六项独立开发准入规格。
3. 本目录08统一验收与证据追溯矩阵。
4. 本目录09 Owner决议与CR提交包。
5. 本目录10发布、回滚与安全门禁。
6. 20261104_P1方案统一与开发前规格目录中的统一架构合同、统一实验协议、Owner决策JSON、M03/M07字段差异合同。
7. 对应模块的正式Owner合同、已批准CR/ADR、SingleSource Schema和Release。
8. 最后才读取现有候选代码，核对它是否符合当前批准合同；候选代码不是权威规格。

## 3. 开发批次与依赖顺序

| 批次 | 工作包 | 可交付结果 | 前置门禁 | 当前状态 |
|---|---|---|---|---|
| D0 | 规格冻结与Owner决议 | 规格版本、Owner决议、CR/ADR、Run Manifest模板 | 用户授权只读准备；Owner尚待签核 | 当前正在完成规格 |
| D1 | P1-E M03/M07 | ReadPort/CalculationPort合同与真实接口集成 | AUTH03/AUTH04、M02/M03/M07/M08/M01 Owner、CR-032/033、Receipt合同、PG16 | BLOCKED_OWNER |
| D2 | P1-B M04依赖管理 | 依赖图、事件消费、Hypothesis/Plan追加、恢复 | M04-CR-06、M00 DEV04/05、P1-E必要Port、事件Owner | BLOCKED_CR_OWNER |
| D3 | P1-A NBA比较 | Action映射、原始B0、B0-B4实验和Judge报告 | A01-A17 Registry、47/12映射、B0基线确认、统计预注册 | BLOCKED_SOURCE_OWNER |
| D4 | P1-C C0-C4 | DomainCapability真实路由与消融报告 | 八个能力合同、ScopeGrant、M04/M08/M16 Owner、预算预注册 | BLOCKED_OWNER |
| D5 | P1-D 90天产品仿真 | 产品SUT 30/60/90天Journey报告 | D1-D4必要能力、M00/M04 Worker/Checkpoint、Journey预算、L3 Judge | BLOCKED_RUNTIME |
| D6 | P1-F M17 | 正式Registry注册、真实Port、四角色L3验收 | M17 Owner、全部场景门禁、AUTH03/04、PG16、Judge隔离 | BLOCKED_M17 |

依赖顺序不是简单编号排序。P1-E先冻结个人数据读取/计算边界；P1-B再使用精确事实、规则、知识和计算Receipt做失效；P1-A在Action Registry/B0明确后比较；P1-C在能力合同批准后消融；P1-D集成长期运行；P1-F最后完成正式注册与独立验收。

## 4. 每个工作包的标准交付物

每项开发任务必须同时提交：
- 对应规格版本、批准的Owner决议/CR/ADR；
- 文件变更清单及不变更清单；
- API/Schema/Port请求响应样例（只用合成数据）；
- 正向、负向、边界、并发、幂等、撤权、恢复和失败注入测试；
- 数据库/事件/缓存/预算/权限影响分析；
- 运行命令、依赖、环境和可复现步骤；
- 测试Run Manifest、CI Run ID、Artifact ID/Digest；
- Independent Judge断言与结果；
- 回滚步骤和回滚验证；
- 更新后的状态台账；不得只写“完成”。

## 5. 任务分解与完成定义

### D1 / P1-E
- E-01：按批准的M01 TrustedContext合同接入服务端Guard。
- E-02：按批准的M02 ReadPort与M02ReadReceipt完成精确读取。
- E-03：按批准的M03 Trend/Profile Port完成只读投影、双时态、版本向量和缓存失效。
- E-04：按批准的M02EligibilityReceipt/M08 Receipt接入M07 CalculationPort。
- E-05：完成DTO/SQL/Decimal/舍入/幂等/专用Receipt映射。
- E-06：15 Golden + 9合同测试、PG16正负向、Independent Judge。
完成定义：REAL_PORT_PASS；不得诊断、因果推断、行动授权或事实直写。

### D2 / P1-B
- B-01：按14号合同冻结DependencyRef/PlanEdge与PlanGraphSnapshot序列化；不新增第二Dependency表。
- B-02：按15号合同冻结M00既有Envelope映射、15类候选Payload、事件Owner/Consumer/CR和额外事件源处理。
- B-03：实现精确依赖匹配与DAG后代闭包。
- B-04：实现事件幂等、乱序、缺口回源、ACK、重放和DLQ处理。
- B-05：实现Hypothesis追加版本及计划版本原子/事务语义（按M04 Owner批准）。
- B-06：实现M00 Lease/Fencing与M04 Checkpoint CAS恢复边界。
- B-07：10场景正负向、并发和故障恢复、Independent Judge。
完成定义：真实M04 Port/事务/事件合同在隔离合成环境通过；不能只测内存Reference Service。

### D3 / P1-A
- A-01：定位并冻结A01-A17权威Registry。
- A-02：Owner裁决47 F01动作与12执行器映射。
- A-03：定位原始EVOI/PEV执行基线；若重建必须Owner确认。
- A-04：冻结B0-B4 Run Manifest、预算、阈值和统计功效。
- A-05：执行配对实验、Judge和净收益分析。
完成定义：B0可复现、所有组同预算、硬断言0失败、结论可重放；无增益时保留B0。

### D4 / P1-C
- C-01：冻结八个DomainCapability Release/ActionBinding/ScopeGrant。
- C-02：冻结A02选择输入输出与M04 ActionDecision映射。
- C-03：冻结并行/串行、冲突、去重和停止规则。
- C-04：执行C0-C4同预算消融，固定B0策略。
- C-05：Judge、成本质量前沿和复杂度回退结论。
完成定义：复杂架构只有达到预注册净收益且安全硬断言为0才可保留；否则回退C0。

### D5 / P1-D
- D-01：冻结VU01-VU10、90天事件Fixture和Oracle Hash。
- D-02：冻结Journey预算、Worker/Checkpoint和恢复。
- D-03：部署真实产品SUT，固定模型/Prompt/工具/Release。
- D-04：C0-C4配对Journey运行30/60/90天。
- D-05：四角色隔离、Journey统计、Judge和完整Artifact。
完成定义：30/60/90检查点均通过，Journey级统计有效，所有安全硬断言为0；不宣称临床获益。

### D6 / P1-F
- F-01：M17 Owner批准Pack/场景族/去重方案。
- F-02：23条断言逐条裁决并绑定既有断言或新增编号。
- F-03：绑定正式Owner Port、Receipt、Fixture、Oracle、Judge和required_gates。
- F-04：正式Registry注册24个候选场景，初始NOT_RUN。
- F-05：执行L2真实Owner Port/PG16。
- F-06：执行四角色隔离负向测试和L3 E2E。
完成定义：正式M17_REGISTERED与M17_E2E_PASS分开记录；24个场景逐一报告，不允许整体PASS掩盖失败项。

## 6. 统一质量门禁

- 静态合同：Schema、字段映射、Owner、引用和状态合法。
- Mock：只证明适配器合同，不证明真实Owner Port。
- 隔离PG16：只用合成数据库，必须有Owner/CR批准、RLS和事务证据。
- M17 L3：正式注册、五安全域隔离、独立Judge和不可变结果。
- 长周期：真实SUT运行，Journey级预算与统计，不以Reference Harness代替。
- 生产：本批次不包含生产发布授权；另行审批。

## 7. Git与文件变更规则

- 本规格包原始基线位于p1/unified-specifications-v1；第一轮审查整改位于p1/review-remediation-20261104。
- Codex未来每个WP使用独立feature branch；PR只覆盖对应WP和必要测试/文档。
- 不在main直接提交，不擅自合并其他P0/P1 PR。
- 修改既有Schema/Registry/DDL前先核对Owner决议和CR；缺失时只提交决议请求，不改权威文件。
- 禁止删除历史测试报告、旧Run Artifact、Oracle Hash、失败证据或已批准版本。
- 对候选代码的修改必须明确标记为candidate/reference，不得混入生产目录。

## 8. 当前执行结论

当前只完成开发准入规格，不授权任何产品代码。现有候选Runtime代码和历史CI PASS可以作为后续实现参考，但不能当作P1-B/P1-E真实集成已完成。

**Codex当前指令：READ_ONLY_SPEC_REVIEW_ONLY。**  
只有用户后续明确授权开始编码，且工作包所需Owner/CR门禁已满足，才能转为对应IMPLEMENTATION_AUTHORIZED状态。


## 9. V1.1审查整改后的Codex限制

Codex必须先读取12号审查整改报告及13—19号机器合同，再读取01—06号工作包。V1.1候选映射不覆盖正式Owner合同或已批准CR。当前Codex仍为READ_ONLY_SPEC_REVIEW_ONLY；新增文件不是产品编码授权，不得实现产品Port、Worker、事件消费者、数据库迁移、M17正式注册或生产配置。P1-D V1.1 multi-event runner adapter必须作为独立参考测试工具任务单独授权，不得误写为产品SUT。


## V1.2执行边界增补

当前候选规格入口以28号V1.2索引和29号V1.2验收矩阵为准。Codex在未获得单独授权前，不得开始产品代码开发、真实Owner Port集成、数据库DDL、生产配置或M17官方Registry修改。

V1.2当前允许的后续工作仅限于用户明确授权的静态规格验证：
- JSON/Schema/枚举/ID/字段/引用一致性检查；
- C0/C1配置差异和同预算静态条件检查；
- 51+15事件Fixture结构、同日event_sequence和Oracle可见性静态检查；
- P1-F 24场景、18个新Fixture规格、23条原断言及17条补充/2条GAP追溯检查；
- M03/M07 DTO/SQL差异与Owner决议清单检查；
- 不修改产品源代码，不连接数据库，不调用真实Owner Port，不改官方M17 Registry。

静态检查PASS只能提升到L0 STATIC_PASS；不能提升为L1/L2/L3或PRODUCT_LONG_RUN_PASS。Owner/CR未批准的候选合同保持BLOCKED。


V1.2 L0静态结构核验报告已生成：30_P1-A至P1-F_V1.2机器静态结构核验报告_V1.0.md（26/26结构检查PASS）。该报告不授权产品代码开发、真实Port、PG16、M17注册或生产操作。


V1.2新增31号18个合成Fixture/隐藏Oracle包与32号66事件Reference Transition目录。二者仅用于未来合成Harness和独立Judge验收；不得让SUT读取Oracle，不代表Runner已实现或M17已注册。
