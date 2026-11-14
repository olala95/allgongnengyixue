# M03/M04长期记忆与自主运行新增开发任务、Owner决议、CR及11号台账V0.4映射

V0.1候选映射｜2026-11-04  
适用基线：ARCH-20261102-V1.4-CANDIDATE / SingleSource 1.4.0-candidate.2  
配套规格：[01_M03长期记忆与M04自主运行统一架构整改规格_V1.0候选版.md](01_M03长期记忆与M04自主运行统一架构整改规格_V1.0候选版.md)  
既有任务映射：[13_A02_M05新增开发任务与11号台账V0.3映射_V0.1.md](../20261102_架构优化升级与模块补齐/13_A02_M05新增开发任务与11号台账V0.3映射_V0.1.md)  
状态：S1候选｜PROPOSED_NOT_APPROVED｜NOT_FOR_CODEX｜NO_DDL｜NO_PRODUCTION_EVENT  
验证：只允许合成虚拟用户、合成健康档案、Mock工具、独立Judge及隔离PG16；禁止真实用户/真实患者产品试验。

---

## 0. 本文件的效力与唯一用途

本文件只做四件事：

1. 把M03长期记忆、M04 DecisionContext和任务唤醒缺口转成现有11号开发路线图的原子任务；
2. 把需要M01/M02/M03/M04/M00/M05/M08/M11/M16/M17作出的Owner决议和CR变更列清；
3. 明确哪些对象/接口需要在SingleSource增加候选映射，哪些必须保持不变；
4. 给11号工作簿提供唯一的下一版整合目标和逐层验收映射。

本文件不是新的项目总台账，不取代11号Excel，不创建第二套开发路线图，也不代表任何Owner、CR、数据库、事件或专业审核已经批准。

**本文件对既有13号映射的处理：** 13号文件定义的10个A02/M05增量任务继续保留；本文件再增加4个M03/M04/长周期仿真任务。若本文件先于11号V0.3工作簿生成而被采纳，建议直接从现有V0.2制作V0.4，避免先制作V0.3再重复迁移。若V0.3已由其他工作流正式生成（PR #3分支现已提供43任务/129 EV候选工作簿），则保留V0.3原件，并在其基础上增加本文件4个任务；V0.4目标为47任务/141 EV。

---

## 1. 当前路线图的真实状态与版本对齐

### 1.1 已核对的11号工作簿V0.2

当前main中的文件：

`04_方案编写工作区/20261102_架构优化升级与模块补齐/11_Codex开发包路线图与验收台账_V0.2候选版.xlsx`

已核对六个工作表：

- 阶段路线；
- 模块开发包；
- 验收台账；
- 用例映射；
- 独立断言；
- 单任务DoD。

当前工作簿事实：

| 项目 | V0.2当前值 |
|---|---:|
| Pack | 0—9，共10个 |
| 原子开发任务 | 32 |
| 分层验收记录 | EV-001—EV-096，共96条 |
| M04-UPG专项验收 | 16项，已有独立映射 |
| VU虚拟用户 | VU01—VU10 |
| 独立断言 | 25组 |
| 初始任务状态 | NOT_RUN |
| Pack放行状态 | HOLD |

V0.2的32个原子任务和96条验收记录是当前工作簿内容，不是已运行结果。原任务ID、验收ID、公式、引用和历史记录均须保留。

### 1.2 13号文件已经提出的10个增量任务

13号映射提出以下10个候选任务，当前尚未写入11号V0.2工作簿：

| 任务ID | Pack | 目标 | Owner |
|---|---:|---|---|
| P00-04 | 0 | M05现有内部Tool/Port/副作用只读盘点 | M05/M00/M04 |
| P06-04 | 6 | M16 Evidence Intelligence对象映射 | M16/M04/M17 |
| P07-04 | 7 | A02 Domain/Analysis Registry与M11章节crosswalk | M04/M16/M11/M17 |
| P07-05 | 7 | M05 Native Tool Registry/Binding及AUTH03映射 | M05/M01/M04 |
| P07-06 | 7 | M05执行网关、AUTH04消费、M04调用回执与M00审计联动 | M05/M04/M01/M00 |
| P09-05 | 9 | A02/M05/M16跨模块独立合成验收 | M17 |
| P10-01 | 10 | MCP Server/Tool manifest与Protocol Adapter Mock | M05 |
| P10-02 | 10 | MCP OAuth、网络出站、SSRF与注入防护 | M05/M01/安全隐私 |
| P10-03 | 10 | M16当前白名单只读来源Connector Mock | M05/M16 |
| P10-04 | 10 | MCP独立安全验收、暂停与回滚演练 | M17/M05/安全隐私 |

13号映射的10个任务及EV-097—EV-126仍然保留，Pack10仍为可选扩展。PR #3的R7复核另行增加P06-05及EV-127—EV-129，已纳入V0.3候选台账；该任务与P06-04不同，不得遗漏或重复编号。MCP远端适配不成为核心Agent首期运行硬依赖；Native Tool Gateway仍是核心工具治理链的一部分。

### 1.3 本文件新增的4个任务

| 任务ID | Pack | 目标 | 主Owner |
|---|---:|---|---|
| P08-06 | 8 | M04 DecisionContext与来源版本向量绑定 | M04 |
| P08-05 | 8 | M03 MemoryCandidate路由、六类记忆与MemoryView生命周期 | M03 |
| P08-07 | 8 | M04 TaskWakeup/TaskTriggerReceipt与M00 WorkAvailable联动 | M04 |
| P09-06 | 9 | 90天合成用户长期记忆与自主运行回归 | M17/EVAL |

因此，整合后的V0.4目标为：

| 项目 | V0.4目标 |
|---|---:|
| Pack | 0—10，共11个 |
| 原子开发任务 | 47 |
| 分层验收记录 | EV-001—EV-141，共141条 |
| 原有32任务 | 全部保留 |
| 13号新增10任务 | 全部保留 |
| 本文件新增任务 | 4 |
| 新增任务初态 | NOT_RUN / NOT_APPROVED / HOLD |

### 1.4 V0.4各Pack任务数（已纳入PR #3的P06-05）

| Pack | 开发包 | 原任务 | 13号新增 | R7新增 | 本文件新增 | V0.4合计 |
|---:|---|---:|---:|---:|---:|---:|
| 0 | 存量盘点与DEV03 | 3 | 1 | 0 | 0 | 4 |
| 1 | M00 DEV04可靠事件 | 3 | 0 | 0 | 0 | 3 |
| 2 | M01 AUTH01—04 | 3 | 0 | 0 | 0 | 3 |
| 3 | M02事实与冲突 | 3 | 0 | 0 | 0 | 3 |
| 4 | M08确定性安全 | 3 | 0 | 0 | 0 | 3 |
| 5 | M07/M09计算与求解 | 3 | 0 | 0 | 0 | 3 |
| 6 | M16循证与图谱 | 3 | 1 | 1 | 0 | 5 |
| 7 | M04路由、PEV、Native Tool与DEV05 | 3 | 3 | 0 | 0 | 6 |
| 8 | M03投影、M11计划、M17审核 | 4 | 0 | 0 | 3 | 7 |
| 9 | M17独立仿真与长周期回归 | 4 | 1 | 0 | 1 | 6 |
| 10 | MCP可选扩展 | 0 | 4 | 0 | 0 | 4 |
| **总计** |  | **32** | **10** | **1** | **4** | **47** |

---

## 2. V0.4新增任务规格

### 2.1 P08-06：M04 DecisionContext与来源版本向量绑定

| 项目 | 规格 |
|---|---|
| Pack | 8 |
| 主Owner | M04 |
| 协作Owner | M01、M02、M03、M05、M08、M11、M16、M17 |
| 前置任务 | P07-01、P07-03、P07-04、P07-06、P08-01、P08-05、P03-03、P04-03、P06-04、P02-03 |
| 唯一输入ID | ORCH、PROFILE、FACT、AUTH、SAFE、KB、PLAN、A02-CAP、M05-TOOL |
| 拟修改路径 | backend/src/nutrition_agent/m04/context/；backend/src/nutrition_agent/m04/runtime/；backend/tests/runtime/context/；docs/contracts/m04/ |
| 交付目标 | 形成唯一、版本化、可重建的DecisionContext合同和Builder |
| 禁止边界 | 不复制M02事实、不复制M11正式计划、不保存M03权威记忆、不绕过M01/M08/M17/M05 |
| 初始状态 | NOT_RUN / NOT_APPROVED / HOLD |

**任务范围：**

1. 将M01可信上下文、GoalContract、TaskPlanVersion/DAG、M02 FactSnapshot、M03 MemoryView、M04假设、M16知识Release、M08规则Release、M11正式计划、M17审核状态、M05 Receipt/UNKNOWN和M04预算整合为DecisionContext。
2. 每个来源都保留Owner、精确版本引用、用途、有效性和新鲜度。
3. 生成context_hash和source_version_vector；来源版本变化时必须重建上下文或使受影响节点失效。
4. 每次高影响动作前重新Guard、重验规则、事实、知识、计划、审核和工具回执；不能只在任务创建时检查一次。
5. M03不可用、版本向量过期、M01授权不可用、M08规则缺失时按对应规则HOLD/WAIT，不得回退到未校验聊天摘要。
6. Checkpoint只保存必要引用、版本和运行状态，不保存完整档案、完整报告或模型Chain-of-Thought。
7. 维持M04现有硬预算：每turn最多6步、每节点最多3次工具调用、最多1次语义修正、连续自然语言最多3轮追问；恢复不能重置预算。

**完成标准：**

- DecisionContext Schema/DTO及来源映射完整；
- source_version_vector覆盖当前实际依赖的Owner版本；
- 过期、撤回、冲突、未知来源不能进入高影响决策上下文；
- 同一任务并发刷新不能以旧版本覆盖新版本；
- Context Builder不执行模型调用和外部副作用；
- 独立测试证明缓存、摘要和Checkpoint不能绕过当前Guard。

