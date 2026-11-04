# P1-A至P1-F｜Owner决议与CR提交包 V1.0

**状态：OWNER_DECISION_PACKET_READY / SIGNATURES_PENDING / NO_CR_NUMBER_INVENTED**  
**用途：供相应模块Owner逐项裁决；文档作者和项目发起人不得代替Owner签核。**

## 1. 签核规则

每项决议必须记录：决议ID、Owner身份/模块、批准/拒绝/需补证、适用Schema/Release/Commit、CR/ADR编号（由Owner分配）、证据链接、日期和回滚条件。没有签核记录时状态保持OPEN/BLOCKED。不得把“讨论过”“口头同意”或文档中写了推荐方案当作批准。

推荐默认值仅用于帮助Owner决策，不自动生效。

## 2. P1-A决议

| ID | Owner | 必须裁决 | 推荐安全默认 | 阻断范围 |
|---|---|---|---|---|
| P1A-OD-01 | M04、A01 | A01-A17权威Registry文件、版本、Schema、Owner、发布状态及查询Port | 未定位前不宣称全量注册 | P1-A正式实验 |
| P1A-OD-02 | M04、A01、各Executor Owner | 47个F01动作、12个执行器代码与业务Action/Port/Receipt映射 | 未映射动作UNMAPPED且不可执行 | P1-A正式动作覆盖 |

另需M04 Owner确认原始EVOI/PEV可执行基线。若只可从规格重建，必须明确标记B0_RECONSTRUCTED_FROM_SPEC，并由M04 Owner签认其忠实性；否则B0-B4正式比较阻断。

## 3. P1-B决议

| ID | Owner | 必须裁决 | 推荐安全默认 | 阻断范围 |
|---|---|---|---|---|
| P1B-OD-01 | M04、M00及M01/M02/M03/M05/M07/M08/M11/M16事件源Owner | DependencyEdge字段、PlanGraphSnapshot序列化、事件Envelope、Owner版本/顺序、重复/乱序/ACK/重放语义 | 不新增Dependency表；未知事件回源，不可回源则HOLD | P1-B真实依赖运行 |
| P1B-OD-02 | M00 DEV04、所有15类事件Source Owner及消费者Owner | 15类候选事件逐项批准、Consumer清单、payload schema、幂等、顺序、重放、ACK、DLQ；并裁决M07/M11/M05/M03事件源缺口 | 未批准事件不订阅；使用Owner ReadPort主动核验 | P1-B事件集成 |

M04-CR-06与M00 DEV05必须明确TaskPlanVersion、Hypothesis追加、Checkpoint CAS、Worker Lease/Fencing、事务边界及Journey预算归属。CR编号由Owner分配，不在本文件虚构。

## 4. P1-C决议

| ID | Owner | 必须裁决 | 推荐安全默认 | 阻断范围 |
|---|---|---|---|---|
| P1C-OD-01 | A02、M04、八个DomainCapability Owner | 八个能力的合同、Release、Owner、ScopeGrant、并行/串行规则 | 仅APPROVED且Scope交集满足时调用 | P1-C真实消融 |
| P1C-OD-02 | A02、M04、八个DomainCapability Owner | contract_ref/version/release_ref/action_bindings/scope_grants/manifest_hash/approval/revocation字段和去重规则 | INTERSECTION_ONLY；不隐式合并Action | P1-C能力注册 |

## 5. P1-D决议

| ID | Owner | 必须裁决 | 推荐安全默认 | 阻断范围 |
|---|---|---|---|---|
| P1D-OD-01 | M04、M00、M17、QA | Journey累计预算、90天阶段门槛、统计单位、C0-C4范围、暂停/恢复/模型切换预算继承 | 预算未定义前不运行产品长周期；所有消耗跨轮次累计 | P1-D产品SUT长周期 |

必须冻结Token、工具调用、成本、墙钟、任务步数、恢复次数等累计口径；不得只在Harness中设置不受产品运行时约束的预算器。

## 6. P1-E与P1-F共享决议

