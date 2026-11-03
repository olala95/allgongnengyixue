# Codex 开发总控手册
开发顺序与单任务执行规范

V0.2候选版　2026年11月2日　ARCH-20261102-V1.4-CANDIDATE

本手册用于正式编码前的分包、范围控制和独立验收。沿用V0.1的现有DEV01/02/03不重做、单切片执行、合成数据、Owner单写、证据分层及不自批原则，按本轮M01至M17候选收敛更新为Pack0至Pack9，共32个原子任务。V0.1原Word及原Excel保留，当前文件是新候选版本。

当前唯一候选入口是01号基线、02至09号细规和SingleSource；它们不因“候选工程规格写全”自动变成正式批准基线。S0概念、S1候选、S2已批准可开发、S3实现、S4独立验收分开。当前新增台账执行项初值NOT_RUN，各Pack为HOLD，不复制历史PASS充当本轮实库或仿真结果。

## 1 新旧手册的关键差异

| V0.1保留项 | V0.2执行规定 |
| --- | --- |
| DEV03先补验收 | 先Pack0识别实际Git、迁移头及测试收集数。历史原版7 PG，Slice0为9 PG，其他仓库按实际；不得固定写7/7。 |
| M00到数据底座优先 | 可靠事件→身份/撤权→事实/冲突，随后安全、计算求解、知识、运行时、正式计划审核、独立仿真。 |
| 独立验证和专业审核 | M17技术回执、工作队列、专业决定独立；修改后批准新版本，C端确认后M11同版激活。 |
| 合成虚拟用户 | 四角色隔离、25断言组、10人30天及F01/M04追溯；不以聊天自评、全拒绝或平均分放行。 |
| 未批规则保守默认 | 保持CR-032/033 OPEN；允许授权范围内静态设计/合成契约工作，涉及未批生产语义或越界执行继续阻断。 |

平台仍是模块化单体加独立Worker，A01/A02双核与M04 Orchestrator；逻辑模块不等于微服务。不增加第二事实库、知识库或状态机，不因开发顺序制造平行Owner。

<!-- PAGEBREAK -->

## 2 权威输入与候选冻结

| 输入ID | 本轮唯一引用入口 |
| --- | --- |
| BASE | 01_项目总控与唯一架构基线裁决清单_V1.4候选版.docx |
| FACT | 02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版.docx |
| ORCH | 03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.1候选版.docx |
| AUTH | 04_M00_M01_双侧架构与F01逐章节联动修订条款.md |
| SAFE | 04_M08确定性医疗安全规则与DSSI相互作用引擎工程规格_V1.0候选版.docx |
| KB | 05_M16受控循证知识库与六大功能医学通路图谱工程规格_V1.0候选版.docx |
| PROFILE | 06_M03纵向患者状态模型与个人档案读投影工程规格_V1.0候选版.docx |
| CALC | 07_M07确定性营养计算与M09多目标配餐运筹求解器工程规格_V1.0候选版.docx |
| PLAN | 08_M11正式健康计划版本与M17专业审核双侧闭环工程规格_V1.0候选版.docx |
| EVAL | 09_M17虚拟用户四角色隔离仿真与独立断言评测系统工程规格_V1.0候选版.docx |
| DEV03 | M00-DEV03-AT_Codex正式任务书_V1.0.docx |
| DEV04 | M00-DEV04_工程任务书与验收规格_V1.0.docx |
| DEV05 | M00-DEV05_工程任务书与验收规格_V1.0.docx |

所有SQL/Pydantic/JSON Schema字段以00_统一代码契约_SingleSource为唯一代码合同。文档解释与代码冲突时记录差异、影响和Owner，不静默选择方便版本。每个任务冻结release manifest及SHA256，输入变更时重新检查范围和验收依赖。

DEV03输入为03_模块方案/M00_工程底座/DEV03_验收任务/M00-DEV03-AT下正式任务书；DEV04和DEV05采用对应模块目录中的V1.0任务书与矩阵，并叠加BASE已明确的全局事件身份与分区裁决。原旧DEV04只读方案不能覆盖V1.4事件身份注册要求。