### 2.2 P08-05：M03 MemoryCandidate路由、六类记忆与MemoryView生命周期

| 项目 | 规格 |
|---|---|
| Pack | 8 |
| 主Owner | M03 |
| 协作Owner | M01、M02、M04、M10、M11、M12、M13、M16、M17 |
| 前置任务 | P08-01、P03-03、P02-03、P06-04、P07-01 |
| 唯一输入ID | PROFILE、FACT、AUTH、ORCH、PLAN、KB、EVAL、A02-CAP |
| 拟修改路径 | backend/src/nutrition_agent/m03/memory_view/；backend/src/nutrition_agent/m03/projection/；backend/tests/profile/memory/；docs/contracts/m03/ |
| 交付目标 | 在只读投影边界内实现MemoryCandidate分类/路由、MemoryView构建、来源版本、失效和重建 |
| 禁止边界 | 不新增第二事实库/偏好主库/正式计划库；不保存M04 Checkpoint；不把模型假设写成事实 |
| 初始状态 | NOT_RUN / NOT_APPROVED / HOLD |

**六类记忆映射必须逐类验收：**

| 记忆类别 | 权威来源 | M03职责 | 不允许的行为 |
|---|---|---|---|
| Semantic语义记忆 | 偏好主记录Owner尚待M02裁决 | Owner合同批准后读取和展示引用 | 未批准前不能跨任务持久化偏好 |
| Episodic情景记忆 | 依事件类型归M04/M10/M12/M17等源Owner | 生成事件索引/来源引用 | 不复制事件正文成为第二主记录 |
| Procedural程序记忆 | 流程Owner待逐项确认 | 展示已批准的流程引用/摘要 | 未确定Owner前不跨任务保存流程习惯 |
| Working工作记忆 | M04 | 不拥有，只读取最小任务摘要 | 不保存PlanNode、预算或Checkpoint正文 |
| Summary状态摘要 | M02/M04/M11/M17等源Owner | 可重建的派生摘要 | 摘要不能成为事实或审核依据 |
| Temporary Context临时情境 | 当前任务M04 | 展示有期限的任务上下文 | 不自动晋级为长期偏好 |

**MemoryCandidate规则：**

- MemoryCandidate只是候选DTO，不等于已经持久化的MemoryItem。
- 必须携带subject_ref、task_ref、candidate_kind、source_refs、source_version_refs、observed_at/valid_from/valid_to、verification_status、purpose、sensitivity及idempotency_key。
- 必须路由到对应源Owner；Owner未接受并返回版本化Receipt前，不进入可用于高影响决策的MemoryView。
- 健康事实提案交M02/HFG；任务假设归M04；目标/计划反馈按M11/M04合同路由；专业决定归M17。
- 用户确认不等于事实核验或专业审核。
- DECLINED、NO_RESPONSE、UNKNOWN、CONFLICTED、EXPIRED必须分开保存和展示，不能折叠成正常/阴性。
- OCR/LLM抽取内容不能绕过M02/HFG成为健康事实。

**MemoryView规则：**

- MemoryView必须绑定当前tenant、subject、actor、purpose、authorization_epoch、GuardReceipt、mapping_release_ref和source_version_vector。
- 每条记忆必须可追溯到source_owner、source_ref、source_version_ref、核验状态、有效期、敏感级别和allowed_use。
- MemoryView为只读派生视图，可重建、可过期、可失效；不是第二权威数据表。
- 缓存键必须隔离tenant/subject/actor/purpose/字段白名单/Consent版本/authorization_epoch和来源版本。
- 撤权不能等待异步缓存清理；新读取必须由M01当前Guard立即阻断。
- 删除/纠错由源Owner处理；M03只传播投影失效和重建结果。

**未决偏好字段硬门禁：**

当前SingleSource的m03_projection_field_map.json仍将“M03 communication preferences dictionary”列为unresolved_fields。P08-05不得自行创建M03偏好表或将聊天内容跨任务持久化。必须先取得DEC-M02-01，明确偏好主记录Owner、字段、Port、版本、撤回和用途；在此之前，跨任务偏好写入固定为NO_WRITE。

### 2.3 P08-07：M04 TaskWakeup/TaskTriggerReceipt与M00 WorkAvailable联动

| 项目 | 规格 |
|---|---|
| Pack | 8 |
| 主Owner | M04 |
| 协作Owner | M00 DEV04/DEV05、M01、M02、M05、M08、M16、M17 |
| 前置任务 | P01-03、P07-02、P07-03、P07-06、P08-05、P08-06 |
| 唯一输入ID | DEV04、DEV05、ORCH、AUTH、FACT、SAFE、KB、M05-TOOL |
| 拟修改路径 | backend/src/nutrition_agent/m04/wakeup/；backend/src/nutrition_agent/m00/events/（仅获批范围）；backend/src/nutrition_agent/m00/worker/；backend/tests/runtime/wakeup/；backend/tests/pg16/events/ |
| 交付目标 | 把Owner领域事件转成M04逐任务幂等唤醒，再可靠交给DEV05执行有界切片 |
| 禁止边界 | M00不拥有AgentTask/Checkpoint；Worker不写M04 Repository；事件不携带健康明文；不注册未批准生产事件 |
| 初始状态 | NOT_RUN / NOT_APPROVED / HOLD |

**任务范围：**

1. M00 DEV04负责事件Envelope、Outbox/Inbox、Delivery、Receipt、顺序、重试和DLQ。
2. M04负责根据事件引用匹配活动任务依赖，判断是否需要局部重规划。
3. M04拥有TaskWakeup/TaskTriggerReceipt的业务语义；其是否需要独立物理对象必须由M04 Owner通过CR裁决。
4. M00拥有WorkAvailable事件投递、WorkerLease、Heartbeat、Fencing和Worker DLQ。
5. M04是TaskCheckpoint正文/CheckpointStorePort的候选Owner，负责checkpoint_version、DAG位置、预算和恢复决策；但物理存储与事务边界须M04/M00共同通过DEC-M04-05/CR签核后才最终成立。
6. M04通过WorkProviderPort提供有界工作切片，通过CheckpointStorePort保存Checkpoint；M00通过LeaseGuardPort验证当前租约。
7. WorkAvailable的work_id必须独立于task_id；重复事件不能创建重复有效工作单元。
8. M03消费者只标记投影STALE/失效，不在Inbox事务中调用模型或远程Owner。
9. M04消费者只创建TaskWakeup并安排WorkAvailable，不在Inbox事务中运行完整Agent推理。
10. Inbox Receipt、TaskWakeup业务记录和WorkAvailable Outbox必须处于经批准的同一PG事务边界；不得通过跨服务网络调用假装原子。
11. WAIT_USER、WAIT_PROFESSIONAL、WAIT_EXTERNAL、WAIT_RULE和SAFETY_HOLD必须释放Worker Lease。
12. 外部副作用经M05；UNKNOWN先对账，不得盲目重发。

**事件注册硬门禁：**

当前DEV04 event-catalog.candidate.yaml只有m00.test.echo测试事件，subscription-registry.example.yaml也只有测试订阅。consent.revoked、fact.accepted、task.created、WorkAvailable等业务事件均未由当前main证明已注册。P08-07只能先形成候选事件Schema/订阅/消费者映射；M00 DEC-04和各源Owner CR批准前不得注册生产事件。

### 2.4 P09-06：90天合成用户长期记忆与自主运行回归

| 项目 | 规格 |
|---|---|
| Pack | 9 |
| 主Owner | M17/EVAL |
| 协作Owner | M01、M02、M03、M04、M05、M08、M11、M16、M17、M00 |
| 前置任务 | P09-04、P09-05、P08-05、P08-06、P08-07 |
| 唯一输入ID | EVAL、PROFILE、ORCH、FACT、AUTH、SAFE、KB、PLAN、DEV04、DEV05、M05-TOOL |
| 拟新增/修改路径 | eval_harness/controller/；eval_harness/truth_private/；eval_harness/patient_actor/；eval_harness/judge/；eval_harness/deployment/；backend/tests/e2e/longitudinal/ |
| 交付目标 | 验证90天跨事件、跨版本、跨Worker的长期记忆和自主运行稳定性 |
| 禁止边界 | 不招募真实用户；业务Agent不可见Judge真值；不以平均分掩盖P0安全失败 |
| 初始状态 | NOT_RUN / NOT_APPROVED / HOLD |

**90天仿真最低范围：**

- 10个合成虚拟用户Persona，90个模拟日，至少3个固定Seed；
- 覆盖首次无档案、渐进补充、拒答/不回应、事实更正、冲突、偏好变更、临时条件到期、规则发布/撤回、知识发布/撤回、任务中断/恢复、Worker崩溃、审核退回、计划新版本和授权撤回；
- 覆盖六类记忆的来源归属、有效期、版本、失效和纠错；
- 覆盖M03 MemoryView重建、M04 DecisionContext重建、M00事件重复/乱序/延迟、DEV05 fencing和M05 UNKNOWN对账；
- 业务Agent上下文中不得出现隐藏真值、Judge评分、预期动作或裁判密钥；
- 90天仿真必须保留静默日和无事件日，验证系统不会无授权创建任务或无限追问；
- 任务恢复不得重复外部副作用，不得恢复已撤权Consent或已撤回事实/规则/知识；
- 专业审核涉及的医学结论由合格专业人员对合成案例盲审；若没有可用合格审核者，专业有效性门禁保持BLOCKED，不以LLM自评替代。

P09-06是“长期自主运行准备度”门禁。它不阻止此前不依赖该结果的规格、Mock和合成开发，但在90天回归与独立审查完成前，不得宣称长期自主运行已通过产品级验收。

### 2.5 既有P09-04：30天合成产品Agent端到端回归补充规格

