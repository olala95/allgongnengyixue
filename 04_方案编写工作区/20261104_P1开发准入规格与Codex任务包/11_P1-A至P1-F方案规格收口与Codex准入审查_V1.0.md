# P1-A至P1-F｜方案规格收口与Codex开发准入审查 V1.0

**审查范围：** P1-A、P1-B、P1-C、P1-D、P1-E、P1-F及统一实验、Owner决议、Codex任务、验收、发布回滚文件。  
**审查结论：** REVIEW_REMEDIATION_V1.2_ADDED；OWNER_GATES_OPEN；DEV_GATE_BLOCKED；PRODUCT_CODE_WRITING_NOT_AUTHORIZED。  
**审查方式：** GitHub仓库现有文档、Schema/候选合同、候选运行时代码、历史CI证据交叉核对；本报告不宣称重新运行历史CI。

## 1. 最终结论

P1-A至P1-F的开发前规格已形成一套互相引用的候选交付包，足以作为下一阶段Owner决议和Codex只读审查的输入。

但目前不能宣布“P1六项全部工程完成”或“Codex可直接开始产品编码”。原因是若干权威来源、真实Port、CR/ADR和M17注册仍未批准。方案规格收口与真实工程集成是两个不同阶段。

## 2. 本轮新增交付

| 文件 | 解决的问题 |
|---|---|
| 01 P1-A开发准入规格 | B0-B4实验、47动作/12执行器映射、B0源缺口、统计和回退 |
| 02 P1-B开发准入规格 | DependencyRef/PlanEdge、事件源、失效算法、Hypothesis/Plan追加、并发恢复 |
| 03 P1-C开发准入规格 | 八个能力合同、ScopeGrant、C0-C4、冲突、停止和实验 |
| 04 P1-D开发准入规格 | 90天SUT、Persona/Seed/节点分母、Journey统计和累计预算 |
| 05 P1-E开发准入规格 | M03/M07字段、Receipt、DTO/SQL、幂等、数值精度和错误合同 |
| 06 P1-F开发准入规格 | 24个场景、23条断言、Pack 9、四角色隔离和L0-L3 |
| 07 Codex执行总合同 | Codex权限边界、开发批次、任务拆分、完成定义和Git规则 |
| 08 统一验收矩阵JSON | 场景分母、实验变体、硬断言、门禁、证据字段 |
| 09 Owner/CR提交包 | 24项决议请求、责任Owner、推荐安全默认、签核模板 |
| 10 发布回滚策略 | 环境隔离、功能开关、各WP回退、授权熔断 |
| 11 本审查报告 | 规格完成范围、仍未关闭的真实门禁 |

## 3. 六项逐项准入判断

| 工作包 | 规格是否足以进入Owner审查 | 真实开发/运行状态 | 主要阻断 |
|---|---|---|---|
| P1-A | 是 | NBA实验NOT_RUN | A01-A17 Registry未定位；47/12映射待Owner；原始B0执行器缺失 |
| P1-B | 是 | 候选计划图依赖服务存在；完整依赖运行时未获批 | Hypothesis依赖层、M00事件消费、M04原子追加、真实PG16 |
| P1-C | 是 | 参考路由通过；C0-C4 NOT_RUN | 八个能力Owner/Release/ScopeGrant未全部批准 |
| P1-D | 是 | 90天参考Harness通过；产品SUT NOT_RUN | 产品运行时、Journey预算、Worker/Checkpoint、L3 Judge |
| P1-E | 是 | 参考分析通过；真实Port未实现/未启用 | M02 Read/Eligibility Receipt、M03/M07 Port、AUTH03/04、DTO/SQL差异 |
| P1-F | 是 | 候选场景覆盖与Mock/PG16参考证据存在；官方注册0/24 | M17 Owner裁决、真实Owner Port、四角色物理隔离和L3 |

## 4. 已经明确的关键设计决定