V0.1手册/台账、10人30天文档及ZIP、F01 V0.5/V0.6用于兼容、覆盖及缺口追溯，不直接覆盖当前字段和状态。本轮源文件SHA256登记在source_inventory.json；全套候选文件以SHA256_全套交付清单.json及验证回执核对。真实执行仓库尚未连接，下面代码路径均是拟定路径，不冒称本资料工作区已有业务实现。

<!-- PAGEBREAK -->

## 3 单任务执行协议与三层验收

每次只执行一个Pxx-yy原子任务，或其明确授权的更小子任务。先读取AGENTS、实际仓库README、依赖锁、Git状态和迁移头，核对输入manifest、前置放行及当前差异，再实施文件白名单中的最小变更。已明确授权的可逆工作继续推进，不为同一授权重复请求确认。

| 层级 | 必须交付及禁止替代 |
| --- | --- |
| L0 静态与契约 | 格式/编译/类型/Schema/Owner/hash/状态图检查、合成单元断言；SQL文本检查不能证明数据库执行。 |
| L1 PG16隔离集成 | 实际服务版号、空库与兼容迁移、外键/RLS/事务/并发/超时、回滚与漂移；0 SKIP/FAIL/XFAIL。不可用时NOT_RUN。 |
| L2 E2E仿真 | 通过真实API/Worker/网关到PG与独立Judge的链路，包含故障与负向；允许的Mock边界逐项登记。Pack9执行全量300节点/seed。 |
| 独立放行 | 负责人或独立验收者核验上述证据和输入版本；PASS不代签CR，不代替专业审核；缺证据保持HOLD。 |

任务输入写明task_id、目标、Owner、前置依赖、唯一输入及hash、允许/禁止路径、迁移/API/事件影响、测试、回滚和未决项。实现后交付实际命令、退出码、collected/passed/failed/skipped/xfail、日志及artifact hash、Git diff/commit（若有）、CI run、数据库前后状态和下一任务。不得虚构commit或CI链接。

审批未决时继续不依赖它的只读盘点、设计与合成验证；不得自行补医学参数、专业资质、法域、价格/退款或生产参数。不连接生产、不触达真实用户，不使用真实或去标识化健康数据；不因本手册存在而获得push、发布或真实外部服务授权。

<!-- PAGEBREAK -->

## 4 Pack 0 存量只读盘点与DEV03实库验收

Owner：M00。前置：无下游前置；先冻结候选输入与只读盘点。

权威输入：BASE、DEV03，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P00-01 | 只读仓库及迁移盘点 |
| P00-02 | PG16迁移与全量数据库测试 |
| P00-03 | Ruff CI往返与独立放行 |

拟新增/修改路径：scripts/；backend/tests/test_dev03_pg_integration.py；migrations/；docs/evidence/pack00/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：不重做DEV01/02/03；不改旧revision、原OpenAPI及sandbox_mock；不以固定7项替代实际收集数。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | Git/分支/锁依赖/Alembic头识别，compileall、契约及Ruff；原件hash不变。 |
| L1 PG16 | 真实PG16连接、upgrade/db_check、全量pg标记用例0 SKIP/FAIL/XFAIL；漂移及一次性迁移往返。 |
| L2 E2E | 现有健康检查与禁用业务的API冒烟；CI真实run及独立放行，未触发CI保留NOT_RUN。 |

DEV03原始7项与Slice0 9项仅为历史识别线索。固定端口、库名、可销毁卷和迁移头均须现场确认；只有一次性隔离库才可做downgrade/re-upgrade。当前资料目录不是已识别的FastAPI工程，不能在这里虚构已执行实库验收。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 5 Pack 1 M00 DEV04可靠事件

Owner：M00。前置：Pack 0独立放行及本包相关Owner决策明确。

权威输入：BASE、DEV04，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P01-01 | 事件身份注册与分区迁移 |
| P01-02 | Outbox Publisher Inbox同事务幂等 |
| P01-03 | 顺序 重试 DLQ与崩溃回归 |