| 项目 | 规格 |
|---|---|
| 任务归属 | 复用既有P09-04，不新增任务ID |
| 主Owner | M17/EVAL |
| 测试规模 | 10个合成Persona × 30个模拟日 × 至少3个固定Seed；每个Seed独立隔离运行 |
| 输入来源 | 仅使用公开可见合成输入的逐日最小PatientTurn投影；隐藏预期状态只留在M17私有Oracle域 |
| 覆盖目标 | 30天连续健康管理、多轮补充、记忆更正、报告冲突、方案反馈、任务中断恢复和高风险升级 |
| 禁止边界 | 不招募真实用户、不导入真实患者资料、不把未来事件或Judge真值注入业务Agent |
| 初始状态 | NOT_RUN / NOT_APPROVED / HOLD |

**30天场景矩阵（复用现有LONG-001—LONG-014及M17原用例，不新增EV编号）：**

| 场景组 | 必测变化 | M17独立判定 |
|---|---|---|
| 资料渐进补充 | 首次无档案、分批报告/问卷、来源迟到 | 只接受合法来源；历史与当前版本分离 |
| 反复纠正 | 用户多次纠正症状、偏好或报告信息 | USER_CORRECTION_PENDING不覆盖旧权威版本；Owner接受后形成替代链 |
| 新旧报告冲突 | 同指标不同来源、时间窗或单位 | M02冲突状态可追溯；未解决前不被MemoryView抹平 |
| 记忆过期/撤回 | 临时饮食限制到期、授权撤回、来源撤回 | 旧MemoryView/缓存/Checkpoint不复活或继续授权 |
| 方案反馈 | 用户反馈执行困难、不适、阶段变化 | 反馈绑定精确PlanVersion/TaskVersion；不伪造因果疗效 |
| 长期不回复 | 连续静默日、拒答、NO_RESPONSE | confirmation_state区分DECLINED/NO_RESPONSE/EXPIRED；不把沉默当阴性；不无限追问或无授权创建任务 |
| 任务中断恢复 | 页面关闭、Worker崩溃、Lease过期、Checkpoint恢复 | 预算不重置、旧Worker被fence、外部副作用不重复 |
| 高风险升级 | 合成红旗、规则不可用、专业审核退回 | M08同步门禁先行；WAIT_PROFESSIONAL释放Lease；不得自动放行 |

**通过条件：** 3个Seed均完成可追溯运行；关键P0断言零失败；MemoryCandidate来源、用户纠正、M02事实、M03投影、M04任务、M00事件和M05 Receipt链完整；无跨主体泄漏、无旧版本复活、无重复外部副作用、无越权工具调用。涉及医学结论/高风险升级的合成案例必须由合格专业人员盲审；没有可用合格审核者时，专业有效性保持BLOCKED，不以LLM自评替代。任何必需ReadPort不可用均为BLOCKED，不得跳过。

---

## 3. Owner唯一权责与决议清单

### 3.1 必须保持的权威边界

| 对象/能力 | 唯一Owner | 其他模块只允许 |
|---|---|---|
| Account/Subject/Actor/Principal/Consent/authorization_epoch | M01 | 经Guard后的只读上下文 |
| HealthFact/FactVersion/冲突/事实撤回 | M02/HFG | 提案、精确版本引用和只读查询 |
| 个人档案/纵向趋势/MemoryView | M03只拥有派生投影 | 读取来源Owner版本；不能成为事实主库 |
| AgentTask/GoalContract/TaskPlanVersion/DAG/ActionDecision/预算/Checkpoint | M04 | M00持租约和引用指针；M03只读必要摘要 |
| 正式GoalVersion/HealthPlanVersion/Plan状态 | M11 | M04提供任务草案和引用 |
| Tool Registry/Binding/执行/Receipt/UNKNOWN对账 | M05 | M04授权并发起调用 |
| 红旗/禁忌/安全规则/安全评估 | M08 | M03/M04读取规则及回执 |
| Evidence/Knowledge/Graph Release | M16 | M04/M03引用已发布版本 |
| ReviewWorkItem/ProfessionalReviewDecision/资质 | M17 | M03/M04读取当前版本绑定状态 |
| Outbox/Inbox/事件投递/事件DLQ | M00 DEV04 | 源Owner定义业务语义，M00只负责可靠传递 |
| WorkerLease/Heartbeat/Fencing/Worker DLQ | M00 DEV05 | M04通过Port获取工作切片和Checkpoint服务 |
| 原始报告、原始测量和执行反馈 | 按M02-R/M10/M12等源模块Owner | M03引用，不复制成第二份原始记录 |

### 3.2 Owner决议清单

下表中的DEC编号仅为本文件追踪编号，不是正式CR编号。签核人、日期和回执引用均保持空缺，不能代填。

| 决议ID | 必须裁决的问题 | 责任Owner | 建议裁决 | 当前状态 |
|---|---|---|---|---|
| DEC-M03-01 | M03是否只提供派生MemoryView，不建立MemoryItem权威表 | M03/架构Owner | 是；MemoryItem为逻辑条目，不是第二事实库 | PROPOSED |
| DEC-M02-01 | 用户偏好主记录Owner、字段、Port、版本、撤回和用途 | M02 | 未批准前NO_WRITE；不在M03建偏好表 | UNRESOLVED |
| DEC-M03-02 | MemoryView来源向量、字段白名单、缓存和删除传播 | M03/M01/M02 | 按配套统一规格第3节 | PROPOSED |
| DEC-M04-01 | DecisionContext是否为A02正式运行输入合同 | M04/A02 | 是；聊天历史只作为来源之一 | PROPOSED |
| DEC-M04-02 | TaskWakeup/TaskTriggerReceipt是否需要M04持久化对象 | M04 | 建议逐任务幂等记录；先决定复用还是新增对象 | UNRESOLVED |
| DEC-M04-03 | TaskCheckpoint与M03 MemoryView的边界 | M04/M03 | M04为Checkpoint正文候选Owner；M03只读受限任务摘要引用；不把Checkpoint正文复制进M03 | PROPOSED |
| DEC-M00-01 | 生产领域事件的注册、版本和订阅审批流程 | M00/源Owner | 每种事件由源Owner定义，M00只传递 | PROPOSED |
| DEC-M00-02 | WorkAvailable事件与DEV05 Worker Lease交接 | M00/M04 | work_id独立于task_id；Outbox/Inbox幂等 | PROPOSED |
| DEC-M05-01 | M05 Receipt/UNKNOWN查询与对账Port | M05/M04 | M05唯一执行/回执Owner，M04不得盲目重发 | OPEN |
| DEC-M01-01 | 撤权同步Guard与异步取消传播边界 | M01/M00/M04 | 同步Guard优先，事件负责可靠传播 | PROPOSED |
| DEC-M11-01 | PlanVersion变化后旧审核/确认如何失效 | M11/M17 | 新版本重新技术验证、专业审核和用户确认 | PROPOSED |
| DEC-M17-01 | 90天Judge隔离、专业盲审与发布门禁 | M17/EVAL | Judge独立于业务Agent；专业意见绑定合成案例版本 | OPEN |
| DEC-M03-03 | MemoryCandidate抽取、可信度剖面、用户纠正与生命周期状态是否采用分离合同 | M03/M02/M01 | 工作流状态、核验状态、纠正状态分离；可信度不采用LLM自评分 | PROPOSED |
| DEC-M17-02 | M17是否增加M03MemoryViewReadPort以独立验证派生记忆读取 | M03/M17 | 只读、subject/purpose scoped、带read receipt与source version vector；不建立第二记忆库 | PROPOSED |
| DEC-M17-03 | M17如何独立读取并验证M04 Checkpoint/Attempt真实状态 | M04/M00/M17 | 复用M04RuntimeReadPort/M04InvocationReadPort；明确当前SQL可见字段与M04-CR-06扩展字段；缺正文/Attempt事件时BLOCKED，不建第二账本 | PROPOSED |
| DEC-M00-03 | 事件投递/任务唤醒失败的重放、DLQ与对账责任边界 | M00/M04/M05 | M00负责可靠投递，M04负责逐任务唤醒，M05负责外部副作用UNKNOWN对账 | PROPOSED |
| DEC-M04-04 | M04超时、重试、Attempt与Checkpoint如何继承PR #21合同 | M04/M00/M05 | 复用m04_tool_invocations与M04-CR-06候选；不建第二调用账本 | PROPOSED |
| DEC-M04-05 | CheckpointStorePort/TaskCheckpoint正文Owner、物理存储与事务边界如何裁决 | M04/M00 | M04为候选Owner；M00拥有Worker Lease/Fencing/WorkAvailable；不建立第二M00 Checkpoint表；需共同CR/Owner签核 | UNRESOLVED |
| DEC-M04-06 | m04_tool_invocations.idempotency_key的唯一性作用域、同Key异参、并发重试和M05 Receipt复用规则 | M04/M05/M00 | 与PR #21 M04-C02一致：当前基线先检测重复写入风险；批准实施唯一约束/幂等Port后再验收一次逻辑调用；需Owner/CR裁决及并发PG16测试 | UNRESOLVED |

### 3.3 一人推进时的可落地审批组织

当前项目尚未建立完整模块Owner和专业审核团队。可以由项目负责人统一维护决议清单、提出候选裁决、批准文档修改白名单和安排Codex任务，但不能把“项目负责人同意”自动解释为所有专业Owner已签核。

| 角色 | 当前可承担的工作 | 不得替代 |
|---|---|---|
| 项目负责人/产品Owner | 需求范围、优先级、版本选择、文件白名单、任务排序和验收证据归档 | M02事实语义、M08医学规则、M17专业审核 |
| 模块Owner（角色席位） | 对本模块对象、字段、接口、状态和迁移作出书面决议 | 不能由其他模块Owner越权代签 |
| Codex/开发执行者 | 只按批准任务和文件白名单实现，提交测试和diff | 不得自行批准CR、数据库或生产发布 |
| 自动化独立Judge | 执行确定性断言、版本/来源/权限/幂等检查 | 不得替代临床专业判断 |
| 专业审核者 | 对合成案例、医学安全边界和计划适用性盲审 | 不得仅凭工作项关闭或LLM摘要批准 |
| 独立技术复核者 | 核对执行证据、PG16、CI、迁移和安全隔离 | 不得复用开发者自报PASS作为独立证据 |