1. P1-A的B0必须是原EVOI/PEV基线；如重建，必须标记并经M04 Owner确认，不能弱化基线。
2. P1-B首期由PlanGraphSnapshot.nodes[].dependency_refs保存DependencyRef；PlanGraphSnapshot.edges保存PlanEdge；不存在独立DependencyEdge对象或第二Dependency表；假设和计划版本必须追加，不覆盖历史。
3. P1-C的八个DomainCapability ID不扩张；ANALYTICAL_CAPABILITY不是第九个干预领域；Scope采用INTERSECTION_ONLY。
4. P1-C和P1-D主实验固定B0，避免NBA与架构消融两个变量混淆。
5. P1-D统计单位是Persona×Seed Journey，不是每日节点；五组90天全量为13,500个架构节点观测。
6. P1-E必须先M02 ReadPort取得精确版本与Receipt，再调用M03 Trend Port；M07只执行已发布算子并返回Receipt。
7. P1-F的24个PHR场景与23条断言仍是候选，Pack 9须由M17 Owner批准；PHR-002必须保留正向读取控制。
8. L0/L1/Reference/PG16参考证据不能升级成真实Owner Port、M17 L3或产品长周期PASS。
9. 全部验证使用合成数据，不招募真实用户，不使用真实或去标识化患者数据。
10. 本轮不修改main、不合并PR、不启动产品编码、不执行生产DDL。

## 5. 仍然开放的Owner/CR决议

### P1-A
- A01-A17完整Registry权威来源与版本。
- 47个F01动作、12个ActionExecutionContract代码与Owner/Port/Receipt映射。
- 原始EVOI/PEV执行基线定位或规格重建批准。

### P1-B
- M04-CR-06：PlanGraphSnapshot、PlanNode.dependency_refs/DependencyRef、PlanEdge、Hypothesis/Plan版本追加与原子事务边界。
- M00 DEV04：事件Envelope、消费者、幂等、顺序、ACK、重放与DLQ。
- M00 DEV05：Worker Lease、Fencing、Checkpoint指针和恢复。
- M07/M11/M05/M03事件源缺口：事件或权威回源策略。

### P1-C
- 八个DomainCapability合同、Release、ActionBinding、ScopeGrant和Owner批准。
- A02与M04能力选择/ActionDecision边界。

### P1-D
- Journey累计Token/工具/成本/墙钟/重试预算。
- 产品SUT运行时、Worker/Checkpoint与90天阶段门槛。
- M17/QA统计方案与Judge独立性。

### P1-E
- M02ReadReceipt与M02EligibilityReceipt的权威模型。
- M01 TrustedContext内部服务端传输。
- M03 PersonProfileProjection归属、missing_reason无损映射、字段级来源证明。
- M07 DTO/SQL/Decimal/舍入/幂等/专用Receipt映射。
- AUTH03/AUTH04、CR-032/033、PG16真实Owner Port。

### P1-F
- Pack 9场景族和24个场景去重。
- 23条断言逐条复用/合并/新增裁决。
- AUTH03/AUTH04、真实Owner Port、Judge RLS、ResultWriter和四角色物理隔离。
- G-EVAL-02/05、G-P0D-01/02等门禁。

完整责任人、推荐安全默认和签核模板见09号Owner决议文件；机器台账见既有统一Owner决策JSON。

## 6. Codex开发准入判断

| 准入层 | 当前判断 |
|---|---|
| 规格文件完整性 | SPEC_PACKAGE_COMPLETE_CANDIDATE |
| 工作包任务拆分 | 已形成候选任务书 |
| 统一验收矩阵 | 已形成机器可读候选矩阵 |
| Owner签核 | PENDING |
| CR/ADR批准 | PENDING |
| 真实Owner Port | NOT_ENABLED |
| 真实PG16 Owner集成 | NOT_RUN/BLOCKED_GATE |
| M17正式注册 | 0/24 |
| 四角色L3 | NOT_RUN |
| 产品代码授权 | false |
| 生产发布授权 | false |

因此当前只允许Codex做READ_ONLY_SPEC_REVIEW_ONLY。不能因本轮文档补齐而自动进入代码实现。

## 7. 最终准入清单

- [x] P1-A独立开发准入规格。
- [x] P1-B独立开发准入规格。
- [x] P1-C独立开发准入规格。
- [x] P1-D独立开发准入规格。
- [x] P1-E独立开发准入规格。
- [x] P1-F独立开发准入规格。
- [x] Codex开发执行总合同与分批任务书。
- [x] 统一验收用例与证据追溯矩阵。
- [x] Owner决议与CR提交包。
- [x] 发布回滚与安全门禁。
- [x] 统一索引及阶段状态。
- [ ] Owner签核完成。
- [ ] CR/ADR审批完成。
- [ ] 真实Owner Port合同和Port ID注册。
- [ ] AUTH03/AUTH04及M04-CR-06/M00 DEV05等适用门禁关闭。
- [ ] M17正式注册和四角色隔离验收。