| ID | Owner | 必须裁决 | 推荐安全默认 | 阻断范围 |
|---|---|---|---|---|
| P1E-OD-01 / P1F-OD-01 | M02 FACT05、M03、M00 | PersonProfileProjection同名对象的权威Owner、物理对象、ReadPort、Writer和正式命名 | 不新建快照表、不合并同名对象 | M03 Profile Port |
| P1E-OD-02 / P1F-OD-02 | M02、M03 | M02 missing_reason到M03的无损表达 | 保留原始M02语义；无法表达则显式不可映射 | 档案/趋势字段合同 |
| P1F-OD-03 | F01/A01、原始会话/文件内容Owner待确定、M00/M01/M02/M03/M04 | 原始消息、报告、OCR全文/片段权威存储、ReadPort、版本、原文定位、Purpose/Field、保留、撤权、删除、恢复、跨租户隔离 | 不启用历史叙述语义检索；M00事件不传原文 | PHR-004/008/023 |
| P1F-OD-04 | M16、M00数据库/迁移Owner | PathQuery.release_ref与Graph Release映射、唯一检索扩展入口及版本 | execution_allowed=false；WAIT_EXTENSION/WAIT_RELEASE | PHR-017/024 |
| P1F-OD-05 | M01 AUTH03、M00迁移、AUTH04及M02/M03/M04/M05/M16 ConsumerGuard | AUTH03兼容、逐请求Guard、Epoch推进、Barrier/ACK、撤权消费者清单 | DENY_ALL_SENSITIVE_HEALTH_ACCESS | PHR-002/003/013/014/015/022 |
| P1F-OD-06 | M04、M00 DEV05 | M04 Task/PEV/Checkpoint与M00 Worker Lease/Fencing/恢复预算边界 | M04-CR-06未批准前不启用持久化Worker路径 | P1-B/D/F |
| P1F-OD-07 | M17、M00、Security/Privacy、QA | Pack 9去重注册、Judge只读RLS、四角色隔离、Oracle独立性、ResultWriter不可变 | 24场景维持候选未注册 | P1-F L3 |
| P1F-OD-08 | M05、M00、安全/隐私 | 外部Embedding/网页检索处理个人健康原文的供应商、地区、留存、训练、合同和脱敏边界 | 禁止发送个人健康原文 | PHR-019/020及外部检索 |

## 7. P1-E接口专属决议

| ID | Owner | 必须裁决 | 推荐安全默认 |
|---|---|---|---|
| P1E-OD-03 | M01/M02/M03/M04 | M02ReadReceipt签发者、范围、精确版本、授权、完整性、有效期、撤回、M03回源和重用 | 无Owner可验证Receipt则M03 Trend Port不启用 |
| P1E-OD-04 | M01/M03/M07/M04 | TrustedContext服务端传输载体、请求字段匹配、Epoch/Guard与出站复验 | 客户端不能提交可信Epoch/Guard |
| P1E-OD-05 | M02/M07/M08/M04 | M02EligibilityReceipt签发者、模型、与DeliveryEligibilityRequest/HFG/M08 Receipt区别 | 无资格证明则M07阻断 |
| P1E-OD-06 | M07/M00迁移Owner/QA | DTO/SQL字段映射、Decimal精度、舍入、溢出、输出Payload和兼容策略 | 不假定NUMERIC(38,12)与字符串无损互换 |
| P1E-OD-07 | M07/M04 | CHANGE_RATE/METABOLITE_RATIO及专用Receipt/Endpoint映射 | 未明确时拒绝调用相关算子 |
| P1E-OD-08 | M02/M03/M01/M04 | M03档案投影的M02读取证明覆盖范围、字段级版本向量 | 每个字段必须可回源 |
| P1E-OD-09 | M04/M07 | M07幂等键生成方、作用域、同键异Hash与重试语义 | 同键异Hash拒绝，重试复用同键 |

## 8. 当前跨切面CR/ADR状态（不得擅自改写）

| 项目 | 当前状态 | 需要的决议/证据 |
|---|---|---|
| M01-AUTH03-COMPAT-01 | BLOCKED_BASELINE | AUTH03兼容路线及CR由Owner分配 |
| AUTH04 | CONTRACT_APPROVAL_REQUIRED | 撤权传播消费者、Barrier/ACK与PG16证据 |
| M04-CR-06 | PROPOSED_NOT_APPROVED | Task/PEV/Checkpoint/依赖事务边界 |
| M00 DEV05 | OWNER_APPROVAL_REQUIRED | Worker Lease/Fencing/Checkpoint接口 |
| CR-032 / CR-033 | OPEN_NOT_APPROVED | M02/M03字段和身份映射 |
| M16-RETRIEVAL-ADR-01 | PROPOSED_NOT_APPROVED | Graph Release/检索扩展 |
| G-EVAL-02 | DESIGN_REGISTERED_RUNTIME_NOT_RUN | Judge只读RLS和不可变ResultWriter |
| G-EVAL-05 | OPEN_NOT_APPROVED | 四角色隔离部署、密钥、网络、留存 |
| G-P0D-01 | OPEN_NOT_APPROVED | 场景映射冻结 |
| G-P0D-02 | OPEN_NOT_APPROVED | 四角色隔离与E2E运行 |

## 9. Owner签核记录模板

每项决议由Owner填写：

| 字段 | 内容 |
|---|---|
| decision_id | 对应本文件ID |
| owner_identity | 正式Owner账号/角色 |
| decision | APPROVE / REJECT / NEED_MORE_EVIDENCE |
| scope | 精确模块、Schema、Port、Release与适用范围 |
| cr_adr_ref | Owner正式分配的CR/ADR编号；不适用时写明理由 |
| evidence_refs | 文件、测试、SQL、CI Run、Artifact或安全审查链接 |
| rollback | 撤回/回滚条件 |
| signed_at | 日期时间 |
| status | PENDING / APPROVED / REJECTED / SUPERSEDED |

**本文件当前无任何Owner签名，不构成批准。**