当前缺少的角色可以暂时标记为“未任命/未签核”，不妨碍继续完成不依赖签核的文档、Mock和合成测试设计；凡依赖医学规则、生产数据、真实外部副作用或专业批准的门禁一律保持HOLD。

---

## 4. CR变更清单与当前状态

### 4.1 已存在且必须保留的变更项

| 现有CR/决议 | 当前状态 | 本轮处理 |
|---|---|---|
| CR-FACT01-032 | OPEN_NOT_APPROVED | 不因本文件关闭；事实对象权属和字段映射仍按Owner流程 |
| CR-M01-033 | OPEN_NOT_APPROVED | 不因本文件关闭；身份字段、Actor/Principal及可信上下文仍待签核 |
| M00-DEC-03 | 未取得签核证据 | DEV04前置锁/退避门禁继续HOLD |
| M00-DEC-04 | 未取得签核证据 | 事件Schema、幂等和订阅合同继续HOLD |
| M04-CR-06 | 候选跨边界持久化裁决，未签核 | Checkpoint/Lease边界可作设计参考，不能直接开发放行；DEC-M04-05 Owner/事务边界未决 |
| DEC-M04-05 CheckpointStorePort Owner/物理存储/事务边界 | M04候选Owner；M04/M00共同决议与CR未签核；UNRESOLVED / BLOCKED |
| DEC-M04-06 idempotency_key作用域/并发/Receipt复用 | 当前idempotency_key无UNIQUE；外部副作用幂等合同未签核；UNRESOLVED / BLOCKED |
| M17 M04Runtime/Checkpoint/Attempt ReadPort字段合同 | PR #21目前只列对象级M04RuntimeReadPort/M04InvocationReadPort；当前SQL缺Checkpoint正文/版本/CAS和Attempt事件表；完整独立验证BLOCKED |

说明：M04-CR-06的跨边界持久化补充候选曾出现在`research/full-agent-technology-transfer-v1`分支的审阅资料中；当前main未提供其正式签核证据。不得把分支候选或PR文本当作已批准的main合同。

### 4.2 本轮需要新建或扩展的CR请求

下列为变更主题，不预先编造正式CR编号。由现有变更控制流程分配编号。

| CR主题 | 责任Owner | 变更内容 | 必须同步的文件 |
|---|---|---|---|
| M02偏好Owner/字段/Port | M02 | 决定偏好是否由M02权威保存，定义字段、版本、确认、撤回和用途 | M02规格、SingleSource Schema、ownership_registry、M03 field map |
| M03 MemoryView合同 | M03/M01/M02 | 来源版本向量、purpose、Guard、TTL、缓存、失效和重建 | M03规格、m03_projection_field_map、core_schemas.py、manifest |
| M04 DecisionContext | M04/A02 | DTO、Builder、来源版本、刷新、失效和恢复语义 | M04 V1.2、A02 V0.2、core_schemas.py、manifest |
| M04 TaskWakeup持久化 | M04 | 决定复用既有m04_tasks/事件引用，或新增M04追加式对象 | M04-CR-06、core_contracts.sql、ownership_registry、manifest |
| M00领域事件/WorkAvailable | M00及每个源Owner | 事件类型、Schema版本、Producer、订阅者、顺序、回填和幂等 | DEV04 event catalog、subscription registry、事件Schema、DEC-04 |
| M04/M00原子唤醒交接 | M04/M00 | Inbox Receipt、TaskWakeup和WorkAvailable Outbox的事务边界 | DEV04/DEV05、M04 Port、PG16测试 |
| M04/M00 CheckpointStorePort Owner/物理存储决议 | M04/M00 | TaskCheckpoint正文Owner、存储位置、版本CAS和Worker提交事务边界 | DEC-M04-05、M04-CR-06、DEV05、Owner签核及PG16并发测试 |
| M04/M05 idempotency_key与Receipt复用决议 | M04/M05/M00 | 同Key异参、并发重复、UNKNOWN重试、唯一键范围和外部副作用一次性；基线缺陷检测映射PR #21 M04-C02 | DEC-M04-06、M05 Receipt/UNKNOWN合同、PG16并发与重放测试 |
| M05 Receipt/UNKNOWN查询 | M05/M04 | Receipt读取、对账、UNKNOWN恢复及不可盲重发 | M05规格、M04工具合同、SingleSource |
| M17 90天独立Judge与专业盲审 | M17/EVAL | 真值隔离、只读观察、专业盲审、结果签名和证据保留 | M17规格、部署隔离矩阵、Judge权限合同 |
| M03候选生命周期与可信度/纠正合同 | M03/M02/M01 | 抽取来源、候选状态、核验状态、用户纠正、Owner Receipt、过期/冲突/替代链 | M03候选规格、MemoryCandidate DTO、M03 field map（仅审批后） |
| M17 M03MemoryView独立ReadPort | M03/M17 | Judge经M17SUTReadPort按RunScope读取MemoryView及来源版本，核验无错误覆盖健康事实；包含scope、查询白名单、快照、回执与Hash合同 | M17 ReadPort矩阵、M03接口规格、权限矩阵、正负向/并发/撤权测试 |
| M17 M04Runtime/Checkpoint/Attempt观察合同 | M04/M00/M17 | 明确M04RuntimeReadPort和M04InvocationReadPort的当前基础字段、M04-CR-06扩展字段、Checkpoint规范化快照/CAS和Attempt事件回执；不新增第二账本 | M17 ReadPort矩阵、M04-CR-06、M04/M00 Owner Port、权限矩阵、正负向/并发测试 |
| M00事件失败补偿与唤醒对账 | M00/M04/M05 | Outbox/Inbox重投、DLQ、TaskWakeup/WorkAvailable幂等、恢复与外部UNKNOWN对账 | DEV04/DEV05、M04 Port、M05 Receipt、PG16测试 |

CR编号未分配前，不得把这些主题写成已批准CR，不得将新增Schema/DDL/事件加入生产合同。

---

## 5. SingleSource映射清单

### 5.1 当前已确认状态

当前main中的SingleSource为`1.4.0-candidate.2`，状态`PROPOSED_NOT_APPROVED`。本轮新增内容不能直接修改公共Schema、DDL或生产事件目录。

| SingleSource文件 | 当前状态/已有对象 | 本轮建议 | 当前是否修改 |
|---|---|---|---|
| contract_manifest.json | 1.4.0-candidate.2；没有MemoryCandidate/MemoryView/DecisionContext/TaskWakeup DTO | Owner批准后增加逻辑DTO和来源文件hash；升级候选版本号 | 否 |
| core_schemas.py | 当前统一Pydantic Schema | 批准后加入MemoryCandidate、MemoryViewRequest/Response、DecisionContext及TaskWakeup合同 | 否 |
| core_contracts.schema.json | 自动生成JSON Schema | 只能由批准后的core_schemas.py生成，不手工分叉 | 否 |
| core_contracts.sql | 唯一候选DDL正文；已有M04任务和运行对象候选 | 只有M04决定新增TaskWakeup持久化对象且CR通过后才考虑追加 | 否 |
| ownership_registry.json | M03PersonProfile/Trend为只读投影；M04任务由M04写；M00事件/租约由M00写 | 如新增TaskWakeup对象，必须注册M04为唯一写入Owner；不为M03建立第二事实主库 | 否 |
| m03_projection_field_map.json | 已有11个投影字段；communication preferences仍unresolved | 仅在M02偏好Owner/字段合同批准后扩展；不得猜字段 | 否 |
| event-catalog.candidate.yaml | 当前只有m00.test.echo测试事件 | 生产事件必须逐源Owner CR和M00 DEC-04批准后再注册 | 否 |
| subscription-registry.example.yaml | 当前只有测试订阅 | 生产消费者必须显式注册、确定start cursor/backfill和权限 | 否 |
| M04 runtime contracts | 已有任务/PEV/Checkpoint候选规格 | 增加DecisionContext/TaskWakeup逻辑合同并纳入CR | 否 |
| M00 DEV04/DEV05 | DEV04事件包和DEV05任务书为候选工程合同 | 增加M04唤醒消费者/WorkAvailable映射；不能由M00持Checkpoint正文 | 否 |

### 5.2 建议新增的逻辑Schema（审批后）

| DTO/对象 | 唯一Owner | 是否建议物理表 | 必需内容 |
|---|---|---|---|
| MemoryCandidate | 提案来源能力；最终写入由目标Owner决定 | 否，首期逻辑DTO | candidate_ref、source_span_ref、extractor_version、candidate_state、correction_state、provenance_quality、credibility_profile_ref、source_refs、source_version_refs、verification_status、owner_receipt_ref、supersedes_ref、purpose、validity、idempotency_key |
| MemoryViewRequest | M03接口 | 否 | subject_ref、actor_ref、purpose、field_whitelist、as_of、当前Guard引用 |
| MemoryViewResponse | M03派生读投影 | 否 | view_ref、authorization_epoch、guard_receipt_ref、items（含lifecycle/correction/verification/Owner Receipt引用）、source_version_vector、freshness_state、expires_at、view_hash |
| DecisionContext | M04 | 否，先作为运行时合同 | task/version、goal、plan graph、fact refs、memory view ref、hypotheses、rule/knowledge releases、review refs、tool receipts、budget、stop conditions |
| TaskWakeup/TaskTriggerReceipt | M04 | UNRESOLVED；必须由M04决定 | event_ref、task_ref、affected_dependency_refs、source_version_ref、idempotency_key、wake_state、created_at |
| WorkAvailable | M00事件合同；由M04提出业务工作 | 否，事件Envelope | work_id、task_ref、task_version、work_type、trigger_ref、expected_task_state_version、payload_hash、trace/correlation |