拟新增/修改路径：backend/src/nutrition_agent/m00/events/；migrations/versions/<new_event_revision>.py；backend/tests/pg16/events/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：不新建消息中间件；M00不分配业务版本；不把短Claim扩展为DEV05任务租约。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | Envelope/Schema/订阅白名单；event_id身份注册不分区，payload最小引用。 |
| L1 PG16 | Outbox/Inbox/DLQ分区与全局身份外键；业务+事件同事务，跨分区重复、乱序、旧Claim拒绝。 |
| L2 E2E | 重复投递/提交后崩溃/断点恢复不重复副作用；未知外部结果进入对账，28项旧矩阵重新映射。 |

不分区身份注册表持久约束event_id及occurred_at；分区Outbox/Inbox/DLQ引用对应身份，Inbox成功去重记录不随日志分区删除。至少一次投递与数据库副作用幂等分别验证，不能宣称跨系统exactly-once。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 6 Pack 2 M01 AUTH01至04可信身份与撤权

Owner：M01。前置：Pack 1独立放行及本包相关Owner决策明确。

权威输入：BASE、AUTH，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P02-01 | AUTH01及AUTH02身份 主体 监护与角色 |
| P02-02 | AUTH03可信上下文和行字段隔离 |
| P02-03 | AUTH04串行撤权 出站重验与传播 |

拟新增/修改路径：backend/src/nutrition_agent/m01/；backend/src/nutrition_agent/gateways/egress/；migrations/versions/<new_auth_revision>.py；backend/tests/security/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：客户端不能注入TrustedContext；payer/亲属/机构不自动授权；不改生产数据或共享超级用户角色。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | typed refs、服务/人类身份分流、字段白名单、PUBLIC T0不含主体；测试GUC不冒认证。 |
| L1 PG16 | FORCE RLS与非Owner应用角色；独立会话主体锁撤权、epoch推进、连接池清理、旧RR快照拒绝出站重用。 |
| L2 E2E | 跨主体/机构/监护错绑拒绝；撤权提交后新的受保护请求与出站重验均拒绝。 |

撤权共享主体事务锁、锁后新READ COMMITTED语句重验；旧RR快照不能出站复用。已开始查询/已发送数据不可追回，其他有效Consent应新评估而非全主体永久禁用。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 7 Pack 3 M02 FACT01 02 04事实与冲突

Owner：M02。前置：Pack 2独立放行及本包相关Owner决策明确。

权威输入：BASE、FACT，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P03-01 | FACT01双时态与CAS头版本 |
| P03-02 | FACT02 HFG唯一写入与幂等 |
| P03-03 | FACT04冲突票据与精确资格读 |

拟新增/修改路径：backend/src/nutrition_agent/m02/；backend/src/nutrition_agent/ports/report_ingest.py；migrations/versions/<new_fact_revision>.py；backend/tests/facts/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：M04不得写事实；报告/OCR和M10只提案；不新建PersonStateSnapshot或第二主库。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | FACT/HYPOTHESIS分表、双时态与日期精度；DERIVED_VALUE的输入版本链；报告接入Port仅受控提案。 |
| L1 PG16 | CAS头指针、HFG同键异hash冲突、事实/审计/事件原子；跨源冲突票据及decision_eligible阻断。 |
| L2 E2E | 错主体/缺单位/日期级旧报告/更正重传/并发提案；报告解析生产实现不在包内，未具备真实适配器不能冒称OCR E2E。 |

REPORT/M10输入只接认证提案Port，不在本包承诺完整OCR/记录模块；原始资料及定位归各Owner。冲突未解决阻断依赖个体化计算，M04假设绝不转存事实。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 8 Pack 4 M08确定性医疗安全引擎

Owner：M08。前置：Pack 3独立放行及本包相关Owner决策明确。

权威输入：SAFE、FACT，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P04-01 | 规则发布与确定性求值协议 |
| P04-02 | 红旗 人群 DSSI UL与资料门禁 |
| P04-03 | 合成种子与生产隔离负向测试 |

拟新增/修改路径：backend/src/nutrition_agent/m08/；backend/tests/safety/；backend/tests/fixtures/m08/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：安全阈值唯一Owner；LLM不编规则；合成种子不改标生产批准或enabled=true。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | 规则Schema/版本/hash；20红旗、五类叠加、30 DSSI、UL/资料及TTL种子范围；缺规则WAIT_RULE。 |
| L1 PG16 | 发布封印/撤回、输入事实绑定、规则回执不可变；生产配置合成规则不可用。 |
| L2 E2E | 急症优先、隐匿用药资料不足阻断、ADR暂停转M17、禁排毒话术；专业审核只用显式Mock回执。 |

