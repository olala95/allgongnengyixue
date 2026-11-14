# P0-C｜15个业务事件Owner与消费者签核总表

**版本：V1.0-CANDIDATE｜日期：2026-11-04**  
**状态：15_EVENTS_INVENTORIED / CONSUMER_DISCOVERY_REQUIRED / OWNER_CR_PENDING / NOT_REGISTERED**

## 1. 结论

15个业务事件的源Owner候选已明确，但“源Owner”不等于已签字；消费者清单也不能仅凭模块名称推断为正式订阅。初始候选事件目录中的consumer_candidates为空、consumer_inventory_status=NOT_SCANNED、event_approval_status=PENDING_CR；后续机器签核登记已完成DEV04现有候选目录与六份选定规格扫描，识别51个**可能消费域扫描目标**，但这些目标全部仍UNVERIFIED_CANDIDATE，full_repository_port_handler_scan继续NOT_RUN，15个业务事件仍全部NOT_REGISTERED。早期NOT_SCANNED只是初始快照，不能误写为“全仓尚未进行任何扫描”，也不得把候选消费域说成已有正式订阅。

本文件新增的是逐事件签核模板与消费者发现任务。潜在消费模块仅作为代码/接口扫描范围，全部标记UNVERIFIED，不代表已订阅。

## 2. 每个事件必须提交的证据

- 源Owner：业务语义、aggregate、版本/序列域、最小Payload、source transaction与Outbox原子性。
- M00 DEV04：Envelope、Schema注册、幂等、重复/乱序、重试、DLQ、回放与订阅治理。
- 每个消费者Owner：订阅目的、ReadPort、当前状态回源、失效/HOLD动作、ACK语义、幂等与恢复。
- M04：依赖DAG、任务暂停/重规划、checkpoint和预算保持。
- M11/M17：计划/审核/凭证撤销联动；不得用事件自动批准或解除审核。
- M01/Security/Privacy：授权撤回传播、租户隔离、payload最小化、最后Sink复核。
- QA：正向、负向、乱序、重复、缺口、崩溃、回放、跨租户与延迟竞态证据。

## 3. 逐事件签核矩阵

| # | Event | 源Owner | 必须扫描的消费者范围（候选，不代表订阅） | 当前状态 |
|---:|---|---|---|---|
| 1 | m01.authorization.barrier_raised | M01/AUTH04 | M02/M03读取入口、M04任务执行、M05外部出站、M11计划动作、M17审核工作项 | 源Owner/消费者待核 |
| 2 | m01.consent.revoked | M01/AUTH03/AUTH04 | M02/M03健康读取、M04上下文读取、M05工具调用、M11计划访问、M17审核访问 | 源Owner/消费者待核 |
| 3 | m01.authorization.scope_changed | M01/AUTH02/AUTH03 | M02/M03 ReadPort、M04路由、M05最后Sink、M11计划、M17审核 | 源Owner/消费者待核 |
| 4 | m02.fact.lifecycle_changed | M02/FACT01/FACT02 | M03投影/趋势、M04依赖事实任务、M11计划依据、M17审核证据 | 源Owner/消费者待核 |
| 5 | m02.fact.conflict_changed | M02/FACT04 | M03冲突投影、M04依赖任务、M11计划冻结/重算、M17审核工作项 | 源Owner/消费者待核 |
| 6 | m08.rule.release_published | M08 | M04规则路由、M11计划评估、M17审核规则版本 | 源Owner/消费者待核 |
| 7 | m08.rule.release_revoked | M08 | M04在途任务、M11计划、M17待审工作项与已审决议 | 源Owner/消费者待核 |
| 8 | m16.knowledge.release_published | M16 | M04循证检索、M11计划证据、M17审核证据核验 | 源Owner/消费者待核 |
| 9 | m16.knowledge.release_revoked | M16 | M04检索缓存/任务、M11引用版本、M17证据快照 | 源Owner/消费者待核 |
| 10 | m16.evidence.source_withdrawn | M16 | M04引用追溯、M11计划依据、M17审核依据与撤回复核 | 源Owner/消费者待核 |
| 11 | m17.credential.revoked | M17 | M11专业审核/签署、M04后续执行、M05专业身份工具调用 | 源Owner/消费者待核 |
| 12 | m17.review_decision.revoked | M17 | M11健康计划发布/执行、M04依赖该决议的任务、用户端状态投影 | 源Owner/消费者待核 |
| 13 | m05.server.paused | M05 | M04工具路由/重规划、M00服务健康治理 | 源Owner/消费者待核 |
| 14 | m05.tool_binding.revoked | M05 | M04工具绑定/计划节点、M00工具注册与审计 | 源Owner/消费者待核 |
| 15 | m04.capability.release_changed | M04 Registry Owner | M04任务规划/运行时缓存、M11依赖能力版本的计划、M17能力审核依据 | 源Owner/消费者待核 |