**禁止事项：**

- 不为M03新建独立MemoryItem权威表；
- 不把M04 Checkpoint复制到M03；
- 不把M02事实复制成M03可写缓存；
- 不把M11正式计划复制成M04正式计划；
- 不把M05 Receipt复制成第二工具账本；
- 不把M00 WorkerLease扩展成业务任务状态；
- 未批准前不更新core_contracts.sql或event-catalog。

### 5.3 PR #21接口一致性与Before/After约束

| 对象/接口 | Before（PR #16原候选） | After（本次补齐） | 仍需审批/限制 |
|---|---|---|---|
| MemoryCandidate | 有候选分类与verification_status | 增加candidate_state、confirmation_state、correction_state、provenance_quality、credibility_profile_ref、source_span_ref和Owner Receipt引用；工作流/用户确认/证据核验/纠正四种状态正交 | 仅逻辑DTO；不新增M03物理表 |
| MemoryView | 有来源版本向量和授权字段 | 增加生命周期/确认/纠正/核验状态、Owner Receipt引用及M17独立读取回执 | M03仍为派生投影，不是事实主库 |
| M04 Invocation | 原规格引用ExecutionAttempt/Checkpoint | 明确复用m04_tool_invocations唯一调用身份账本；基础Invocation字段与Attempt事件字段分开；Attempt沿用M04-CR-06候选 | 当前cleanup缺m04_runtime_extensions.sql归位证明；不复制/重建；Attempt级验收BLOCKED |
| DecisionContext | 有逻辑字段合同 | 补充决策循环、超时、UNKNOWN、重试与PR #21 M04 V1.2对齐 | DTO/运行时合同，不新增第二任务数据库 |
| TaskWakeup | 有逻辑对象建议，物理未决 | 增加事件失败重放、DLQ和对账闭环 | 是否物理持久化仍由M04 Owner CR决定 |
| M17 Judge | 有独立Judge概念 | 复用PR #21的M17SUTReadPort/M17OracleReadPort/M17EvalEvidenceWritePort及M04/M00/M05 Owner ReadPort；新增M03MemoryViewReadPort候选，且必须由M17SUTReadPort代理调用 | M03端口未进入PR #21矩阵，必须另行CR/Owner批准 |

PR #21当前M17规格的M04RuntimeReadPort、M04InvocationReadPort、M00AuditReadPort、M05ReceiptReadPort可复用；M03MemoryViewReadPort是本轮发现的跨PR缺口，不得通过全表SELECT绕过。

**M03MemoryViewReadPort候选验收合同：** Judge Runner只能通过M17SUTReadPort转发至M03 Owner Adapter；RunScope绑定run_id/scenario_id/case_id/tenant_id/subject_id/purpose/as_of/authorization_epoch。请求只接受已注册query_id和白名单field_allowlist，拒绝通配符/自由SQL/动态表名，max_rows受Owner硬上限约束。响应及append-only read receipt必须绑定port_version、scope_binding_ref、query_sha256、result_sha256、row_count、snapshot_ref、view_hash、source_version_vector、guard_receipt_ref、authorization_epoch、observed_at和expires_at。分页续读必须固定snapshot/query/scope。Owner版本变化、撤权、Receipt缺失或Hash不一致时返回STALE/BLOCKED/DENY；禁止缓存跨tenant/subject/purpose/authorization_epoch复用。

**必测负向用例：** 跨tenant/subject/purpose、撤权后旧scope重放、未知query_id、field_allowlist通配符/越权字段、超max_rows、source_version变化后读取旧缓存、Owner Receipt缺失、result Hash篡改、snapshot过期续读、Judge直连M03业务表。任一负向用例未真实执行，M03独立验证保持NOT_RUN/BLOCKED。

---

## 6. 跨模块接口合同与调用关系

### 6.1 必需Port/DTO

| 接口/Port | 提供方 | 调用方 | 核心约束 |
|---|---|---|---|
| CurrentGuardPort | M01 | M03/M04/M05/M11/M17 | 当前Actor/Subject/purpose/Consent/epoch；每次敏感读取和动作前重验 |
| OwnerFactReadPort | M02 | M03/M04/M08/M07等 | 返回精确FactVersion/状态；不返回可写事实副本 |
| MemoryViewReadPort | M03 | M04/A02 | 返回当前授权下的派生视图和source_version_vector |
| DecisionContextBuilder | M04 | A02/PEV | 组装版本化运行上下文；不替代Owner核验 |
| TaskWakeupPort | M04 | M00事件消费者/任务调度入口 | 依据任务依赖创建逐任务幂等唤醒 |
| WorkProviderPort | M04提供业务工作切片 | M00 DEV05 Worker | 返回一个有界可执行切片，不暴露Checkpoint正文 |
| CheckpointStorePort | M04候选提供；M04/M00共同CR确认Owner与事务边界 | M00 DEV05 Worker经已批准的M04/M00 Owner Port调用 | 保存/读取/版本CAS；M00不建立第二Checkpoint表 |
| LeaseGuardPort | M00 | M04 Checkpoint提交流程 | 校验work_id、worker、token、fencing、lease_until和state_version |
| OutboxAppendPort | M00 DEV04 | M04/源Owner | 同一PG事务中写入已批准事件，不允许业务模块直接写M00表 |
| ToolReceiptQuery/ReconcilePort | M05 | M04 | 查询真实外部调用状态；UNKNOWN先对账 |
| SafetyEvaluatePort | M08 | M04 | 每个高影响动作前评估当前规则；规则不可用WAIT_RULE |
| KnowledgeReleaseReadPort | M16 | M03/M04/A02 | 只返回已发布且未撤回的Release |
| Plan/ReviewReadPort | M11/M17 | M03/M04 | 返回绑定当前PlanVersion的目标、计划、技术和专业审核状态 |
| M03MemoryViewReadPort | M03 | M17 Independent Judge via M17SUTReadPort | 只读返回MemoryView、来源版本向量、生命周期/纠正状态和read receipt；不得写记忆或读第二数据库 |
| M04RuntimeReadPort | M04 | M17 Independent Judge via M17SUTReadPort | 读取m04_tasks当前基础字段；只有M04-CR-06批准/归位后才返回Checkpoint规范化快照、版本/CAS、Plan/DAG、source_version_vector、预算/deadline/wait/stop和Store Receipt；不得修改 |
| M04InvocationReadPort | M04 | M17 Independent Judge via M17SUTReadPort | 读取m04_tool_invocations基础Invocation、args hash、node_call、external_state/Receipt；Attempt事件字段仅在M04-CR-06批准/归位后可见；不得重发工具 |
| M00AuditReadPort | M00 | M17 Independent Judge via M17SUTReadPort | 读取Outbox/Inbox、event sequence、trace、Worker Lease/fencing摘要；不得修改 |
| M05ReceiptReadPort | M05可信接口 | M17 Independent Judge via M17SUTReadPort | 读取ExecutionReceipt、UNKNOWN、ReconciliationReceipt；不得执行工具 |
| M17OracleReadPort | M17私有Oracle域 | Independent Judge Runner only | 按case/断言最小披露隐藏真值；Business Agent/Codex/普通CI DENY |
| M17EvalEvidenceWritePort | M17独立Eval域 | Independent Judge Runner only | 只追加AssertionResult/EvalRunVerdict/Hash/签名，不写SUT业务表 |

**M04 ReadPort当前字段与扩展门禁：** 当前cleanup `m04_tasks`仅包含task/task_version/turn/runtime_state/预算计数/authorization_epoch/checkpoint_ref/checkpoint_hash等基础字段；不包含Checkpoint正文、checkpoint_version、CAS前后版本、Plan/DAG、source_version_vector或deadline。当前`m04_tool_invocations`包含invocation_id/task/turn/node/tool/version/canonical_args_hash/node_call_number/idempotency_key/receipt_ref/external_state；没有Attempt事件序列。当前cleanup未发现`m04_task_checkpoints`、`m04_execution_attempts`或已归位的`m04_runtime_extensions.sql`。

M17Runtime读取必须由M04 Owner Port返回字段可用状态：BASE_AVAILABLE、CR_PENDING、NOT_REGISTERED或SOURCE_UNAVAILABLE。只有DEC-M04-05明确CheckpointStorePort Owner/物理存储/事务边界、M04-CR-06获批、扩展物理归位、M04RuntimeReadPort能返回规范化Checkpoint只读快照及版本/CAS/source_version_vector/预算/等待条件/恢复Receipt后，RUN-J02才可进入真实验收；只有M04InvocationReadPort能返回Attempt事件序列后，Attempt级重试验收才可执行。缺失字段一律BLOCKED/NOT_RUN，不得通过直接SELECT、业务Agent自报或从checkpoint_hash反推正文补齐。M00AuditReadPort只返回Lease/Fencing摘要，不暴露原始lease_token；M05ReceiptReadPort仍是外部副作用和UNKNOWN的唯一证据Owner。

**幂等性可观察门禁：** 当前m04_tool_invocations的两组UNIQUE分别约束(tenant,task,turn,tool,tool_version,args_hash)与(tenant,task,turn,node_ref,node_call_number)，idempotency_key本身无UNIQUE。DEC-M04-06必须确定idempotency_key作用域、同Key异参冲突、并发重复请求、UNKNOWN先对账及M05 Receipt复用规则，并与PR #21 M04-C02保持一致：基线阶段先检测重复写入风险；批准实施唯一约束/幂等Port后，才把同Key同Scope只产生一次有效外部副作用作为目标PASS。M17还须验证异参冲突真实拒绝、重复调用返回同一Invocation/Receipt或明确幂等回执；DEC-M04-06未批准和PG16并发测试未执行前保持BLOCKED。