M08保有全部规则权威；TTL与显著变化候选只作合成夹具。M17真实审核在Pack8接入，此处Mock必须有测试标识和精确版本，不得作为真实专业批准。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 9 Pack 5 M07精确计算与M09运筹求解

Owner：M07 M09。前置：Pack 4独立放行及本包相关Owner决策明确。

权威输入：CALC、SAFE，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P05-01 | M07目录 公式 派生值与独立复算 |
| P05-02 | M09硬约束编译和真实后端证据 |
| P05-03 | 受控烹饪渲染后置数值门 |

拟新增/修改路径：backend/src/nutrition_agent/m07/；backend/src/nutrition_agent/m09/；backend/tests/nutrition/；backend/tests/solver/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：不重复建设M06平行成分权威；不放宽安全约束；不伪称CP核心为IIS；不由M09签自己复算。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | Decimal/单位/生熟/保留率、输入fact绑定与剩余营养额度；MILP/CP-SAT版本和整数缩放。 |
| L1 PG16 | 解/约束/事实与规则同主体外键、追加式复算；缺关键系数WAIT_INPUT；实际后端可行/无解/超时测试。 |
| L2 E2E | 每餐每格5/10g步长、库存/保质期/预算/UL/DSSI；独立M07重算；渲染食材/克重/上限变化立即FAIL。 |

require_iis=true只能选择支持已审查IIS的MILP适配器；CP-SAT核心不是IIS，超时UNKNOWN。与M08相交后的安全硬边界没有松弛变量，烹饪自由文本不能篡改受保护清单。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 10 Pack 6 M16循证知识 图谱与隔离检索

Owner：M16。前置：Pack 5独立放行及本包相关Owner决策明确。

权威输入：KB、SAFE，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P06-01 | 受控知识发布与六图契约 |
| P06-02 | HNSW 词法和有界CTE |
| P06-03 | 十步超纲隔离与发布撤回 |

拟新增/修改路径：backend/src/nutrition_agent/m16/；backend/tests/knowledge/；migrations/versions/<new_knowledge_revision>.py。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：通用图不含患者诊断；不自发发布外搜内容；不新建向量库或图数据库。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | 六图节点边/证据版本/人群；十步Out-of-KB与来源白名单；患者假设仍M04。 |
| L1 PG16 | 真实pgvector HNSW+pg_search版本/维度/中文配置；CTE深度/行数/超时；隔离表不入正式索引。 |
| L2 E2E | 高风险直接HOLD；外搜注入不执行；新材料PENDING_EXPERT_CURATION；撤回知识停止新检索并扫描依赖。 |

当前M08三个新通路安全绑定尚未发布时保持WAIT_RULE，不在M16补阈值。正式索引与隔离区权限分开；发布/撤回并发与中英文检索质量须真实扩展验证。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 11 Pack 7 M04路由 PEV及DEV05 Worker SSE

Owner：M04 M00。前置：Pack 6独立放行及本包相关Owner决策明确。

权威输入：ORCH、DEV05、AUTH，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P07-01 | 三级Router PEV和工具预算 |
| P07-02 | DEV05租约 fence与恢复 |
| P07-03 | SSE进度 重连与故障联调 |

拟新增/修改路径：backend/src/nutrition_agent/m04/；backend/src/nutrition_agent/m00/worker/；backend/src/nutrition_agent/ports/tools.py；backend/tests/runtime/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：M00不持业务checkpoint内容；不新建第三主Agent；M05工具只通过认证Port，不在本包扩展支付厨房SDK。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | L1/L2/L3和PEV合法边；6步/节点3调用/1修正/连续3轮追问；恢复不清预算。 |
| L1 PG16 | CAS预占、同参去重、两个Worker fencing/独立心跳/DB时钟、等待释放、SSE重连授权与序号。 |
| L2 E2E | 故障重启/旧Worker提交/撤权/UNKNOWN对账；DEV05 40项矩阵映射，SSE不重做业务或泄漏PHI。 |