**重要：** 上表是消费者代码扫描清单，不是批准的订阅清单。每个候选模块必须通过现有Port、依赖图、事件处理器、配置/Registry和测试引用找到实际消费证据；找不到则记录NO_CONSUMER_FOUND，不得凭推断新增订阅。

## 4. 每个事件的签核记录字段

机器版文件p0c_event_owner_consumer_signoff_register.json为逐事件结构化记录。每个事件至少要有：

- source_owner_signoff：账号、决议、CR、提交SHA、日期；
- m00_dev04_signoff：Envelope/Schema/可靠投递合同批准；
- consumer_signoffs[]：consumer module、真实Owner、ReadPort、purpose、ACK、幂等键、签字、CR；
- security_privacy_signoff；
- qa_evidence：测试运行ID、正负向样本分母、日志/证据hash；
- registration_status：只有源Owner CR与消费者签核齐全、M00目录审核通过后才可REGISTERED。

当前所有签核字段均为空，所有事件均NOT_REGISTERED。

## 5. 15项事件CR分组

| CR批次 | 事件 | 主责Owner |
|---|---|---|
| M01授权/撤权批次 | #1—#3 | M01 AUTH02/AUTH03/AUTH04 |
| M02事实与冲突批次 | #4—#5 | M02 FACT01/02/04 |
| M08规则发布批次 | #6—#7 | M08 |
| M16知识/证据发布批次 | #8—#10 | M16 |
| M17审核资质/决议批次 | #11—#12 | M17 |
| M05服务/工具绑定批次 | #13—#14 | M05 |
| M04能力版本批次 | #15 | M04 Registry Owner |
| 公共基础设施合同 | 全部15项的公共Envelope/投递/订阅/DLQ | M00 DEV04 |

M00 DEV04只能批准公共事件基础设施，不能代替业务源Owner批准Payload和业务语义。

## 6. 当前可完成与不可代办的边界

可以由工程侧完成：15事件目录一致性、候选消费者扫描清单、CR拆分、字段模板、自动化校验、合成Outbox/Inbox投递/幂等/乱序/隐私测试。

必须由真实责任人完成：源Owner签字、正式CR编号与批准、真实消费者Owner确认、DEV04正式注册、消费者部署与ACK验收。

在所有签核前：不更新DEV04生产allowlist、不发布正式业务事件、不把15个事件状态从PENDING_CR改成APPROVED。

### 6.1 七个源Owner批次的最小签核顺序（2026-11-10对账）

本文件第5节已按源Owner划分七个业务CR批次和一个DEV04公共投递合同，**不必另建一套事件总目录或第二套新CR台账**。下列是对已存在机器登记的推进顺序，不构成批准或注册：

1. **冻结源语义：** 逐批为event_type明确source_owner、不可变aggregate/version/sequence域、合法变更时点、最小无敏感字段Payload及与源事务/Outbox的原子边界；未获批准的event_type不进入正式DEV04目录。
2. **证明消费者，而非推测：** 对51个候选消费域逐项查找Owner Port/Handler/配置/订阅证据；查不到按机器合同记NO_CONSUMER_FOUND并保留扫描范围，不能因清单预想了M03/M04/M11等就直接签为生产消费者。已完成的是DEV04目录扫描与选定六份规格扫描，不是全仓Handler/配置扫描。
3. **先定义HOLD影响，再谈唤醒：** M01撤权、M02事实撤回/冲突、M08禁用、M16证据撤回、M17审核撤回等必须指定受影响业务Owner、源端当前状态ReadPort、决策Sink最后一次Guard及HOLD动作；M00只负责可靠送达，不替业务Owner裁决医学业务状态。
4. **分别签核与实现：** source Owner、每位真实consumer Owner、M00 DEV04、Security/Privacy及QA在既有p0c_event_owner_consumer_signoff_register.json中逐事件保留签核和批准引用；只将获批事件及获批消费者原子纳入当前唯一Event Catalog与订阅登记。未批准的其余事件保持NOT_REGISTERED，不批量升格。

静态结论：**15/15 NOT_REGISTERED；51项候选消费域均未核实为正式订阅；全仓Port/Handler扫描NOT_RUN。** 候选合成机制测试不能替代真实消费、ACK、失效安全门禁或正式批准。

## 7. 2026-11-04合成事件运行证据