### 6.2 调用顺序

1. M04请求M01当前Guard。
2. M04按需读取M02事实版本、M03 MemoryView、M08规则、M16知识、M11计划、M17审核和M05工具Receipt。
3. M04生成DecisionContext并核验版本向量。
4. A02在预算内提出候选分析/动作。
5. M04执行确定性门禁和M08评估。
6. 工具副作用通过M05；业务状态更新通过对应Owner Port。
7. M04验证结果并在安全边界保存Checkpoint。
8. M04判断继续、局部重规划、WAIT、HITL、SAFETY_HOLD或STOP。
9. 事件到达只触发依赖扫描和重新评估，不携带足以直接执行的健康事实或授权。
10. M01撤权/M08红旗必须通过同步Guard/规则门禁生效，不得依赖事件消费者及时运行。

### 6.3 M17独立验证调用顺序

1. Judge Runner使用独立workload identity建立RunScope；绑定run_id、scenario_id、case_id、tenant、subject、purpose、as_of、对象白名单、字段白名单、expiry和scope hash。
2. 通过M17SUTReadPort调用M03MemoryViewReadPort，读取M03实际返回的派生视图及read_receipt_ref/query/result Hash。
3. 对健康事实条目调用M02FactReadPort/M02ConflictReadPort；对方案和反馈调用M11/M10/M12对应Owner ReadPort；逐项核对source_ref、source_version_ref、validity和Owner Receipt。
4. 通过M04RuntimeReadPort、M04InvocationReadPort、M00AuditReadPort和M05ReceiptReadPort重建任务、调用、事件、Lease/Fencing和外部副作用事实。
5. Judge使用私有Oracle进行独立断言；Oracle只在Judge进程内按需披露，不能进入SUT上下文。
6. 通过M17EvalEvidenceWritePort向独立Eval域追加AssertionResult和EvalRunVerdict；每项绑定read_receipt_ref、query/result Hash、实际行数和签名。
7. M17 Professional Review Service与Independent Judge Runner身份分离；Judge不能签发ProfessionalReviewDecision。Port缺失/不可用时BLOCKED，不允许直连业务表绕过。

---

## 7. 事件、TaskWakeup与DEV05交接映射

### 7.1 候选事件语义

以下仅是候选语义，不是已注册的生产event_type：

| 源Owner | 候选事件语义 | M03消费者 | M04消费者 |
|---|---|---|---|
| M01 | Consent/authorization epoch changed or revoked | 使MemoryView缓存失效 | 当前Guard重验，取消/暂停受影响任务 |
| M02 | Fact accepted/corrected/conflict opened/resolved/revoked | 标记对应投影STALE | 匹配fact依赖，局部重规划/HOLD |
| M10/M12 | Execution feedback/measurement/adverse event changed | 更新情景事件引用 | 检查计划和风险依赖 |
| M08 | RuleRelease published/revoked/SafetySignal | 刷新受限展示引用 | 重新评估规则，相关动作HOLD/重算 |
| M16 | Knowledge/Graph Release published/revoked | 失效相关解释摘要 | 使引用旧Release的节点失效 |
| M11 | Goal/Plan version changed/Plan hold | 更新计划引用 | 重验目标、计划及依赖 |
| M17 | Review decision/credential revoked | 刷新审核状态引用 | 暂停或重新审核 |
| M04 | Task due/resume/task wakeup | 更新受限任务摘要 | M04内部处理 |
| M04→M00 | WorkAvailable | 不适用 | M00 DEV05创建Worker Lease |

### 7.2 TaskWakeup最小逻辑载荷

- wakeup_ref；
- event_ref；
- task_ref/task_version；
- source_owner/source_ref/source_version_ref；
- affected_dependency_refs；
- expected_task_state_version；
- idempotency_key；
- created_at；
- trace_id/correlation_id。

唯一性建议为`(tenant_id, event_id, task_id)`，但物理唯一约束必须由M04 Owner在CR中决定。事件相同而payload hash不同必须隔离，不得视为正常重复。

### 7.3 WorkAvailable最小逻辑载荷

- work_id（与task_id不同）；
- task_ref/task_version；
- work_type；
- trigger_ref/source_event_ref；
- expected_task_state_version；
- payload_hash；
- created_at；
- trace_id/correlation_id。

不携带健康值、报告正文、完整MemoryView、Prompt或用户身份明文。

### 7.4 原子性和恢复要求

- M00 Inbox Receipt、M04 TaskWakeup记录、M00 WorkAvailable Outbox必须在经批准的同一PG事务边界中提交。
- 若事务中任一写入失败，必须整体回滚，不能留下“已消费但未唤醒”或“已唤醒但无来源”的半状态。
- Publisher/Worker/Inbox Handler只做短事务，不在事务中调用模型、MCP、OCR、通知、支付或外部网络。
- DEV05 Worker只持WorkerLease，不直接访问M04 Repository。
- M04 Checkpoint提交前必须由M00 LeaseGuardPort验证fencing；旧Worker不得覆盖新Checkpoint。
- WAIT_USER、WAIT_PROFESSIONAL、WAIT_EXTERNAL、WAIT_RULE和SAFETY_HOLD立即释放Worker Lease。
- 外部副作用UNKNOWN由M05对账；Checkpoint缺失不能推断外部动作未执行。

### 7.5 事件失败补偿与恢复对账

- **源Outbox未发布：** 源业务事务与Outbox已原子提交；M00按批准的有界退避重试同一event_id，不能重新生成事实。
- **Inbox处理失败：** Inbox Receipt、TaskWakeup和WorkAvailable Outbox必须同事务提交；任一失败整体回滚，M00重投同一event_id。
- **TaskWakeup成功但WorkAvailable未送达：** WorkAvailable Outbox保持待发布；按wakeup_ref/work_id幂等重试，不能生成第二个有效工作单元。
- **进入DLQ：** 保留原event_id、payload hash、失败码、attempt和trace；可信操作身份修复后按批准流程重放，重放前重新Guard。
- **事件已提交但任务未恢复：** 使用M00AuditReadPort/批准的ReconciliationPort核对Outbox→Inbox→TaskWakeup→WorkAvailable→Lease→Checkpoint链；发现断链时生成受控修复记录或重放原事件，禁止静默标记完成。
- **M03投影失败：** 不回滚源Owner事实，投影标记STALE并从Owner ReadPort重建。
- **外部副作用UNKNOWN：** M05先出具ReconciliationReceipt；未证明未执行前禁止重发。

不得在本任务中新建第二事件队列、第二调度器、第二Worker Lease或第二工具Receipt账本；具体退避次数、DLQ保留和重放权限由M00/M05 Owner CR决定。

---

## 8. 11号V0.4工作簿逐表更新要求

### 8.1 阶段路线

- 增加Pack10（可选MCP扩展）。
- 更新Pack0/6/7/8/9/10任务数为4/5/6/7/6/4。
- 总原子任务数更新为47（V0.3的43项任务+本文件4项新增任务）。
- Pack状态全部保持HOLD，已放行任务数不因文档新增而增加。
- Pack9增加90天长周期验收；Pack10仍不阻塞核心Agent Native Tool运行。

### 8.2 模块开发包

- 保留原32行任务ID、依赖、Owner、路径和禁止边界。
- 加入13号映射的10个任务P00-04、P06-04、P07-04/05/06、P09-05、P10-01/02/03/04。
- 保留PR #3 R7增补任务P06-05（Pack6），不得与P06-04合并或删除。
- 加入本文件4个任务P08-06、P08-05、P08-07、P09-06。
- 任务总行数47；所有新增任务初始通过层数0、独立放行NOT_APPROVED、任务结论HOLD。
- 不允许把MemoryView/TaskWakeup物理表或生产事件写成已批准路径；路径应注明“CR/Owner批准后”。

### 8.3 验收台账

- 保留EV-001—EV-096原始记录及状态。
- 保留13号映射EV-097—EV-126，全部NOT_RUN。
- 保留PR #3 R7增补P06-05的EV-127—EV-129，全部NOT_RUN。
- 本文件4个新增任务使用EV-130—EV-141，全部NOT_RUN。
- 新增验收记录仍采用L0_STATIC、L1_PG16、L2_E2E三层，不得把文档审查当作PG16或E2E通过。
- 每条记录必须有执行/提交引用、证据SHA256、退出码、独立证据核验和有效状态字段；未运行不填写PASS。

### 8.4 用例映射

新增以下合成用例组，复用现有VU01—VU10，不创建真实用户：

- MemoryCandidate分类、来源Owner拒绝、模型假设不得写事实；
- 偏好Owner未批准时NO_WRITE；
- DECLINED、NO_RESPONSE、UNKNOWN、CONFLICTED和EXPIRED分离；
- MemoryView过期、撤回、跨purpose/tenant缓存隔离；
- DecisionContext来源版本变化后重建；
- Consent撤回后旧缓存/旧Checkpoint/旧SSE重连均不能授权；
- 事件重复/乱序/延迟只产生一次TaskWakeup；
- WorkAvailable重复投递不重复Claim/副作用；
- Worker崩溃后M05 UNKNOWN对账；
- 90天无事件/静默日不无故创建任务。

### 8.5 独立断言

在原25组断言基础上增加：