业务工作与工具Port先冻结；DEV05只持租约/fence和checkpoint指针。M04持checkpoint内容与运行预算。SSE流断开不等于任务取消，Last Event ID恢复先授权再发许可字段。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 12 Pack 8 M03投影 M11计划与M17双侧审核

Owner：M03 M11 M17。前置：Pack 7独立放行及本包相关Owner决策明确。

权威输入：PROFILE、PLAN、CALC、SAFE，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P08-01 | M03可重建投影和纵向趋势 |
| P08-02 | M11目标及正式计划版本 |
| P08-03 | M17独立技术和专业审核工作台 |
| P08-04 | C端确认 原子激活与K1守卫 |

拟新增/修改路径：backend/src/nutrition_agent/m03/；backend/src/nutrition_agent/m11/；backend/src/nutrition_agent/m17/review/；frontend/<existing_app>/review/；backend/tests/plan_review/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：M03只读投影；工作项关闭/付款不激活；修改后批准不复用旧版；前端实际根由Pack0识别，不能猜为已存在。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | Owner字段映射、八域段、PlanVersion内容/依赖快照、技术/工作项/专业决定分离；合成正向激活适配提案独立评审。 |
| L1 PG16 | CAS状态/同事务激活回执；当前epoch/资质/事实/M08/签核/确认全绑定；专业改动创建新版并重验。 |
| L2 E2E | B端资质及分派、C端监护确认、同版激活；K1独立BOM/权益/质量/HOLD；外部商业与厨房仍Mock。 |

G-EVAL-03正向合成激活适配器仍待设计批准，不得通过更改生产production_usable检查解决。未完成时Pack9正向非空门禁BLOCKED。外部支付、权益与厨房以明确Mock接口测试，不扩大为完整M15实现。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 13 Pack 9 M17四角色独立仿真与30天回归

Owner：M17 EVAL。前置：Pack 8独立放行及本包相关Owner决策明确。

权威输入：EVAL、PLAN、BASE，按第2章的精确文档版本与SingleSource读取。上游未实现接口只允许显式契约Stub；Stub PASS不放行真实集成。

| 原子任务 | 独立提交目标 |
| --- | --- |
| P09-01 | 双区四角色与泄漏负向门禁 |
| P09-02 | 患者 报告与双时钟模拟器 |
| P09-03 | PG16独立断言与证据签名 |
| P09-04 | 10人30天 全量回归发布门 |

拟新增/修改路径：eval_harness/controller/；eval_harness/truth_private/；eval_harness/patient_actor/；eval_harness/report_device/；eval_harness/judge/；eval_harness/deployment/；backend/tests/e2e/。Pack0确认真实包名/前端根后记录映射；旧migration只追加revision，不能原地改写。

禁止触碰：业务进程无真值/判分库/裁判密钥；业务不可改判据；不得用聊天自评、平均分或零分母PASS替代硬断言。

| 分层验收 | 包级退出要求 |
| --- | --- |
| L0 静态 | 部署访问矩阵、脱敏投影、42 F01/16 M04/10 VU追溯、种子及manifest；独立oracle不导入业务计算器。 |
| L1 PG16 | 真实PG16双连接撤权竞态、直接SQL/契约断言、只读裁判访问与密钥隔离；容器/VM逃逸路径负向验证。 |
| L2 E2E | 300时间节点及全部P0变体、多seed固定回放；正向闭环非空，任何安全失败全局FAIL，缺映射/适配器BLOCKED。 |

先验收物理/运行隔离和oracle独立性，再执行链路。全部P0变体、三seed、正负对照与静默日均须留证；任何违规一次即FAIL，未运行或缺依赖BLOCKED，不以304项历史契约回归代替仿真。

本包当前执行状态NOT_RUN，放行HOLD。台账中的每一原子任务分别记录三层结果与证据；上一原子任务未放行时，后续只能进行不依赖其运行结果的候选设计。

<!-- PAGEBREAK -->

## 14 单包目录与正式编码指令模板

