from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐'

docs={
'01_项目总控与唯一架构基线裁决清单_V1.4候选版':r'''# 项目总控与唯一架构基线裁决清单

V1.4候选版　2026年11月2日

本轮将核心自主运行V1.0.2、双侧架构V1.1.1和项目总控V1.3收敛成一个可追溯的候选集合。开发团队后续应从本清单选择规格与代码契约，避免从不同历史版本拼接字段。全部内容处于S1候选设计；原基线、CR状态和既有验收结果保持原样。

## 1 唯一候选集合与生效条件

本轮候选集合标识为ARCH-20261102-V1.4-CANDIDATE，机器契约版本为1.4.0-candidate.1。集合包括本清单、M02 V1.2工程规格、M04 V1.1工程规格、跨模块联动替换条款以及SingleSource目录。版本号只标识本轮候选，不是签核证据。

在平台架构、M01、M02、M04、M00、M17、安全隐私及适用专业Owner批准前，不存在本轮已获准用于生产的“唯一开发基线”。此时唯一的是候选引用入口，执行范围限定为隔离Schema、合成契约检查和文档审阅。批准后以不可变release manifest记录文件SHA256、审批引用及生效范围，才成为正式开发基线。

CR-FACT01-032和CR-M01-033继续为OPEN／NOT_APPROVED。本文采纳其对象与身份边界作为候选约束，不替代Owner审议，不自动关闭其未决项。

## 2 来源优先级与冲突处理

| 来源 | 本轮用途 | 冲突时的处理 |
| --- | --- | --- |
| 用户本轮六项修改要求 | 修订范围和新增约束 | 技术不可保证项明确改为待验证目标，医学参数保留待审批 |
| 核心V1.0.2 双侧V1.1.1 总控V1.3 | 直接修订底稿 | 保留原动作ID 门禁ID 和审核边界 |
| V1.3.1全人群强制审核基线 | 已采纳总体参考及T1门禁 | 不因来源归档而作废，也不伪造冻结签名 |
| CR032 V1.1 CR033 V1.0 | 对象权属与可信字段映射候选 | 开放问题列入批准清单，不默认已裁定 |
| M02 V1.1及HFG V0.1 M04跨领域V0.1 | 模块语义与原切片边界 | 用逐章节替换条款收敛，不拼接两套生命周期 |
| V1.4-P0 五流程候选与历史版本 | 差异和兼容输入 | 不因数字较大覆盖当前参考 |

编写约定要求覆盖营养、胃肠、睡眠、运动、压力、康复、医疗协作和生命阶段适配。本轮沿用八领域包设计，不能退回“只设计营养”。各领域何时能交付T1，由发布规则、专业审核和能力合同分别放行。

## 3 未见原件与状态登记

本仓库可完整核对的FACT01总体正文为V1.1。部分总控、CR和审查材料引用FACT01 V1.3及第三轮复审，但相应原件未出现在指定资料范围内。它们登记为SOURCE_UNAVAILABLE，不能依据摘要重建原文，也不能据此判断完整项目缺失。

本轮M02 V1.2是对可见V1.1与HFG V0.1的候选升级；它与未见V1.3的版本关系须另行核验。M03、M17既有独立细规若在其他工作区，下一步先引入核对，不由本轮宣称全部补齐。

存量文件中的历史PASS、SKIP及缺失CI证据不被本文重评。文档修订、Python契约检查、SQL静态检查、真实PG集成和业务运行验收分别记录。

## 4 权威对象与单写者

| 权威对象或读模型 | 唯一写入Owner | 本轮物理或引用形式 |
| --- | --- | --- |
| Account Subject Actor解析 Consent Policy | M01 AUTH01至03 | 身份引用及m01候选表；Actor与Account不默认同值 |
| HealthFact与不可变版本 | M02 FACT01 经HFG | m02_health_facts及m02_fact_heads |
| 提案写入决定 | M02 FACT02 | m02_hfg_decisions；不是AUTH03 AccessDecision |
| 冲突票据成员及裁决 | M02 FACT04 | FactConflictTicket对应既有Group／Member语义 |
| AI临床推理假设 | M04 | m04_clinical_hypotheses；不具有诊断效力 |
| 任务 DAG Checkpoint 预算 | M04 | m04_tasks及运行契约；M00只持租约与指针 |
| 正式GoalVersion及PlanVersion | M11 | 本轮只保存opaque refs，不建第二套计划表 |
| ReviewWorkItem及ProfessionalReviewDecision | M17 | 两个独立对象；本轮只引用，不代建审核库 |
| 受控知识切片与通路图 | M16 | 同库知识表与kg_nodes／kg_edges |
| PersonProfileProjection | 按来源字段归属生成读投影 | 可重建 无第二权威Owner 不直接PATCH源字段 |

FactSnapshot属于FACT05候选；PersonStateSnapshot仍有语义待决。SingleSource不为它们生成权威表。M04恢复上下文仅保存事实版本引用，不能复制全量健康事实或完整Prompt。M02-R与M10继续拥有原始报告及记录；HFG只接收其提案和来源引用。

## 5 身份和字段规范

跨模块API使用subject_ref、actor_ref、principal_ref等typed opaque refs。内部subject_person_id是M01 Registry解析后的数据库键；旧subject_id到新键的关系必须逐表核对，禁止全库替换或将UUID当成授权凭证。候选类型判别格式及Actor Registry仍须CR033签核。

人类路径要求已验证Principal、Account、Actor与有效Session。服务路径使用受信workload identity和service_ref，不伪造人类Session；代理执行保留on_behalf_of_actor_ref。PUBLIC T0使用独立Schema，不携个人主体字段，不读写健康事实。Payer、创建者、亲属关系或机构成员身份均不直接产生访问许可。

授权决策绑定资源真实Owner、purpose、action、fields、Consent、Policy、Eligibility及资源版本。TrustedContext只是已验证结果的表示；Pydantic校验不能认证签名或保证调用方诚实。客户端body中的身份字段不得进入可信上下文。

tenant_id表示数据权威命名空间，requesting_organization_ref表示请求机构，两者不是同一个概念。同一Subject授权给多家机构时不复制健康事实；各机构通过独立授权访问同一权威记录。跨机构使用前，由M01解析获准的数据tenant和资源主体，不直接信机构自报tenant。

## 6 PostgreSQL单一事务底座

V1采用PostgreSQL16作为唯一结构化权威持久化底座；PostgreSQL17是兼容候选，须通过相同测试后独立批准。模块化单体加独立Worker保持不变，不因模块数创建微服务或多库。

关系表承载M01授权、M02事实、M04任务；JSONB仅承载版本化Schema允许的扩展载荷，并以GIN索引辅助查询。个人报告原件继续采用受控私有对象存储或文件服务；其哈希、权限和来源引用在PG内管理。原始二进制、备份和受保护恢复控制记录不必全部塞进业务表。

M16同实例使用pgvector HNSW与pg_search词法检索实现混合召回，融合策略、中文分词、模型维度、扩展版本和知识发布过滤全部版本化。扩展未安装或版本未验证时为WAIT_EXTENSION，不能把ts_rank等同BM25，也不能静默改用独立向量库。

功能医学通路图先用kg_nodes、kg_edges、递归CTE和已发布文献证据，设置深度、行数和查询超时上限。图不是病人的诊断库；患者特定通路假设在M04。Apache AGE为后置能力，不进入首版必需迁移。

Redis若既有部署可作可丢弃会话缓存；它不能成为权限、任务、预算或事实权威。不为了满足“清Redis”条款新增Redis。缓存缺失时回到PG授权源；不能依赖缓存过期完成撤权。

## 7 事务 事件和恢复边界

同一本地事务提交事实版本、HFG回执、版本指针、审计和Outbox记录。候选DDL为事实插入附加同事务事件触发器；任何事件或审计写入失败应回滚事实插入。外部OCR、模型API、人工审核、邮件、支付和厨房动作不进入长数据库事务。

Worker在提交后读取Outbox，按至少一次投递处理。消费者以tenant_id、consumer、event_id去重，业务副作用另有稳定幂等键。同键异载荷必须报错；未知外部结果先查询回执，不能盲重发。数据库事务原子性不等于外部消息已经送达，更不等于跨外部系统exactly-once。

Outbox和审计日志可按时间分区。由于分区唯一约束需包含分区键，另设不分区事件身份注册表，以复合外键约束事件时间，避免同event_id跨分区重复；Inbox去重登记不随日志分区删除。去重保留期由重放窗口和政策批准，不随意编造天数。

## 8 RLS与撤权的真实保证

敏感主体表及分区启用ENABLE与FORCE RLS。应用角色不拥有表、不具有SUPERUSER或BYPASSRLS；M02与M04写入角色隔离。RLS将tenant、资源主体、当前Actor、purpose及有效Consent Scope相交；API仍执行字段级义务和最小披露，RLS不能替代完整AUTH03。

授权撤回在M01本地事务内更新REVOKED、递增consent_version和authorization_epoch、追加取消信号、审计及Outbox。授权源的阻断不依赖Worker或传播ACK到达。其他仍有效的Consent可经新上下文继续使用；主体epoch变化只迫使旧上下文重新评估，不表示所有Consent被删除。

PostgreSQL MVCC使已开始的查询或旧事务可能持有旧快照。撤权提交后的新语句按当前源判定；系统不能承诺追回已经发送的数据。出站网关必须在新的短READ COMMITTED事务中重验，并与撤权使用相同主体级串行化锁；锁后另起语句获取当前快照，禁止在旧REPEATABLE READ快照上重验。

“小于10ms”是候选p95测量目标，只统计数据库撤权提交至新授权查询拒绝的受控环境延迟；需另测P99、长查询、锁等待、连接池及外部取消延迟。当前没有实测，不作服务承诺。已经发起的外部请求可能不可取消，应记录状态和受托方处置。

## 9 确定性内核与LLM权限

| 工作 | 执行者 | 规则缺失或异常时 |
| --- | --- | --- |
| 急症红旗与五类特殊人群门禁 | M08已发布确定性规则与专业转交 | HOLD或紧急转交 不让LLM补阈值 |
| DSSI与DRIs UL核查 | M08证据和版本绑定的规则引擎 | WAIT_RULE或人工核对 |
| 热量 宏微量克重 单位和舍入 | M07 Decimal及NUMERIC计算 | 缺来源或单位则阻断依赖计算 |
| 多日食谱与约束配比 | M09数学求解器及M07独立复算 | 无解保留证明 不放宽硬约束 |
| 事件幂等 CAS状态边和预算 | M00 M04确定性代码 | 错误拒绝 不由模型自行续预算 |
| 主诉提取 非标名对齐候选 | 受控LLM加结构化输出校验 | 仅候选 需来源核验 |
| 已评分通路与文献解释 | 受控LLM 引用M16证据 | 不新增事实 不形成临床诊断 |
| 烹饪文字与沟通 | 受控LLM | 不改变数量 安全上限或计划版本 |

五类特殊人群为儿童青少年、孕产哺乳、复杂慢病、多重用药和严重肝肾功能异常，可重叠。人群资格、年龄边界、分级阈值和具体处置依赖专业发布规则，本文不填医学数值。LLM可发现疑似线索，但不能替代确定性分级或专业判断。

## 10 T1激活与双侧架构回写

无论L1、L2或L3，只要产生正式个性化T1行动，均须M17独立技术验证、匹配人群及领域的专业审核、用户或合法代表确认，并由M11在同一PlanVersion及最新授权和依赖版本下提交激活。L2替换食物若改变正式计划，必须新版本和重验，不能因“微调”自动发布。

ReviewWorkItem管理排队、接单、补充、暂停和关闭；ProfessionalReviewDecision管理版本化APPROVED、修改后批准、退回、拒绝或转介。工作项CLOSED不等于计划ACTIVE，技术PASS不等于专业批准。修改后批准涉及的新版本必须再次技术验证并绑定实际获批版本。

Plan ACTIVE不以付款或厨房容量为条件。个性化生产另查权益、K1预留、BOM、批次质量、有效期和无HOLD；支付成功不能开放健康资料或跳过审核。机构端RLS、资质、角色、分派、同意和最小字段白名单同时生效。

## 11 开发顺序与审批责任

先完成候选集合的Owner审议与字段交叉核验，再在真实代码仓库只读盘点旧表、迁移heads和Slice0兼容方案。现有DEV03代码及测试记录不重做；其真实PG16、迁移、Ruff、CI门禁仍按原手册补齐。随后推进DEV04事件、AUTH03／04、HFG事实、DEV05与M04运行切片，不能一次实现全平台。

SingleSource的fm_v14隔离Schema不映射现存生产表。正式迁移须选择旧表增量扩展或新版本兼容层，明确回填、核对、切换、回滚和授权高水位；禁止直接对现库执行本轮CREATE语句。回滚不能复活已撤权Consent或已撤回事实。

平台架构负责唯一集合；M01与安全隐私负责可信上下文、RLS和出站；M02与专业Owner负责来源、TTL、冲突和事实语义；M04／M00负责状态、预算和事务；M16负责知识扩展及图；M17负责独立评测与审核。本轮没有代填审批人、签名或批准时间。

## 12 验收分层与当前结论

| 验证层 | 本轮或后续证据 | 不能据此宣称 |
| --- | --- | --- |
| 文档与契约结构 | 源指纹 原章节映射 Python合成边界检查 | 代码模块实现或专业批准 |
| SQL静态检查 | 字段约束 RLS 角色和事件结构检查 | 已在PostgreSQL成功执行 |
| PG16隔离集成 | 新建合成库执行DDL 并发权限事务断言 | 既有业务迁移成功或生产安全 |
| 业务联调与独立审核 | 原测试ID追溯 E2E 故障恢复及Owner签核 | 仅靠文档就可上线 |

本轮候选仍为S1。真实PG、pgvector／pg_search组合、取消传播、跨机构字段隔离、长查询竞态、备份防复活、SSE和性能目标需要后续实测。检查明细与未执行项统一见同目录《验证记录与待审批事项.md》。

## 参考依据

来源S010 CR032第3至5节；S013 CR033第4至8节；S083 M02 V1.1第5至15节；S088双侧V1.1.1第8至10及18节；S090核心V1.0.2第7至12节；S097总体V1.3.1第15及21节。原路径和源指纹见全文读取清单。

[PostgreSQL16行级安全官方文档](https://www.postgresql.org/docs/16/ddl-rowsecurity.html)

[PostgreSQL16事务隔离官方文档](https://www.postgresql.org/docs/16/transaction-iso.html)

[PostgreSQL16分区约束官方文档](https://www.postgresql.org/docs/16/ddl-partitioning.html)

[pgvector官方项目说明](https://github.com/pgvector/pgvector)

[ParadeDB索引官方文档](https://www.paradedb.com/docs/reference/indexing/create-index)
''',
'02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版':r'''# M02健康事实双时态主库与假设物理分表工程规格

V1.2候选版　2026年11月2日

本规格以可见的FACT01 V1.1及HFG V0.1为基础，将事实治理原则转换为物理分表、时间字段、用途策略和可审阅DDL。事实记录、AI推理假设、来源核验、专业审核与当前用途许可继续分开。本文是候选工程设计，不是诊断规则、生产迁移或运行验收结果。

## 1 继承范围与边界

原FACT01 V1.1已规定稳定fact_id、追加HealthFactVersion、多来源证据、独立状态轴、用途时效和冲突关系。本轮保留这些语义，替换HFG V0.1第6章混合record_state和quality_state的旧枚举，不把过期、冲突、授权撤回和事实真假塞进单一status。

FACT01主事实与版本归M02；FACT02负责提案与写入决定；FACT04负责冲突更正治理。FactConflictTicket是既有ConflictGroup／Member的案件入口，不是新模块。FACT05快照切片未批准前只使用引用合同，不创建第二档案或未决PersonStateSnapshot表。

## 2 两类记录的物理边界

m02_health_facts每行是一版不可变事实，保存检测、设备观察、用户陈述、专家确认陈述或可复算的确定性派生值。用户自述只证明“用户如此陈述”，不能因进入事实表就成为客观检测或诊断。UNKNOWN、DECLINED、NOT_ASKED是采集语义，不创建“没有疾病或过敏”的假阴性。

m04_clinical_hypotheses保存AI提出的根因、通路失衡或解释候选，唯一写入Owner为M04。假设只引用精确fact_version_id、知识和规则版本；假设不写回事实、不被M03摘要转存为事实，也不能用DERIVED_VALUE类型绕过边界。DERIVED_VALUE仅限M07等确定性可复算结果，携算法和输入版本来源。

专业人员可独立提出一条新的专业陈述，并通过HFG审核记录其依据；这不是将原AI假设自动升级成事实。假设支持、否定或替代的历史均应保留，不因下一轮模型表达更坚定而提高来源等级。

## 3 稳定身份 版本和并发

fact_id绑定唯一主体、类型和一次可追溯观察事件。不同日期的测量一般创建不同fact_id；同一观察的更正或重新核验追加version_no。fact_version_id精确定位不可变正文，m02_fact_heads只是当前版本指针，不是第二事实值存储。

写入命令携expected_version。事务锁定该fact_id的head，要求version_no等于expected_version加1，成功追加后CAS推进head。并发更正最多一项成功，另一项STALE_VERSION；不使用最后写入者获胜。现存主体错误不能直接UPDATE subject_person_id，须独立归属纠错和审计。

## 4 核心字段合同

| 字段 | 语义 | 强制要求 |
| --- | --- | --- |
| tenant_id subject_person_id | 权威数据分区和内部主体键 | M01受控解析 不接受客户端凭值授权 |
| fact_id fact_version_id version_no | 逻辑事实 精确版本和版本序号 | 稳定身份与追加版本分离 |
| record_kind | FACT或HYPOTHESIS判别 | 两表各自固定值 禁止跨表转换 |
| fact_type metric_code | 类型与受控指标编码 | 注册表和payload_schema_ref版本化 |
| source_ref source_context_ref | 来源和采样方法上下文 | 可追溯报告字段 样本 设备或陈述窗口 |
| asserted_by recorded_by submitted_by | 陈述 录入 HFG提交者 | 使用各自ActorRef 不互相覆盖 |
| hfg_decision_ref | FACT02写入接受证据 | 与同tenant同主体ACCEPTED回执绑定 |
| raw_value raw_unit | 来源原值与原单位 | 保留原文 不猜单位或填零 |
| normalized_value normalized_unit | 确定性规范值 | Decimal／NUMERIC 有单位字典版本 |
| missing_reason | 缺值语义 | 缺值与真实0不同 非数值类型可用NOT_APPLICABLE |

保留10类FACT01类型：人体测量、生命体征、实验室结果、症状陈述、用药陈述、过敏陈述、健康史、偏好、生活方式观察和确定性派生值。偏好归属仍须与M03源字段裁决对齐，不在可变PersonProfile JSON里混写身份、事实和目标。

## 5 双时态与时效窗口

effective_time表示发生或采样时点，recorded_time表示数据库实际接收此版本的系统时间。日期级来源使用effective_date及DATE精度，effective_time为空；不得补造午夜作为采样时间。未知时点保持UNKNOWN。延迟上传不能被当成最近发生。

valid_from、valid_until表达指定TTL策略下的当前用途窗口；它们不能同时承担“临床有效时间”和“系统历史时间”的全部语义。system_valid_from等于该版本recorded_time，system_valid_until由下一修订版的recorded_time推导。因而可以同时回答“当时系统知道什么”和“观察实际发生在何时”。持续状态若有起止区间，另在对应类型payload中显式表示，不把TTL当作疾病真实持续时间。

时间区间采用左闭右开。查询时使用effective_at、known_at、purpose三个条件：先按known_at选当时可见版本，再按实际观察窗口读取，最后按请求时刻与用途计算时效。不能用当前head回答过去系统认知，也不能将旧快照的许可带到新请求。

## 6 TTL和半衰期策略

TTL按metric_code、purpose、source_tier、采样上下文和专业发布版本选择，不存在一组通用天数适用于全部医学情境。用户提出的单次血糖24h、血常规30d、有机酸或菌群90至180d、基因位点长期保留，已登记到policy_candidates.json；全部PROPOSED、enabled=false。

只有经专业批准且启用的策略才能生成当前决策窗口。策略未发布返回WAIT_RULE，日期精度不足无法确定边界则NEEDS_TIME_VERIFICATION；可以保留历史事实，不可参与依赖其新鲜度的个体化计算。基因位点原始测定可长期保留，但其解释、检测质量、适用证据和行动规则仍可能变化。

若专业和数据Owner批准半衰期排序策略，可计算ranking_weight等于source_weight乘2的负age／half_life次方。age取实际采样时间至查询时间，负age为UNKNOWN，half_life必须为正。此分数只表达检索或提醒排序，不能当成生理有效性、检测准确率、疾病概率或是否安全的判断。

TTL不删除旧记录，不将历史数据标为错误。按新策略复评时保留旧policy_ref及旧决策回执；不能重写当年的入库时间或原核验结论。过期触发依赖影响扫描，M11与M17决定计划是否暂停或重审。

## 7 四级来源与独立核验轴

| source_tier | 排序基础权重 | 可证明的范围 |
| --- | --- | --- |
| TIER_1_CLINICIAN_VERIFIED | 1.00 | 有匹配资质范围和版本绑定审核引用 |
| TIER_2_LAB_REPORT_VERIFIED | 0.95 | 来源真实性已核验 不等于报告指标绝对正确 |
| TIER_3_WEARABLE_DEVICE | 0.85 | 有设备来源 校准 方法和采样上下文 |
| TIER_4_USER_SELF_REPORTED | 0.60 | 保留用户陈述 不自动成为检测或诊断 |

上述权重是本轮建议的排序常量，不是经临床标定的概率。Tier1需要professional_review_ref；Tier2需要SOURCE_AUTHENTICITY_CHECKED，OCR提取和用户确认均不满足这个条件。四级之外无法归类的候选先留在提案区待核验，不发明第五级或强制伪归类。

source_origin、ingestion_method、extraction_state、user_confirmation_state、source_check_state、data_quality、professional_review_ref继续独立。确定性派生值需追溯全部输入，其来源权重继承规则另由Owner批准，不能自动提升到Tier1。

## 8 更正 替代和变化率

同一事实的确认更正采用新版本、SUPERSEDES关系和追加生命周期事件，原值与旧正文不UPDATE。SUPERSEDED是旧版本在当前用途中的投影，不是把整个逻辑事实或所有历史测量作废。

“同源新报告替代旧报告”只适用于发布规则确认同主体、同指标、同采样或明确可比上下文、相同版本语义及确切替代关系。新采样的报告通常构成新观察；它可成为最新值选择器的候选，但不能覆盖旧历史。迟到的旧样本报告不因recorded_time较晚抢占最新生理值。

变化率仅在单位可确定性换算、时间和方法可比、前值非零时计算为新值减旧值再除以前值绝对值。前值为0、不可比或缺值时返回NULL与原因码；趋势不证明治疗因果，不能由LLM算术填补。变化阈值和临床解释依赖M08已发布规则。

## 9 跨源冲突票据与状态机

可比范围内的跨源矛盾同时保留。用户说“我感觉正常”与某项检测异常不一定属于同一事实项目，不能机械判冲突；应区分主观感受和检测值，必要时创建解释核对任务。确属同一属性、时间和上下文的矛盾才进入FactConflictTicket。

票据状态为OPEN、UNDER_REVIEW、RESOLVED或REOPENED，成员引用不可变事实版本。对外当前用途投影可为CONFLICT_PENDING。FACT04记录比较策略、成员、依据和专业裁决，不使用权重最高、最新时间或模型多数票自动胜出。

未解决票据的成员不得进入依赖这些值的自动个体化计算；通用教育和不依赖冲突值的动作可继续。解决后记录resolution_ref、裁决者、适用范围和时间，不删除其他成员。新证据使争议重开时重新阻断依赖图，不篡改旧审核。

## 10 HFG写入与幂等回执

接收提案后依次完成：可信主体与用途检查、来源及采样定位、Schema和类型校验、单位及时间核验、来源分轴、重复和冲突判定、当前Consent及版本重验。结果为ACCEPTED、NEEDS_VERIFICATION、CONFLICT或REJECTED。重复成功返回原decision_ref及fact_version_ref，不生成第二事实或第二成功事件。

幂等键按tenant、主体及命令边界限定。相同键同request_hash返回原回执；相同键异hash拒绝并审计。批量提案明确逐项结果和批次原子策略，不让一个合格字段掩盖同批未知单位或错误主体。并发、部分失败和重放必须独立测试。

接受路径在同一本地事务完成：决定记录、fact head锁、事实版本、生命周期事件、CAS指针、M00审计和Outbox。事件触发器失败则全部回滚。来源核验、OCR、LLM、人工判断在事务外完成，以不可变回执引用进入提交点。

## 11 读取契约与RLS

读取接口要求subject_ref、purpose、fact_type范围、时间窗、版本选择及字段白名单，由AUTH03和M02资源Owner共同解析。事实不存在与无权限的外部响应泛化；内部安全原因通过受限审计记录。跨模块不暴露内部主键作为授权票据。

历史读取、最新状态与当前决策资格是三个不同接口。decision_eligible读取必须同时满足当前授权、有效发布策略、当前版本、无撤回、无未决冲突和适用来源要求；FRESH本身不等于已核验或可用于任何医学动作。M08与M17仍检查动作特定的资料和证据条件。

所有敏感表和关系边具有tenant及subject范围。M04只有假设表的写入权，不能INSERT／UPDATE／DELETE事实；M02事实写入不因此拥有M11正式计划或M17审核决定权。字段最小披露在AUTH03 Port落实，RLS只负责行可见性，不自动实现列脱敏。

## 12 撤权 删除和快照

Consent撤回后当前授权源即时拒绝后续使用，旧事实仍按合法留存规则保存但不可继续处理。事实撤回、授权撤回、报告更正与依法删除分别使用原因码，不执行一概EraseAll。

FACT05候选快照只列版本引用、purpose、policy及consent版本、创建和到期时间以及hash，每次访问和恢复重新授权。快照不复制完整HealthFact，不因曾经ALLOW而永久可读。旧备份恢复必须核验独立受保护墓碑或高水位，未完成readiness阻断。

## 13 候选DDL及正式迁移策略

完整候选DDL以SingleSource/core_contracts.sql为唯一文本源，包含M02事实、HFG回执、冲突票据、M04假设、RLS、授权屏障和事件结构。附带02_M02健康事实双时态与假设分表_DDL.sql仅为同源引用入口，不能维护第二份DDL正文。

DDL自带新建合成数据库名称和显式开关保护，只创建fm_v14隔离Schema。既有m01_consents、m01_subject_grants、Slice0以及迁移heads必须另行只读盘点；本轮不覆盖、不重命名旧表、不回填生产数据。正式迁移采用经批准的适配、回填核对及版本切换方案。

## 14 API和事件兼容映射

| 原语义 | 本轮规范 | 兼容要求 |
| --- | --- | --- |
| observed_at sample_collected_at | effective_time及来源时间字段 | 仅有日期时保留精度 不按上传时点改写 |
| received_at processed_at | 继续保留来源链 | recorded_time不是两者的字符串别名 |
| valid_to | 经批准映射valid_until | 先确认原字段表示事实区间还是用途TTL |
| health_fact及health_fact_version | fact head及m02_health_facts不可变版本 | 按旧Schema盘点 不默认可直接改名 |
| FactConflictGroup Member | Ticket入口加Member和Decision | 保持FACT04 Owner与原冲突ID追溯 |
| actor_id | 三类Actor provenance及可信执行上下文 | 逐表举证 未决行legacy_unresolved |

M00 Event Envelope沿用event_id、event_type、整数schema_version、producer、aggregate_type、aggregate_id、aggregate_version、sequence_no、occurred_at、trace_id及可选correlation／causation。tenant为投递分区内部元数据，不能偷偷成为未批准Envelope字段。业务payload只放受控opaque refs和原因码，不携报告数值、姓名或Token。

## 15 验收场景与退出条件

M02-UPG-001验证M04角色写事实被拒；002验证假设判别不能进入事实；003验证DATE不会补午夜；004验证迟到报告不覆盖新采样；005验证同版本并发CAS；006验证同键异载荷；007验证未审批TTL返回WAIT_RULE；008验证TTL边界和未来时点；009验证Tier2不能由OCR升级；010验证冲突成员全部保留且不可计算；011验证旧版本和双时态回查；012验证事务失败无部分事实或Outbox；013验证撤权后旧快照拒绝；014验证跨tenant和跨主体关系边拒绝；015验证原测试ID仍可追溯。

以上为测试设计。Python合同检查的实际运行结果另记；PG16权限、触发器、并发和迁移未运行时必须为NOT_RUN。退出条件包括Owner审议、发布策略、PG16集成证据、独立复核与无开放P0，不能只凭DDL文件存在而宣称模块完成。

## 参考依据

来源S083第5至15章和S084第5至12章；S010第3至5章；S013第4至8章。来源原件路径及SHA256见全文清单，逐章节改写关系见缺陷定位表。

[PostgreSQL16带时区时间类型](https://www.postgresql.org/docs/16/datatype-datetime.html)

[PostgreSQL16安全调用者视图](https://www.postgresql.org/docs/16/sql-createview.html)
''',
'03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.1候选版':r'''# M04复杂度三级路由与核心自主运行PEV架构设计

V1.1候选版　2026年11月2日

本规格在已有双核Agent与持久化M04运行时上增加复杂度路由、显式Planner Executor Verifier状态图、追问预算和确定性失败控制。目标是减少无必要的重规划和模型调用，同时保留身份、安全、证据和专业审核硬门禁。全部为候选设计，性能和真实Worker集成尚待实测。

## 1 继承关系和不变职责

直接底稿为核心自主运行V1.0.2，联动M04跨领域V0.1、原双核运行时V0.1与F01 V0.5／V0.6。保留A01前台交互核、A02后台推理核及M04确定性Orchestrator，不新建第三个主Agent、部署服务或第二套健康计划状态机。

M04拥有GoalContract、AgentTask、TaskPlanVersion、DAG、ActionDecision、ExecutionAttempt、Checkpoint及假设。M11拥有正式GoalVersion与HealthPlanVersion；M17拥有技术验证和专业审核。TaskPlanVersion名称不能与正式PlanVersion混用。

## 2 请求入口和信任边界

入口先分PUBLIC T0、已授权事实或状态读取、个体化T1及系统恢复事件。身份、主体、用途和资源Owner由M01及资源Port解析；模型只提出意图候选。未验证文本不得设定Actor、Consent版本、规则发布、工具白名单或预算。

红旗和撤权先于复杂度分类；低复杂度不是低风险的同义词。复杂度、DataReadiness、RiskTier、Urgency、TaskState、PlanState、KnowledgeState各自独立。关键风险无法判定时HOLD，不默认CLEAR。

## 3 复杂度三级路由

| 层级 | 典型触发 | 路径与输出 | 不能绕过的条件 |
| --- | --- | --- | --- |
| L1 | 日常打卡状态 通用教育 已授权状态查询 | Fast Path轻量交互加确定性读写Port | 打卡若产生事实仍经HFG 不由LLM直接写库 |
| L2 | 单维度替换 轻微依从性偏差 | Fast Path加确定性局部重算和影响检查 | 正式T1变更仍新版本 验证 专业审核及确认 |
| L3 | 新报告 多系统解释 首次或周期计划 异常事件 | DEV05 Worker加SSE 加持久化PEV | 新报告仍先M02-R及HFG 急症不等待规划 |

疑似急症或严重不良反应先执行M08已批准规则、停止受影响行动并转交相应专业处置。只有完成安全分流后，非紧急事件分析才可进入L3。规则服务不可用时WAIT_RULE／HOLD；不能让模型临时编阈值。

Router的输入包括intent、personalization_mode、当前授权、规则可用性、依赖冲突、特殊人群标记及版本引用。未知或多重候选默认升L3或人工，不通过模型概率降低风险级别。L1至L3的选择及理由需落审计，不能由Prompt覆盖。

MDAgents仅提供按复杂度调整协作结构的研究启发；本项目采用现有双核内部受控工作方式，不据论文宣称诊断有效或上线性能。模型间讨论不能替代确定性Verifier或专业签核。

## 4 PEV显式状态图

主路径为RECEIVED至GUARDED至ROUTED至PLANNING或EXECUTING至VERIFYING。通过后根据交付类型进入SUCCEEDED、WAIT_PROFESSIONAL或WAIT_CONFIRMATION。T1在M11完成其独立激活守卫之前，只能显示草案或等待，不把M04节点完成当作正式计划获批。

| 状态分支 | 合法后继 | 持久化和恢复要求 |
| --- | --- | --- |
| PLANNING | EXECUTING WAIT_USER WAIT_RULE HITL CANCELLED | 保存DAG版本 输入引用和预算 |
| EXECUTING | VERIFYING WAIT_EXTERNAL HITL CANCELLED | 保存Attempt 工具幂等键及回执 |
| VERIFYING | REPAIRING 等待审核 等待确认 SUCCEEDED HITL CANCELLED | 保存独立断言 错误路径和验证版本 |
| REPAIRING | EXECUTING HITL CANCELLED | 最多一次语义修正 消耗原预算 |
| 各WAIT状态 | GUARDED HITL CANCELLED | 恢复必须重验 不直跳执行 |
| SAFETY_HOLD | HITL CANCELLED | 解除必须有权威依据 不因超时自动解除 |
| SUCCEEDED DENIED CANCELLED | 无自动后继 | 新任务或独立恢复命令保留旧终态 |

core_schemas.py中的PEV_EDGES为可静态检查的候选状态边表。仅状态边合法仍不足以执行动作：转换前还须检查Owner、expected_version、当前授权、依赖、预算、租约和实际回执。SQL枚举不是完整状态机实现，后续业务切片应以同一边表生成断言。

## 5 Planner Executor Verifier权限

Planner仅从注册A01至A17和已发布DomainCapabilityContract提出候选，包含WAIT、DEGRADE、HANDOFF和STOP。不发明工具、不扩大scope、不把纯聊天摘要当GoalContract，不产生正式事实、资金动作或计划激活。

Executor通过M05和领域Owner提交一个有界原子动作。输入输出Schema、前置状态、副作用类型、幂等键、超时、完成证据和回执查询均已登记。禁止任意SQL、Shell、URL和未经注册的网络工具。外部调用不在长数据库事务内等待。

Verifier由独立确定性组件执行Schema、输入版本、来源、M08医疗安全规则、M07算术复算、M09求解器硬约束和目标完成证据断言。规则库、专业资质或求解器不存在时返回UNKNOWN／WAIT_RULE，不以模型意见补齐。专业适用性仍归M17人工审核，不能声称确定性校验覆盖所有临床判断。

## 6 有界修正和错误分类

结构或语义错误如果可修复，Verifier返回error_code、JSON path、期望约束、实际结果和断言版本。Planner可据此生成一次修正，保持同一目标和权限，重新执行及验证；第二次仍失败立即HITL。禁止无外部反馈的自由Self Reflection循环。

AUTH_DENIED、CONSENT_REVOKED、安全红旗、规则缺失、依赖冲突和超出专业范围不能作为“再想一次”的可修复语义错误。技术瞬断仅在确认无副作用或稳定幂等回执可重放时受控重试；外部状态UNKNOWN进入WAIT_EXTERNAL查询状态，不能重新购买、生产或发消息。

一次语义修正与技术传输重试分别计数，但共同消耗任务步数、工具调用、Token、时间和成本预算。重启Worker、变更模型或切换Agent不能重置预算或获得新业务幂等键。

## 7 EVOI槽位排序与三轮追问

先把缺失信息分为安全硬阻断、决策关键和可选偏好。安全必需槽位没有可靠答案时阻断依赖动作，不能为了减少追问而忽略。其余候选槽位按预期行动改变收益、错误避免价值、答案可获得性、用户负担和隐私成本排序；未校准时使用确定性序位而不伪造信息增益概率。

每次只提出一个主要自然语言问题，并说明用途；已确认字段不重复问，UNKNOWN、DECLINED和NO_RESPONSE分开保存。连续自然语言追问最多3轮。结构化微卡片提供有限选项、未知、拒答和稍后补充，不得以连续卡片或自动新建turn变相无限追问。

到达上限后保存槽位缺口和原因，允许通用教育、继续原已批准计划中不受影响部分或转人工；没有必要输入不生成依赖它的个体化计划。新turn只由新的可信用户输入或明确登记的系统事件触发，不由模型为续预算自行创建。

AMIE支持主动信息采集这一研究方向，但本轮EVOI计算、三轮上限和卡片交互是本项目候选设计，不是论文验证过的产品效果或医疗准确率承诺。

## 8 持久化预算与工具去重

硬上限为max_steps_per_turn等于6、max_tool_calls_per_node等于3、max_semantic_repairs等于1、max_natural_language_question_rounds等于3。允许更低配额，不允许模型或客户端提高。每次执行先在PG短事务内CAS预占预算与调用槽位，再发起工具；失败和取消保留已用额度。

去重键包括tenant、主体、任务、turn、tool_name、tool_version及canonical_args哈希。canonical_args先按工具Schema校验，再用已版本化的排序键JSON规范化；权威小数以精确十进制字符串表示，拒绝NaN和不确定浮点。相同参数的重试复用已登记调用与业务幂等键；任务内有意重复动作须独立业务许可和动作身份，不凭改trace_id绕过。

同一节点用call_number的一至三唯一槽位防并发超调用；同turn已用步数与修正次数写Checkpoint。去重哈希只用于调用身份，不是授权证明，也不在日志保存完整参数或健康值。跨语言实现需通过同一规范化黄金样例。

## 9 Fast Path性能与Slow Path进度

L1总Input Tokens上限3000，计入系统指令、工具Schema、历史、检索和用户输入，不能只数本轮文字。安全必需上下文放不下时降级为确定性状态展示、要求缩小范围或升异步路径，不裁掉安全条件凑Token。

TTFT小于1.2秒为候选p95目标。测量起点为服务端收到完整请求，分别记录预检、排队、模型首字和网络输出，不能把提前发送“正在处理”当成模型首字。模型、硬件、网络、并发、缓存命中、Token分布和P99需同时报告；当前未实测。

L3由DEV05领取有界工作单元，fencing_token和lease_token防旧Worker继续提交。SSE只显示许可的阶段、task_version、event_sequence和进度说明，不暴露PHI、完整Prompt或思维链；Last Event ID重连先授权再补发，断流不重复执行任务。用户关闭页面不等于任务取消。

## 10 安全铁律与专业审核

LLM不能执行红旗最终筛查、五类特殊人群分级放行、DSSI、DRIs UL、营养数值、配比求解、幂等或资金状态判断。这些工作由已发布规则、计算器、求解器或相应专业人员完成；规则不覆盖时转交，不让模型凭记忆补值。

LLM可在权限范围内做主诉提取、非标准名称对齐候选、已确定通路评分及GraphRAG证据的解释、烹饪步骤组织和共情沟通。报告数字和剂量即便由模型抽取也必须回源核验，不能经解释文本进入事实权威。

所有正式T1，无论复杂度和付费状态，都必须绑定同一不可变PlanVersion的独立验证、专业决定与用户确认。药师、医师、营养等审核范围需分别匹配，不由单一通用审核角色包办。COI、资质、scope或输入版本改变时重新判断，旧批准不自动继承。

## 11 取消 恢复和副作用竞态

Worker在claim、resume、每次工具调用前、事实或计划提交前及最终出站前核对当前authorization_epoch与Consent。M01事务取消信号先形成可靠PG记录，Worker合作取消和缓存清理通过事件推进；即使取消消息延迟，新的授权查询仍拒绝。

停止不等于已撤回外部副作用。模型API已收到的Prompt、已发送通知、已交付厨房或支付动作必须分别对账。外部请求超时不能假定NOT_EXECUTED；未来动作被阻断，历史不可回收结果如实记录。

恢复依次读取最后完整Checkpoint、当前授权和身份、事实及规则知识版本、未完成工具回执、剩余预算与租约，然后由M04决定保留或失效哪些DAG节点。发生正式计划内容变化由M11创建新版本并重新走M17及用户确认。

## 12 验收和原编号追溯

保留A01至A17、M04-GATE-01至09、CORE-SIM、M04原验收、F01九节点47动作和各原测试ID，不以本轮编号覆盖。42与48等历史数量冲突须按原JSON和Manifest逐ID核对，不用固定总数判PASS。

新增M04-UPG-001验证急症优先路由；002验证PUBLIC不可读取主体；003验证L2不绕过T1；004验证未发布规则阻断；005验证非法PEV边；006验证第二次语义修正转人工；007验证UNKNOWN副作用不重发；008验证第七步被拒；009验证第四次节点调用被拒；010验证重启预算不归零；011验证并发同参只提交一次；012验证追问第四轮被拒；013验证SSE重连不重复任务；014验证撤权与出站竞态；015验证同版本审核与确认；016验证3000Token和TTFT测量。

上述为验收设计；合同函数检查与真实Worker、SSE、PG并发、模型调用和专业审核分层记录。后者没有实际运行证据时全部保持NOT_RUN，不因论文、文档或单元检查而标记完成。

## 研究和技术依据

来源S090第3至12章及附录，S086第7至18章，S068 DEV05，S110 F01第4及6至8章，S112 F01映射审查。具体路径、指纹与定位见本轮总表。

[MDAgents原始研究](https://arxiv.org/abs/2404.15155)

[AMIE原始研究](https://www.nature.com/articles/s41586-025-08866-7)
'''
}
for name,text in docs.items():
    (OUT/(name+'.md')).write_text(text.strip()+'\n',encoding='utf-8')
print(json.dumps({'specifications':list(docs),'characters':{k:len(v) for k,v in docs.items()}},ensure_ascii=False))