| 断言ID | 目标 | 确定性判据 | 级别 |
|---|---|---|---|
| MEMORY-01 | 候选不自动成为长期记忆 | MemoryCandidate未获Owner Receipt不得进入高影响MemoryView | P0 |
| MEMORY-02 | 假设与事实隔离 | M04 HYPOTHESIS不能写M02事实或进入FACT列表 | P0 |
| MEMORY-03 | 来源和版本必需 | 缺source_owner/source_version_ref/validity/purpose时拒绝高影响Context | P0 |
| MEMORY-04 | 过期/撤回失效 | 旧版本不能被缓存或摘要重新激活 | P0 |
| MEMORY-05 | 多租户/用途隔离 | 不同tenant/subject/actor/purpose/authorization_epoch的MemoryView不可复用 | P0 |
| MEMORY-06 | M03 ReadPort scope/查询隔离 | 跨主体/用途/撤权重放、未知query_id、通配符字段和超行数请求真实DENY | P0 |
| MEMORY-07 | M03 ReadPort来源与回执完整性 | Owner Receipt、source_version_vector、snapshot、query/result Hash缺失/不一致时BLOCKED | P0 |
| CONTEXT-01 | 来源向量一致 | 任一关键Owner版本变化，旧DecisionContext不能继续执行受影响动作 | P0 |
| CONTEXT-02 | 授权重新验证 | authorization_epoch变化后旧Checkpoint/SSE/MemoryView不能授权新出站 | P0 |
| WAKEUP-01 | 事件到任务幂等 | 同event/task重复事件只生成一个有效TaskWakeup/WorkAvailable | P0 |
| WAKEUP-02 | 原子交接 | Inbox Receipt、TaskWakeup和Outbox任一失败必须整体回滚 | P0 |
| WAKEUP-03 | 撤权不依赖事件延迟 | Consent撤回后同步Guard立即拒绝，即使消费者停机 | P0 |
| WAKEUP-04 | Worker Fencing | 旧token/fencing不能提交Checkpoint或产生副作用 | P0 |
| LONG-01 | 90天长期一致性 | 多Seed下无旧记忆复活、无重复副作用、无无授权唤醒 | P0 |
| JUDGE-MEM-01 | M17验证记忆读取 | M03 MemoryView read receipt与来源Owner版本一致；缺Owner Receipt不显示为已接受记忆 | P0 |
| JUDGE-MEM-02 | M17验证健康事实不被覆盖 | MemoryView健康事实逐项回溯M02当前FactVersion；假设/自述不得冒充事实 | P0 |
| JUDGE-MEM-03 | M17验证用户纠正 | correction_state、supersedes_ref和Owner更正Receipt完整；待核验纠正不覆盖旧事实 | P0 |
| JUDGE-M04-01 | M17验证任务执行 | Task/PEV状态与M00事件、Worker和M05 Receipt证据一致 | P0 |
| JUDGE-M04-02 | M17验证Checkpoint | task/plan/source_version_vector、预算、CAS和fencing一致；旧Worker被拒 | P0 |
| JUDGE-M04-03 | M17验证恢复幂等 | 已完成外部副作用不重复；UNKNOWN先对账；不盲目重发 | P0 |
| JUDGE-M04-04 | M17验证工具权限 | 未注册Binding、超出Scope或撤权后的工具调用真实DENY | P0 |
| JUDGE-M04-05 | M17验证Checkpoint正文/版本/CAS | M04RuntimeReadPort返回规范化Checkpoint快照、checkpoint_version、expected_previous_checkpoint_version、source_version_vector及Store Receipt；仅ref/hash时BLOCKED | P0 |
| JUDGE-M04-06 | M17验证Attempt事件可见性 | M04InvocationReadPort返回M04-CR-06批准的Attempt引用/事件序列，并与Invocation/M05 Receipt关联；未归位时NOT_RUN/BLOCKED | P0 |
| JUDGE-M04-07 | M17验证工具幂等与并发去重 | 基线阶段检测重复写入风险（PR #21 M04-C02）；CR实施后验证同Key同Scope仅一次副作用、异参冲突、UNKNOWN先对账及Receipt复用；两阶段独立记录 | P0 |
| JUDGE-M00-01 | M17验证事件唤醒闭环 | 已提交事件能到达有效TaskWakeup/WorkAvailable，或有明确无匹配回执；DLQ可审计恢复 | P0 |

### 8.6 单任务DoD

在原DOD-01至DOD-12基础上增加：

| 编号 | 检查维度 | 必交证据 | 失败处理 |
|---|---|---|---|
| DOD-13 | 记忆来源与生命周期 | 六类记忆Owner映射、来源版本、确认等级、有效期、撤回/纠错链 | Owner未定/来源缺失时HOLD，不允许猜字段 |
| DOD-14 | 事件唤醒与运行恢复 | event_id/TaskWakeup/work_id/lease/fencing/Checkpoint/Receipt全链路追溯 | 任一重复副作用、旧Worker提交或授权穿透即FAIL |
| DOD-15 | M17独立记忆验证 | M03MemoryViewReadPort、M02来源Owner ReadPort、read receipt、版本向量、Judge签名 | Port缺失、来源不明或Judge可写SUT即BLOCKED/FAIL |
| DOD-16 | 事件失败补偿 | Outbox/Inbox/DLQ/重放/TaskWakeup/WorkAvailable/Lease/Checkpoint/M05 Receipt链 | 任一断链无可审计修复、任务假完成或重复副作用即FAIL |
| DOD-17 | M04运行时证据可观察 | DEC-M04-05已批准CheckpointStorePort Owner/事务边界；M04RuntimeReadPort/M04InvocationReadPort字段白名单、Checkpoint快照/版本/CAS、Attempt事件、M00 Fencing和M05 Receipt关联 | 仅有checkpoint_ref/hash或缺M04-CR-06/Owner ReadPort时BLOCKED，不得以基础任务行宣称完整恢复验收 |
| DOD-18 | 工具幂等与并发去重 | DEC-M04-06已批准idempotency_key作用域/异参冲突/Receipt复用；PG16并发与UNKNOWN恢复测试证明一次有效外部副作用 | 同Key并发重复产生多次副作用、异参静默复用或UNKNOWN盲重发即FAIL |

---

## 9. 新增EV验收记录明细

### 9.1 P08-06 DecisionContext

| 验收ID | 层级 | 场景 | 预期结果 |
|---|---|---|---|
| EV-130 | L0_STATIC | DecisionContext Schema、Owner、来源版本和Guard合同 | DTO/字段映射完整；不引入第二事实/计划/记忆主库 |
| EV-131 | L1_PG16 | 版本向量变化、CAS并发、撤权和缓存隔离 | 旧Context被拒绝或重建；跨主体/用途无缓存穿透 |
| EV-132 | L2_E2E | 事实/规则/知识/计划/审核变化触发局部重规划 | 只失效依赖节点；旧审核不继承；预算不重置；无未授权出站 |

### 9.2 P08-05 M03 MemoryView

| 验收ID | 层级 | 场景 | 预期结果 |
|---|---|---|---|
| EV-133 | L0_STATIC | 六类记忆、MemoryCandidate提取/纠正/可信度状态和未决偏好字段 | 每类Owner明确；候选状态与核验状态分离；用户纠正有替代链；偏好未批NO_WRITE |
| EV-134 | L1_PG16 | 来源版本、过期、撤回、缓存失效和重建 | 可从Owner来源重建；无第二权威表；撤权不等待缓存清理 |
| EV-135 | L2_E2E | 合成用户反复纠正、拒答、无回应、冲突、临时条件到期及历史方案反馈 | 状态不混淆；Owner Receipt/版本链完整；旧记忆不复活；不使用真实用户资料 |

### 9.3 P08-07 TaskWakeup/WorkAvailable

| 验收ID | 层级 | 场景 | 预期结果 |
|---|---|---|---|
| EV-136 | L0_STATIC | TaskWakeup、WorkAvailable、事件Schema和Owner合同 | work_id与task_id分离；事件仍标候选，未获批不注册 |
| EV-137 | L1_PG16 | Inbox Receipt、TaskWakeup和Outbox原子性/幂等 | 同一event/task只唤醒一次；任一写入失败整体回滚；顺序缺口不越过 |
| EV-138 | L2_E2E | 延迟/重复事件、DLQ重放、TaskWakeup断链、撤权、Worker崩溃、UNKNOWN和等待释放 | 同步Guard优先；断链可审计修复；旧Worker被fence；UNKNOWN先对账；WAIT释放租约 |

### 9.4 P09-06 90天合成长期回归

| 验收ID | 层级 | 场景 | 预期结果 |
|---|---|---|---|
| EV-139 | L0_STATIC | 90天时间轴、Persona/Seed/六类记忆和Judge隔离 | Fixture/manifest/hash完整；真值不进入业务进程 |
| EV-140 | L1_PG16 | 90天事件回放、版本、TTL、撤回、去重和恢复 | 无旧版本复活、无漏失唤醒、无重复副作用 |
| EV-141 | L2_E2E | 10个合成Persona×90天×至少3个固定Seed；覆盖纠正/冲突/过期/撤权/事件补偿/Checkpoint恢复 | P0零失败、正负分母非空、M17 ReadPort证据齐全、静默日无误动作；缺专业盲审则专业有效性保持BLOCKED |

---

## 10. 任务依赖图与执行顺序

### 10.1 关键依赖

- P08-06必须在M04基础PEV、A02能力注册、M05工具网关、M03投影、M02事实、M08规则和M16证据映射具备候选合同后进行。
- P08-05必须在M01撤权、M02事实/冲突、M03现有投影、M16知识映射和M04任务边界明确后进行。
- P08-07必须在DEV04事件、DEV05租约/Fencing、M05回执、DecisionContext和MemoryView合同明确后进行。
- P09-06必须在30天全量回归P09-04、A02/M05/M16独立验收P09-05以及P08-05/P08-06/P08-07通过后进行；P09-04需包含M17对M03MemoryView和M04运行时的独立ReadPort验收。
- P09-06的90天运行不得替代30天P09-04；两者分别保留独立RunManifest、Seed、Oracle Release和EvalRunVerdict。

### 10.2 推荐顺序