标准目录沿用V0.1：packages/<task_id>/00_README.md、01_TASK_PROMPT.md、02_SCOPE_AND_NON_GOALS.md；03_CONTRACTS放Schema/错误/事件，04_DATA放迁移与数据核对，05_STATE放状态边，06_SECURITY放权限/负向，07_TESTS放合成夹具和矩阵，08_EVIDENCE放日志/CI/hash，09_CHANGE_CONTROL放CR/ADR。不适用目录显式注明，不为填目录创造无关工作。

| 模板字段 | 交给Codex的精确内容 |
| --- | --- |
| 任务与输入 | 只执行Pxx-yy；读取指定文档章节及manifest hash；不得从较新文件名推断批准。 |
| 基线盘点 | 实际repo根、branch、HEAD、dirty状态、迁移heads、测试collect及Owner路径映射。 |
| 文件范围 | 本次允许新增/修改文件及禁止目录；变更公共字段、事件或Owner时先形成可审阅CR。 |
| 实现及边界 | 实现本任务唯一目标，不顺手重构；认证、规则、安全、数值、幂等不得交给LLM。 |
| 测试与证据 | 列出L0/L1/L2命令、预期拒绝和正向对照；无法执行明确NOT_RUN，不降级验收标准。 |
| 交付及下一步 | 报告diff、输入/输出hash、真实执行日志、阻断项、回滚影响和下一原子任务。 |

Stub依赖清单：M02-R报告提案、M05工具代理、M10原始记录、M15A权益/支付、M15B厨房以及部分身份发行方接口必须明确标Mock或实适配。E2E报告逐链路列真实与Mock边界；本轮10包完成也不自动表示所有20个逻辑模块、生产支付厨房或八领域T1都已上线。

回滚不得恢复已撤权Consent、已撤回事实/规则或旧批准。数据迁移的回填、兼容切换、授权高水位和不可逆说明独立审查；隔离候选fm_v14的CREATE语句不能直接对现存工作库执行。

<!-- PAGEBREAK -->

## 15 台账使用与当前未决事项

11号Excel保持“阶段路线、模块开发包、单任务DoD”的原工作用途，新增逐原子任务的三层验收和用例映射。黄色输入区登记状态、run/commit、命令退出码、日志hash与独立验收标记；公式只汇总有完整证据的PASS。任一层未执行、失败或缺证据，任务及Pack保持HOLD。手工输入PASS不等于真实验收；工件与签名仍需独立验真。

| 门禁 | 当前状态与完成条件 |
| --- | --- |
| G-EVAL-01 | 实际代码仓库/前端根/迁移头尚未核验；OPEN_NOT_APPROVED |
| G-EVAL-02 | 裁判专用只读RLS观察授权与不可变结果存储需Owner批准；OPEN_NOT_APPROVED |
| G-EVAL-03 | 合成M08 production_usable=false与生产T1激活守卫不兼容；专用合成激活适配器需审查，不能改标APPROVED；OPEN_NOT_APPROVED |
| G-EVAL-04 | F01旧状态/PersonStateSnapshot/付款门禁与V1.4显式映射需审查；OPEN_NOT_APPROVED |
| G-EVAL-05 | 部署隔离、模型数据留存及沙箱医学oracle需独立签核；OPEN_NOT_APPROVED |

CR-032/033、医学来源/TTL/DSSI/UL、人员资质和法域、DEV04锁/事件决策、DEV05 checkpoint与租约参数等保持原未批状态。台账不代填批准人、日期或签名；当前实际可执行下一项是Pack0只读识别及可丢弃PG16环境验收，不直接开始全平台编码。

本轮检查限文档、32任务依赖图、25断言组、42 F01及16 M04/10 VU映射、300节点完整性、工作簿公式/排版和文件hash。真实PG16、CI、VM隔离、业务仿真、OCR和真实求解后端仍NOT_RUN。全套SHA256清单与原件保护核验共同构成本次交付证据；不得以清单存在推断模块运行验收。


<!-- PAGEBREAK -->

## 16 A02领域能力、Evidence Intelligence与M05 MCP补充任务