PG16 Run #170 中，P0-C候选事件机制测试15/15通过，验证候选目录载入、Outbox/Inbox幂等、事件序列/乱序守卫、事务回滚一致性、敏感Payload拒绝等合成机制。

- Run：https://github.com/olala95/allgongnengyixue/actions/runs/41817976497
- 这15项是候选事件机制的合成运行测试，不是15个业务事件已获CR、已注册DEV04或已由真实消费者订阅。
- 新增机器签核登记文件记录15个事件和51个候选消费域扫描目标；51项均为UNVERIFIED_CANDIDATE，不能计作真实消费者清单。
- 源Owner、M00 DEV04、真实消费者Owner、Security/Privacy和QA签核仍全部PENDING。

因此，P0-C的可靠事件基础机制在合成环境已验证；业务事件批准、生产注册、消费者部署与ACK仍未完成。


## 8. DEV04现有目录扫描结果（部分扫描，非全仓消费者证明）

已读取DEV04 Codex包中的：
- 03_CONTRACTS/event-catalog.candidate.yaml
- 03_CONTRACTS/subscription-registry.example.yaml
- 02_SCOPE_AND_GATES.md

扫描结果：
- 当前候选目录仅有1个test-only事件：m00.test.echo。
- 示例订阅仅有1个test-only消费者：m00.test.audit-consumer。
- 15个P0-C业务事件在DEV04目录中的正式注册数为0。
- DEV04范围门禁明确：M01/M02/M04/M05/M17业务对象和事件语义由源模块Owner批准；Domain Event需源Owner合同和CR；生产订阅必须由消费者模块批准CR。
- 因此当前DEV04目录没有可供引用的15个生产业务订阅证据。

这只是DEV04正式候选目录的确定性扫描，不代表全仓所有代码、Port、配置、测试和部署文件都没有隐式消费者。机器登记已将dev04_catalog_scan标记COMPLETE，将full_repository_port_handler_scan保留NOT_RUN；51个候选消费域仍为UNVERIFIED_CANDIDATE。


## 9. 选定模块规格的事件消费者扫描结果

对M01 AUTH03、M04 A02、M00 DEV05、M05工具治理规格，以及DEV04 event catalog/subscription registry进行了选定文件扫描：
- 15个P0-C精确事件名在上述选定规格中的命中数：0。
- 文档只描述通用Outbox/Inbox、ConsumerGuard、DEV04 Handler边界、撤权事件与ACK的审批前置条件；未形成15个事件的正式业务合同或真实订阅注册。
- DEV04候选目录只包含m00.test.echo和m00.test.audit-consumer。
- 因此机器登记的selected-spec scan为PARTIAL_SELECTED_SPEC_SCAN_COMPLETE；full_repository_port_handler_scan仍NOT_RUN。未扫描的生成代码、运行时Handler、配置、部署文件不能被推定为不存在。

## 10. 候选目录与签核登记的静态交叉检查（2026-11-10）

本轮对 `p0c_business_event_candidates.json` 与 `p0c_event_owner_consumer_signoff_register.json` 的15个event_type按**精确名称**逐项比较，未发现漏行、额外事件或`source_owner`、`authority_source`不一致。这只说明两个现有候选机器清单彼此对应，不证明DEV04正式注册或消费者已实现。

| 静态核对项 | 当前结果 | 后续阻断 |
| --- | ---: | --- |
| 事件候选/签核清单 | 15 / 15对齐 | 源Owner须逐项批准Envelope、Payload、顺序和最小权限 |
| 未提交正式Payload Schema和版本引用 | 15 / 15 | 正式event_schema_ref与schema_version由源Owner及M00 DEV04签核，不得先推生产目录 |
| 源Owner签核 / M00 DEV04签核 | 15 / 15均PENDING | 仅角色候选不代表责任人签字 |
| 未分配正式业务CR / 未注册生产事件 | 15 / 15 | 原有七组CR可分批审议；不得将测试事件作为生产业务事件使用 |
| 候选消费者扫描目标 | 51 / 51均UNVERIFIED_CANDIDATE | 需按真实Owner Port/Handler/配置证据逐项识别、确认或记录NO_CONSUMER_FOUND；全仓扫描仍NOT_RUN |

**建议仅用于排序的风险先后：** 撤权/授权变更(#1—#3)、专业资格/审核撤回(#11—#12)、事实冲突/撤回(#4—#5)、规则与循证撤回(#6—#10)、工具绑定/服务与能力变更(#13—#15)。这不是将所有事件立即加入DEV04目录，也不是绕过M01/M17/M08等源Owner与消费者审批；原第5节七批次分组和唯一机器签核表不变。每次只允许已批准的最小业务事件及真实消费者注册，其他仍标NOT_REGISTERED。