**结论：** 本轮完成的是“P1-A至P1-F开发前规格与准入文件收口”，不是“P1-A至P1-F真实工程实现完成”。下一步应先逐项取得Owner决议和CR/ADR批准，再由用户明确授权Codex进入编码。 


## 8. V1.1第一轮独立审查整改复核

第一轮审查发现4项S1、9项S2和4项S3问题。整改报告及13—19号机器映射已加入本目录，详见12号文件。本轮已修订P1-B依赖对象与M00 Envelope映射、P1-C C0-C4实验差异、P1-E M03/M07字段映射、P1-A原始动作无损保留、P1-D多事件Fixture和P1-F Staging Adapter。

**审查结论更新：** 规格候选层的主要结构冲突已被显式修订或转为Owner/CR待决项；不能据此关闭Owner门禁或进入产品编码。独立静态验证、P1-D Runner适配、Owner签核、CR/ADR、真实Port、PG16和M17 L3仍未完成。当前分支为p1/review-remediation-20261104；产品代码授权、真实用户测试、生产数据库访问和生产DDL授权均为false。


## 11. V1.2第二轮独立审查与整改增量

**状态：V1.2_REMEDIATION_ADDED / OWNER_GATES_OPEN / DEV_GATE_BLOCKED。**

### 11.1 已补充的机器规格

| 文件 | 补充内容 | 当前边界 |
|---|---|---|
| 20号 | 47条F01动作与Owner/Executor候选映射 | 6条候选执行器匹配，仍待Owner批准；其余不强行映射 |
| 21号 | 15类事件与现有M04枚举兼容 | 新DependencyKind/ChangeEvent不进入运行时枚举 |
| 22号 | C0/C1逐场景静态路由 | 20条路由均为候选，不可调用 |
| 23号 | Capability批准、撤销、Hash、ScopeGrant门禁 | 失败关闭规则候选，未获Owner批准 |
| 24号 | P1-D多事件Runner Adapter | 66事件Fixture适配合同，尚未实现/运行 |
| 25号 | P1-F 24场景与断言补齐 | 18个新合成Fixture规格；17条PARTIAL补充；2条GAP |
| 26号 | M03/M07 DTO/SQL差异 | 8组模型字段核对不等于SQL/Port通过 |
| 27号 | 跨文件一致性和Owner决议增补 | 仅候选决议，正式CR编号由Owner分配 |

### 11.2 第二轮复核结论

- P1-A：47条源动作完整保留；6条候选执行器匹配；41条没有安全、明确的执行器匹配，必须由Owner确认对应Port或保持UNMAPPED。
- P1-B：现有10种DependencyKind和7种ChangeEvent作为唯一运行时枚举；候选新增值仅进入候选字段。15类业务事件仍0注册、0订阅、NOT_RUN。
- P1-C：10个场景已形成C0/C1共20条静态路由候选；所有能力仍OWNER_REVIEW_REQUIRED，Release/ScopeGrant/Owner引用尚未批准。
- P1-D：V1.0的51条事件均保留原字段，V1.1追加15条，总计66条；同日多事件共4组。Runner仍不兼容，NOT_RUN。
- P1-E：8组模型字段已核对；M07幂等键、telemetry输出和Decimal(38,12)仍待Owner裁决。
- P1-F：24个场景中6个有M04来源引用、18个需独立合成Fixture/Oracle；23条断言为4 DIRECT、17 PARTIAL、2 GAP。官方Registry仍0/24注册、0/24 PASS。

### 11.3 跨文件合同修正

当前权威对象边界统一为：
- 外部Owner依赖：PlanNode.dependency_refs[]中的DependencyRef。
- DAG节点关系：PlanGraphSnapshot.edges[]中的PlanEdge。
- 不存在独立DependencyEdge运行时对象或第二Dependency表。

本文件已修正原有活动条款中的旧DependencyEdge表述。历史审查报告中对旧问题的描述保留，不改写历史证据。

### 11.4 最终开发准入裁决

**P1-A至P1-F仍全部BLOCKED。**

本轮新增内容只完成候选规格补齐，不代表：
- Owner或CR已批准；
- 产品代码开发获批；
- 真实Owner Port已集成；
- PG16真实隔离测试已执行；
- P1-D Runner已运行；
- M17官方Registry已修改；
- 真实用户测试或生产数据库访问获批。

继续保持PRODUCT_CODE_WRITING_NOT_AUTHORIZED、SYNTHETIC_ONLY、PRODUCTION_DATABASE_ACCESS=false、PRODUCTION_DDL=false。