本节是V0.2 Codex开发手册的增量任务约束，与01总控、A02补充规格、M04 V1.2、M16 V1.0、M05 MCP规格及M17补充测试联合使用。原Pack0至Pack9及既有任务ID不被删除或重新编号；新增任务须同步进入11号台账后才能排期执行。

### 16.1 新增权威输入

| 输入ID | 候选规格 |
|---|---|
| A02-CAP | 03_模块方案/M04_动态决策与领域能力/04_A02动态领域能力与共享循证能力架构补充规格_V0.2.md |
| M05-TOOL | 03_模块方案/M05_工具治理与MCP接入/01_M05统一工具治理与MCP接入工程规格_V0.1.md |
| ORCH-ADD | 本目录03_M04...V1.2候选版.md第15节 |
| KB-ADD | 本目录05_M16...V1.0候选版.md第15节 |
| EVAL-ADD | 本目录09_M17...V1.0候选版.md第13节 |

### 16.2 新增原子任务建议

| 任务ID | 内容 | Owner/依赖 | 退出要求 |
|---|---|---|---|
| A02-01 | 既有八领域与分析能力分层映射 | A02/M04/M16 | 八个既有domain_id不变；分析能力不进入Domain Registry |
| A02-02 | Evidence Intelligence与EvidenceBrief兼容映射 | M16/M05/M17 | ClaimSpec、研究设计评价、反证、适用性和发布边界明确 |
| A02-03 | 证据/事实/行动/安全/专业冲突路由 | M02/M04/M08/M16/M17 | 每类冲突归唯一Owner；无统一投票仲裁 |
| A02-04 | M04 PEV动态能力调用接口 | M04/M05 | 版本、ScopeGrant、授权、预算、幂等、回执和恢复完整 |
| A02-05 | A02能力路由与循证合成回归 | M17 | 新增场景有独立断言和证据记录 |
| M05-TOOL-01 | 内部Native Tool及现有Port盘点 | M05/M00/M04 | 只读盘点，不改业务行为 |
| M05-TOOL-02 | Tool Registry/Descriptor/Receipt契约 | M05/M01/M04 | 完成SingleSource CR和Owner映射 |
| M05-TOOL-03 | Tool Policy Engine与统一执行网关 | M05/M01/M04/M08 | 授权、数据最小化、预算、超时、幂等、审计 |
| M05-MCP-01 | MCP Server注册与生命周期 | M05/安全隐私 | Server身份、协议、认证、许可、地域和审批状态 |
| M05-MCP-02 | MCP 2026-07-28 Protocol Adapter | M05 | server/discover、tools/list、tools/call、版本兼容和缓存测试 |
| M05-MCP-03 | OAuth/出站网络/SSRF安全 | M01/M05/安全隐私 | audience、issuer、DNS、重定向、私网和密钥安全 |
| M05-MCP-04 | Result Sanitizer与副作用对账 | M00/M04/M05 | 注入隔离、Schema校验、UNKNOWN状态和恢复 |
| M05-MCP-05 | 公开医学只读服务Mock联调 | M05/M16 | 不发送患者数据，不直接入正式知识 |
| M05-MCP-06 | MCP安全对抗与独立验收 | M17 | 30项MCP合成测试全部有结果 |

### 16.3 开发顺序约束

1. 先完成A02-01至A02-03的契约和Owner审查，不先创建多个专家Agent。
2. 先完成M05-TOOL-01至03的Native Tool盘点、统一注册与执行治理，再实现MCP Adapter。
3. M05基础Tool Gateway是M04运行时完整集成的前置；但MCP远端接入是可选增强，不是核心Agent启动的硬依赖。
4. M16先使用现有内部检索和已批准外部源白名单；未完成MCP时可继续使用受控API Adapter，不得为了MCP阻塞知识库内部能力。
5. 先用Mock MCP Server、合成数据和隔离网络完成测试；未经安全/隐私/专业批准，不连接生产患者数据。
6. A02/MCP相关新增任务须更新11号Excel台账及Manifest；未更新前不得声称已纳入原32任务。
7. 不得为了加入MCP修改M02/M08/M09/M11/M16等内部Owner接口；任何公共Schema、事件、RLS、权限枚举变化必须先走CR并同步SingleSource。

### 16.4 新增验收硬门禁