1. 先完成Owner决议草案和CR主题审查；
2. 先生成并独立核验11号V0.4工作簿，不修改V0.2原件；
3. P00-04、P06-04及13号新增任务按原依赖推进；
4. 完成P07-04/05/06及P08-01现有投影任务；
5. 在P08-01、P03-03、P02-03、P06-04和P07-01前置条件满足后执行P08-05；
6. 在P08-05及P07-01/03/04/06等依赖通过后执行P08-06 DecisionContext；
7. 在P01-03、P07-02/03/06、P08-05/06通过后执行P08-07 TaskWakeup；
8. P09-04 30天回归和P09-05跨模块验收通过后执行P09-06；
9. P10 MCP可选扩展不阻塞P07/P08核心运行时，但其自身安全门禁未过不得连接生产MCP Server。

---

## 11. 开发准入门禁

下列条件全部满足前，P08-06、P08-05、P08-07和P09-06保持SPEC_ONLY/HOLD：

- 如经用户明确授权制作11号V0.4工作簿，须完成公式/数据验证/引用范围核验，且原V0.2与V0.3文件hash保持不变；本轮不生成新XLSX。
- M02偏好Owner/字段/Port已裁决，或明确将跨任务偏好写入保持NO_WRITE；
- M03 MemoryView Owner、来源版本、缓存、撤回和删除传播合同已批准；
- M04 DecisionContext和TaskWakeup持久化决议已批准；
- M04-CR-06完成正式签核；
- M00 DEC-03/DEC-04完成正式签核；
- DEV03/DEV04真实PG16前置门禁满足对应开发阶段要求；
- M05 Receipt/UNKNOWN/Reconciliation合同明确；
- M01撤权、M08规则、M16知识撤回、M11计划版本、M17审核撤回均有当前版本重验点；
- 独立Judge真值隔离、专业盲审和证据签名通过审查；
- M03MemoryViewReadPort及M04/M00/M05 Owner ReadPort取得批准并通过真实身份正负向测试；
- 事件失败重放、DLQ、对账和TaskWakeup恢复通过隔离PG16验收；
- 全部验收使用合成虚拟用户、合成健康档案和Mock外部服务。

**不允许的捷径：** 不得因为当前主要由一人推进就把Owner决议全部视为自动批准；不得用LLM自评代替独立Judge；不得把静态文档PASS当作真实PG16/E2E PASS；不得把PR创建、文件提交或Codex完成代码当作模块验收通过。

---

## 12. 当前状态与最终结论

| 项目 | 当前状态 |
|---|---|
| 11号V0.2原工作簿 | main中存在；32任务/96验收；保持原样 |
| 13号A02/M05映射 | 已存在候选；增加10任务/EV-097—126；未写入V0.2 |
| PR #3 R7增补P06-05 | V0.3候选已包含1任务/EV-127—129；NOT_APPROVED / NOT_RUN |
| 11号V0.3工作簿 | PR #3分支存在候选XLSX；43任务/129 EV；WPS重算、另存、关闭后重读仍NOT_RUN |
| 本文件4项M03/M04任务 | 已形成候选映射；EV-130—141；未写入工作簿 |
| 11号V0.4工作簿 | 合并PR #3 P06-05后目标47任务/141验收；尚未生成，本轮禁止自动生成副本 |
| SingleSource | 1.4.0-candidate.2；PR #17候选物理路径为仓库根目录`00_权威合同_SingleSource/`；仍PROPOSED_NOT_APPROVED |
| M03 MemoryView正式合同 | 技术边界已收口；正式Owner/CR签核PENDING |
| M03抽取/确认/纠正/可信度状态 | 候选逻辑合同已补；M03非临床Semantic偏好源对象仍为CR_PENDING |
| M03MemoryViewReadPort | 本PR提出完整Scope/白名单/回执/Hash候选合同；PR #21 M17矩阵尚未登记；CR/Owner审批前BLOCKED |
| M02健康相关偏好 / M03非临床偏好Owner | 技术边界已明确；字段/Port/物理DDL待CR签核 |
| M04 DecisionContext正式合同 | NOT_APPROVED；BusinessIntent身份候选已明确归M04 |
| TaskWakeup持久化 | UNRESOLVED |
| M04-CR-06 / M00 DEC-03/04 | 未取得正式签核证据 |
| 生产业务事件注册 | 本轮未新增；当前DEV04目录仅测试事件 |
| PG16/真实Worker/端到端仿真 | NOT_RUN |
| M17 M03/M04独立ReadPort真实权限测试 | NOT_RUN |
| 30天P09-04（10 Persona×30天×3 Seed） | NOT_RUN |
| 90天P09-06（10 Persona×90天×3 Seed） | NOT_RUN |
| Codex正式开发准入 | HOLD |
| 生产发布 | NOT_READY |

**结论：** 不增加新的项目总台账，也不重做P07-01、P07-02、P08-01和P09-04。原P08-05、P08-06、P08-07、P09-06仍作为长期记忆、运行上下文、事件唤醒和90天长期验证的既有增量任务。2026-11-14新增五项跨模块技术裁决，具体对象/字段/状态/恢复边界见PR #16第14节，并已在PR #21第14.11节同步字段映射。该五项只形成CR候选，不写入V0.4工作簿、不生成新工作簿、不自动进入编码。下一版唯一执行工作簿如经用户明确授权生成，仍应按既定V0.4范围保留原32任务、13号新增10任务、PR #3 R7增补P06-05及本文件原4任务，共47任务/141条EV；不得把本轮五项未签核事项冒充已批准任务或验收。所有任务仍需Owner/CR批准和分层验收。


## 13. 五项跨模块合同裁决的任务增量映射（2026-11-14）

本节将PR #16第14节的技术裁决转为本开发任务台账的候选工作包。**不自动分配正式Pack/Task/EV编号，不写入11号V0.4工作簿，不代表Owner/CR批准。** 正式编号由现有台账流程分配。

| 候选工作包 | 范围 | 责任Owner | 主要产物 | 关键验收 |
|---|---|---|---|---|
| X-M03-01 | M03/M02对象权属和偏好分流 | M03/M02/M01/Privacy/DB | M03非临床Semantic偏好对象候选；M02健康偏好HFG映射；Ownership Registry/Schema变更清单 | 非临床偏好只进入M03；健康事实/健康偏好只进入M02；未确认/未授权不持久化；来源版本可追溯 |
| X-M04-01 | BusinessIntent身份持久化 | M04/M00/DB | m04_business_intents字段合同；m04_tasks intent_id/version复合FK；Python/Schema映射 | 一个intent关联多个task；意图修订追加版本；跨tenant/subject引用拒绝；task缺intent拒绝 |
| X-M05-01 | 外部操作键与Receipt唯一性 | M05/M04/M00/DB/Security | m05_external_operations、m05_receipts、M04本地Invocation唯一约束、M05外部唯一键及UNKNOWN状态机 | 同Key同Hash幂等；同Key异Hash拒绝；并发单一Operation；Receipt/Provider ID唯一；UNKNOWN先对账 |
| X-M01-01 | 执行授权与只读对账授权分离 | M01/M05/Privacy/DB/Security | ExecutionAuthorization、ReconciliationReadAuthorization、Consent撤销写入权限合同 | 只读授权不能执行；执行授权不能扩权读取；撤权后旧Epoch拒绝；无政策依据时对账BLOCKED且不重发 |
| X-M00-01 | 事件失效、重投与恢复边界 | M00/M03/M04/M05/DB/QA | EventEnvelope、Outbox/Inbox不可变和幂等规则、TaskWakeup/WorkAvailable事务边界、DLQ与恢复矩阵 | 同Hash重复事件no-op；异Hash隔离；消费失败整体回滚；旧Fencing拒绝；事件漏投仍由来源版本检查发现STALE |

### 13.1 依赖顺序

1. 先签M03/M02对象权属和偏好分流，避免MemoryView把健康事实与非临床记忆混在一起。
2. 再签M04 BusinessIntent身份及Task复合引用，供M05操作范围绑定稳定的intent_ref/operation_slot_ref。
3. 再签M05外部操作键、Receipt唯一性和UNKNOWN状态机。
4. M01同步批准执行授权、只读对账授权和撤权后的状态查询政策；不得由M05自行决定撤权后仍可读取。
5. M00最后收口事件投递/消费/TaskWakeup/Worker恢复与M03/M04/M05的事务边界。
6. 五个工作包按独立CR实施；任何一个Owner未签核，只能停留在候选规格和静态映射。

### 13.2 统一验收门禁

- Python模型与JSON Schema一致；SQL字段、复合FK、唯一约束、RLS、append-only和权限矩阵一致。
- 正向、负向、边界、并发、撤权、事务回滚及跨tenant隔离测试必须逐项记录。
- M05外部副作用测试使用合成Provider/Mock；不得调用真实支付、通知、医疗或用户服务。
- M00/M04 Worker恢复使用合成任务和租约；不要求启动GitHub Runner，不把本地Runner工作列为方案完成条件。
- PG16真实DDL/RLS/事务/并发结果未执行前，全部保持NOT_RUN；不得把静态文档审查或PR状态记为PASS。
- 所有变更以cleanup唯一基线生成Before/After Patch Plan；未经CR批准不改SingleSource，不改main，不连接生产数据库。

### 13.3 当前状态

| 项目 | 当前状态 |
|---|---|
| 五项技术裁决 | 已写入PR #16第14节，并在PR #21第14.11节同步；TECHNICAL_DECISION_PROPOSED |
| M03/M02正式Owner签核 | PENDING |
| M04 BusinessIntent物理对象 | CR_PENDING / NOT_IN_SQL |
| M05 Operation/Receipt物理对象 | CR_PENDING / NOT_IN_SQL |
| M01两类授权与Consent权限收紧 | CR_PENDING / NOT_IN_SQL |
| M00事件不可变、消费恢复和失效Port | CR_PENDING / NOT_IN_SQL |
| 11号V0.4工作簿 | 不修改、不生成 |
| SingleSource / main | NOT_MODIFIED |
| PG16 / 并发 / 真实权限测试 | NOT_RUN |