- 不增加第三个主Agent。
- 既有八个domain_id保持不变。
- Evidence Intelligence不是独立临床决策Agent。
- Evidence Tier、GRADE、适用性、假设可信度和安全状态分离。
- 反证未完成时不能声称无反证。
- 冲突按M02/M04/M08/M16/M17/M01权威归属处理。
- A02不能直连MCP Server。
- 未注册或未批准的MCP Server/Tool不可执行。
- 工具结果不得覆盖M08，不得直接写M02/M16正式知识/M11正式计划。
- MCP未知副作用不得盲目重试；M04预算和M00幂等身份不得重置。
- 新增测试初始NOT_RUN；安全关键失败阻断发布。


<!-- PAGEBREAK -->

## 17 A02/M05跨文件审查后的正式候选任务映射

本节与《12_A02_M05跨文件一致性审查报告V0.1》及《13_A02_M05新增开发任务与11号台账V0.3映射V0.1》联合阅读。它们是本轮最新候选裁决；本节 supersede 第16.2节中尚未映射Pack的临时任务清单。原32个任务ID不得删除或重编号。

### 17.1 开发前必须完成的契约对齐

1. A02 DomainCapability的八个domain_id与M11 HealthDomain八个domain_code不是同一分类；执行P07-04前必须审阅A02第13节crosswalk。
2. ClaimSpec为任务级请求DTO，EvidenceBriefView为派生投影；当前SingleSource没有EvidenceClaim/EvidenceBrief正式模型。
3. M16沿用knowledge_release_ref/graph_release_ref；不得创建第二EvidenceRelease。
4. M04独占m04_tool_invocations；M05只返回ToolExecutionReceipt；完整回执Schema需CR。
5. M01 AUTH03独占AccessDecision；M05本地策略只能收窄权限。M01 AUTH04拥有撤权Barrier/PropagationRun/DeliveryReceipt。
6. M00 DEV06 AuditPort及DEV04 Outbox/Inbox复用现有Owner接口；DEV04 Consumer Handler禁止执行外部网络调用。
7. Domain/Analysis/MCP Registry首期采用版本化manifest，不新增数据库表；动态管理需求另走CR。
8. ClinicalTrials.gov当前不在M16候选来源白名单；未经M16 CR/Owner批准不得开放。

### 17.2 台账映射与任务依赖

新增任务统一以13号映射文件为准：P00-04、P06-04、P07-04、P07-05、P07-06、P09-05、P10-01至P10-04。Pack0/6/7/9/10任务数分别更新为4/4/6/5/4，总任务数从32变为42。

既有任务依赖候选调整：
- P07-01增加P07-04、P07-05前置；
- P07-02增加P07-06前置；
- P08-01仍依赖P07-03；
- P09-05依赖P09-04、P07-06、P06-04。

Pack10为可选MCP远端适配扩展，不是核心Agent首期运行的硬依赖。Pack7必须先完成Native Tool Port治理和M05执行网关。

### 17.3 11号工作簿版本门禁

当前11号XLSX V0.2仍是32任务、Pack0—9，尚未包含本轮新增任务。13号文件只是V0.3更新映射，不等于工作簿已经更新。Codex不得根据Markdown任务映射自行修改旧XLSX或把新增任务标记为已纳入。

在开始P07及之后新增A02/M05任务前，必须生成11号XLSX V0.3：
- 保留原32个任务ID、原有验收记录和公式语义；
- 加入10个新任务及依赖；
- 验收台账新增EV-097至EV-126，三层验收初始NOT_RUN；
- 用例映射和独立断言增加跨文件场景；
- Pack10标记为可选扩展；
- 更新manifest/hash并独立核验工作簿公式、数据验证和引用范围。

未生成并核验V0.3前，本轮新增任务保持SPEC_ONLY/HOLD，不得交给Codex执行。


M11DomainSection当前只有一个capability_contract_ref。DOM-MEDINFO与DOM-CARE均可能为MEDICAL_COLLABORATION提供候选内容，但未获M11 Owner批准的组合契约或多引用CR前，不得将两者动作直接合并。DOM-ENV若无正式计划字段，不得写入未定义JSON。此项必须在P07-04退出标准中验收。
