# R03 三个 P0 的 SingleSource 精确变更补丁清单

V0.1 候选版｜2026-11-05

**状态：** PATCH_PLAN_CANDIDATE / OWNER_REVIEW_REQUIRED / CR_NOT_APPROVED  
**研究规格：** [R03 功能医学系统生物学推理与候选瓶颈定位算法工程规格 V0.1](./12_R03_功能医学系统生物学推理与候选瓶颈定位算法工程规格_V0.1候选版.md)  
**关联 Issue：** [#18 R03-CR-01](https://github.com/olala95/allgongnengyixue/issues/18) · [#19 R03-CR-04](https://github.com/olala95/allgongnengyixue/issues/19) · [#20 R03-CR-07](https://github.com/olala95/allgongnengyixue/issues/20) · [#4 P0/P1-F开发准入阻断项](https://github.com/olala95/allgongnengyixue/issues/4)

> 本文件是从候选研究规格到SingleSource的逐文件变更计划，不是正式CR，不批准Schema/DDL变更，不授权Codex正式编码、数据库迁移、生产部署或合并main。本轮只完成核对和补丁设计，没有修改任何SingleSource权威文件，没有执行PG16。

---

## 0. 本次核对基线与禁止覆盖规则

### 0.1 实施目标基线

本轮将 p1/v1.2-remediation-20261105 作为精确补丁的交叉核对基线。R03研究分支用于保存研究规格和补丁清单，不是SingleSource权威源。

| P1候选基线文件 | 当前Blob SHA |
|---|---|
| core_schemas.py | 476dbdf8fbb4c967eb50750eeb5a0d6594300052 |
| core_contracts.schema.json | ceb14224431c40e665dd8c03223696c9833626ac |
| core_contracts.sql | d11716f67d8395efebfc01d928af975aeb15052d |
| deep_patch_extensions.fragment.sql | ff0b37dd5e30db2eb4766e41056e39a2fc2ff0fa |
| deep_patch_field_crosswalk.json | d2d0841fc7e366f7d9a011529f1ae911075dd7ac |
| ownership_registry.json | 89a5835c8b9332caa6c7a782baf2b12429a55ddc |
| contract_manifest.json | db43376ed9d72d23301d60aa361f30941ee12242 |
| m16_recursive_path_contract.sql | b552101532be1b58e6e5e9d91f09de1a4f9c8ff7 |
| m16_m03_reference.py | 708017e7e54ac62bb1336596d35e883c12775a98 |
| p0a_global_contract_crosswalk.json | e471e968df8d3c4cbc9904a5e721130ed506156f |
| tests/pg16_contract_regression.sql | 08694718240eba81d4dd66c1dfd52c9dd9ab012c |
| tests/pg16_m16_m03_regression.sql | c43771ba5719f72ab33aa2092eaa6a5d1f6a7736 |
| tests/test_p0a_python_schema_alignment.py | 24a338224af529c5209e0d7056d3b24e4824d787 |

以上SingleSource文件位于：

04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/

测试文件位于同级 tests/ 目录。

### 0.2 R03分支不是最新SingleSource基线

R03分支此前与main核对的五个SingleSource文件中，Python与JSON Schema与P1分支相同，但以下三个文件已经与P1候选基线不同：

- core_contracts.sql
- ownership_registry.json
- contract_manifest.json

因此：

1. 不得从R03研究分支整文件覆盖P1 SingleSource。
2. 不得把R03分支的旧SQL、Owner Registry或Manifest直接合并到main。
3. 任何获批补丁必须基于实施时重新读取的P1最新Blob SHA逐文件修改。
4. 若P1分支在实施前继续变化，必须重新做字段、DDL、Owner和Manifest差异审计。

### 0.3 当前候选状态

P1 SingleSource当前为 1.4.0-candidate.2 / PROPOSED_NOT_APPROVED。P0-B机器签核登记当前为12/12决议PENDING、formal CR为空、formal_cr_approved=false、production_contract_enabled=false。PG16合成测试报告不能替代Owner签核。

---

## 1. 三个P0的最终变更边界

| CR | 要解决的合同缺口 | 主要Owner | 主要SingleSource变化 |
|---|---|---|---|
| R03-CR-01 | 观察来源/采集事件分组可审计；不能由LLM传入整数制造HIGH | M02、M04、M17、M00、QA、Security/Privacy | FactVersion来源上下文类型、M02 group/member、M04分组关联、HIGH门禁 |
| R03-CR-04 | 知识与图谱双Release；路径结果可追溯；M04评估能追到M04调用及M05通用Receipt | M16、M04、M05、M00、M17、QA、Security/Privacy | M16PathQueryResult DTO、M04 invocation关联、M04规范化路径边、双Release |
| R03-CR-07 | 合成PG16可以正向查询图节点/边，但不能绕过生产知识发布门禁 | M16、M00、DB Owner、M04、M17、QA、Security | 独立m16_release_queryable函数、两张图表RLS策略、递归SQL及PG16测试 |

**总原则：** 不建立第二健康事实库、第二医学知识库、第二EvidenceRelease、第二调用账本、第二Receipt Archive或第二AuditLog。

---

## 2. 文件级精确补丁矩阵

| 文件 | 变更 | 归属 | 是否生成/手工 |
|---|---|---|---|
| core_schemas.py | 增加M02分组模型、M04关系模型、M16路径结果模型；扩展FactVersion、M04PathwayHypothesisProposal、M16RetrievalReceipt；更新CoreContract联合类型 | SingleSource Python权威源 | 手工修改 |
| core_contracts.schema.json | 同步新增模型、字段、枚举、约束及继承字段 | Python模型派生 | 只能运行generate_contracts.py生成，不得手工编辑 |
| core_contracts.sql | M02事实字段、M02分组表、M04评估表及关系表、M16查询门禁和RLS | 唯一可执行DDL正文 | 手工修改，需PG16验收 |
| deep_patch_extensions.fragment.sql | 增加M02观察组和成员表的构建输入 | DDL构建输入 | 手工修改，并与core_contracts.sql镜像块一致；不得重跑父目录的一次性apply_deep_patches.py |
| m16_recursive_path_contract.sql | 使用m16_release_queryable；明确graph_release_ref输出；统一NOT_FOUND和TRUNCATED语义 | M16参数化路径查询 | 手工修改 |
| m16_m03_reference.py | 统一Python/SQL状态枚举、路径节点/边结构、路径排序和结果Hash | M16合成参考实现 | 手工修改 |
| ownership_registry.json | 登记4个新关系对象及唯一写Owner、只读Owner、迁移边界 | Owner登记 | 手工修改，全部保持NOT_APPROVED |
| contract_manifest.json | 更新模型清单、候选CR状态、模块补充、文件大小与SHA-256 | 契约版本清单 | 手工更新，Hash必须由本地工具重新计算 |
| deep_patch_field_crosswalk.json | 增加source_context_kind及M02分组字段映射 | 字段映射 | 手工更新 |
| p0a_global_contract_crosswalk.json | 更新模型、字段、Registry对象、SQL表的全量源清单 | 全局候选Crosswalk | 必须由确定性生成器重建，不得手工编辑687KB文件 |
| build_p0a_global_contract_crosswalk.py | 从Manifest、JSON Schema、Owner Registry、SQL CREATE TABLE及EventEnvelope重建objects/fields；保留ports/events原有待签核状态 | 全局候选Crosswalk生成器 | 新增确定性源清单生成工具；不批准Owner/CR |
| validate_p0a_global_crosswalk_inventory.py | 保持只读；验证重建后的对象/字段/SQL表数量及引用覆盖 | 静态审计 | 原则上不改，除非生成器输出契约变化 |
| validate_p0a_python_schema_alignment.py | 保持只读；验证Python与JSON Schema逐字段一致 | 静态审计 | 原则上不改 |
| tests/pg16_contract_regression.sql | 增加来源组、成员、RLS、append-only、0/1组和HIGH门禁测试 | PG16合成测试 | 手工修改 |
| tests/pg16_m16_m03_regression.sql | 增加合成图正向寻路、角色/switch/tenant/revocation/过期/RAG隔离测试 | PG16合成测试 | 手工修改 |
| tests/test_p0a_python_schema_alignment.py | 更新模型数/字段数基线；保留破坏性负向测试 | Python静态测试 | 手工修改 |
| tests/test_r03_contracts.py | 新增DTO、路径状态、哈希绑定、分组门禁、计数派生及fragment/DDL字节同步测试 | Python合成测试 | 新增一个测试文件 |
| README_契约使用与隔离运行.md | 更新候选版本、R03文件关系、模型/字段计数、测试步骤及未批准边界 | 使用说明 | 手工修改 |

**deep_patch_extensions.fragment.sql的特殊同步规则：** 父目录apply_deep_patches.py（Blob SHA 5374a49c8d5b3410529bf01ae7bfadfb535ce759）是One-time surgical candidate revision，不能重复运行。P1基线中fragment与core_contracts.sql内嵌块当前不是字节一致：已定位两处差异——fragment的telemetry GRANT仍包含尚未建立的m01_consents，core内嵌块已移除此权限；fragment多一行delivery_grade说明注释，core内嵌块没有。获批补丁必须先把fragment修正为core内嵌块的真实内容，再增加字节级测试：修正后的fragment必须在core_contracts.sql中恰好出现一次，且位于PEV guard之前。不得再次运行apply_deep_patches.py。

**本轮不应修改：**

- m04_runtime_extensions.sql：它属于独立M04-CR-06运行时持久化候选，不应与R03通路评估DDL混为一体。
- m16_retrieval_extensions.sql：R03-CR-07只放开合成图节点/边的受控查询，不放开向量/全文RAG。
- m16_retrieval_owner_decision.json：继续等待M16/M00对既有M16检索唯一权威源的正式决议。
- M05 P0-B Receipt Schema/Archive：P0B-10/P0B-12未批准前不得擅自修改或新增平行回执存储。
- M00 AuditPort、事件表、DEV05 Worker表：不在本次三个CR内新增第二套对象。

---

## 3. R03-CR-01：M02观察来源组精确字段与DDL

### 3.1 FactVersion先补一个机器可判定的来源上下文类型

当前FactVersion.source_context_ref是OpaqueValue；SQL的m02_health_facts.source_context_ref是text。它没有在模型层说明引用的是报告字段、标本、采集事件、设备会话还是用户陈述事件。

因此，单靠source_context_ref非空不能判断来源身份。

建议在FactVersion增加：

- source_context_kind：Literal枚举；
- 候选值：REPORT_FIELD、SPECIMEN、COLLECTION_EVENT、DEVICE_SESSION、SELF_REPORTED_EVENT、OTHER_VERIFIED、UNKNOWN；
- 默认值：UNKNOWN，历史/旧事实不得自动升级为VERIFIED；
- source_context_ref仍为OpaqueValue，不存原始标本号、患者身份或设备账号。

SQL对应在m02_health_facts增加：

- source_context_kind text NOT NULL DEFAULT 'UNKNOWN'；
- CHECK枚举与Python一致；
- 历史数据在新建合成库中全部按UNKNOWN处理，不能从旧字符串猜测样本身份。

REPORT_FIELD本身不等于标本身份；只有M02来源解析器能从报告字段追溯到可核验的sample/collection event时才可形成已验证分组。

### 3.2 M02ObservationGroup

新增Python DTO：M02ObservationGroup。

候选字段：

- contract_kind = M02_OBSERVATION_GROUP；
- tenant_id、subject_person_id、observation_group_ref；
- grouping_rule_version、grouping_rule_sha256；
- grouping_basis：COLLECTION_EVENT_REF、SPECIMEN_REF、VERIFIED_SOURCE_CONTEXT；
- source_identity_hmac：64位小写十六进制HMAC-SHA-256；
- source_identity_key_version；
- verified_by_actor_ref、verified_at、created_at。

候选SQL表：fm_v14.m02_observation_groups。

主键：

(tenant_id, subject_person_id, observation_group_ref, grouping_rule_version)

唯一键：

(tenant_id, subject_person_id, grouping_rule_version, grouping_basis, source_identity_key_version, source_identity_hmac)

规则：

1. HMAC由受控M02服务使用tenant-scoped keyed HMAC生成；不得使用裸SHA-256标本号。
2. 原始标本号/采集者身份不进入普通日志、模型上下文、公开Issue或合成金标。
3. grouping_rule_sha256绑定实际分组算法与配置；M17按同一版本重算。
4. HMAC密钥轮换必须升级grouping_rule_version；同一tenant下同一规则版本必须绑定唯一grouping_rule_sha256和source_identity_key_version，由M02受控触发器串行校验。
5. 只保存已核验身份的group；无法核验时不创建可计数组。
6. 不持久化原始样本标识、source_identity_ref或HMAC密钥；HMAC仅由M02受控服务生成，M04/M17不可读取。HMAC输入应包含tenant_id、subject_person_id、grouping_basis和规范化来源身份，避免跨主体关联。

### 3.3 M02ObservationGroupMember

新增Python DTO：M02ObservationGroupMember。

候选字段：

- contract_kind = M02_OBSERVATION_GROUP_MEMBER；
- tenant_id、subject_person_id；
- observation_group_ref、grouping_rule_version；
- fact_version_id；
- assigned_by_actor_ref、assigned_at。

候选SQL表：fm_v14.m02_observation_group_members。

复合外键：

- group：(tenant_id, subject_person_id, observation_group_ref, grouping_rule_version) → m02_observation_groups；
- fact：(tenant_id, fact_version_id, subject_person_id) → 现有m02_health_facts唯一键。

唯一约束：

UNIQUE(tenant_id, subject_person_id, grouping_rule_version, fact_version_id)

同一事实在同一规则版本下最多归属一个组；规则版本升级可追加新映射，不覆盖历史。

读取权限：M02拥有完整SELECT/INSERT；M04和M17只获得必要列的SELECT（group_ref、subject、rule_version/hash、basis、verified_by/at及fact_version成员关系），不得读取source_identity_ref或source_identity_hmac。RLS仍按tenant+subject+HEALTH_READ约束。HMAC唯一约束由数据库执行，M17不需要取得HMAC密钥或原始身份。

不新增resolution_receipt_ref或assignment_receipt_ref字段，以免在M02内再造一套没有既有Owner合同的Receipt系统。M02 group/member本身append-only，M00按批准事件合同记录摘要/引用。

### 3.4 M04评估模型与关联表

修改M04PathwayHypothesisProposal：

- 新增observation_group_rule_version；
- 新增observation_group_rule_sha256；
- 新增observation_group_verification_state：VERIFIED / UNVERIFIED / NOT_EVALUATED；
- 新增observation_group_refs；
- observation_group_rule_version、observation_group_rule_sha256、observation_group_refs及selected_path_indexes均由M04受控服务根据M02/M16结果填充，不接受LLM直接输出；
- independent_observation_groups在Python DTO中应为computed_field/只读派生字段，VERIFIED时等于distinct observation_group_refs数量，否则为0；SQL缓存列由M04服务写入并由延迟约束核验；
- 若状态不是VERIFIED，组引用为空、派生计数为0；
- 若状态为VERIFIED，派生计数必须等于distinct observation_group_refs数量；
- HIGH必须同时满足VERIFIED、至少2个distinct组、异常SIGNIFICANT，并保留现有EvidenceTier/Grade/补充剂门禁；
- 删除“组数只要不超过fact_version数量就算有效”的旧验证，改为M02成员映射验证。

新增关系DTO/SQL表：M04PathwayAssessmentObservationGroup / m04_pathway_assessment_observation_groups。M04拥有SELECT/INSERT，M17只拥有subject-scoped SELECT；不向M17暴露source identity原始值。

字段：

- tenant_id、subject_person_id、hypothesis_id、hypothesis_version；
- grouping_rule_version、observation_group_ref。

PK建议：

(tenant_id, hypothesis_id, hypothesis_version, observation_group_ref)

FK同时绑定M04评估主体及M02 group的tenant/subject/group/rule复合键。

### 3.5 M04计数与数据库门禁

在m04_pathway_hypothesis_assessments：

- independent_observation_groups：INTEGER NOT NULL DEFAULT 0 CHECK >= 0；
- 新增observation_group_rule_version、observation_group_rule_sha256、observation_group_verification_state；
- HIGH CHECK必须增加observation_group_verification_state='VERIFIED'；
- HIGH仍要求independent_observation_groups>=2和abnormality_severity='SIGNIFICANT'。

增加延迟约束/受控事务校验：事务提交时，M04缓存计数必须等于关联表中的distinct group数量；VERIFIED状态要求本假设的每个必要evidence fact都能按同一grouping_rule_version映射到一个已验证M02组。任一缺失、重复、跨tenant/subject或规则Hash不一致均拒绝。

M17不能信任M04的状态、refs或整数；必须从m04_hypothesis_evidence.fact_version_id出发，独立连接M02 members/groups，重算完整group集合。

当前P1 SQL没有向M17开放m04_clinical_hypotheses、m04_hypothesis_evidence、m04_tool_invocations和pathway assessment的完整读取链。CR-01/04必须显式增加M17的subject-scoped最小列SELECT或等价只读Review Port，至少覆盖hypothesis/task/evidence fact refs、assessment、M04 invocation字段及M02 group/member映射；不得授予M17无范围的全表/全租户读取。

### 3.6 M02分组边界

- 同一collection event产生的多个指标、assay、菌属字段、aliquot和重复检测默认同组。
- 同一报告多标本，只有不同标本/采集事件身份可核验时才拆组。
- 重复OCR、重新上传、重新解析同一原始报告不得增加组数。
- panel_group_ref表达面板/曲线关系，不是样本身份。
- source_report_ref是来源追溯，不是唯一组ID。
- “来源/采集事件可区分”不等于统计学独立样本，也不证明因果独立。

---

## 4. R03-CR-04：M16路径结果、M04调用与M05回执精确合同

### 4.1 双Release字段

- M16RetrievalRequest.knowledge_release_ref：知识/文献发布。
- M16RetrievalRequest.graph_release_ref：本次图谱发布。
- M16PathQuery.release_ref：保留现有字段名，但唯一语义固定为graph_release_ref。
- M16RetrievalReceipt：新增显式knowledge_release_ref和graph_release_ref（当前M16RetrievalRequest两者均为必需）；现有release_ref作为过渡别名，必须等于knowledge_release_ref。
- M04PathwayHypothesisProposal：新增knowledge_release_ref、graph_release_ref、path_query_invocation_id、selected_path_indexes；这些字段由M04受控服务生成，不接受LLM直接构造；knowledge_release_ref必须属于父ClinicalHypothesis.knowledge_release_refs。

两个Release可相同，也可分离；分离时必须分别校验tenant、baseline兼容、seal、有效期、revocation和发布Hash。

### 4.2 M16PathQueryResult领域DTO

新增嵌套模型M16PathQueryPath：

- node_ids：UUID数组；
- edge_ids：UUID数组；
- depth；
- 校验：node_ids数量必须等于edge_ids数量+1；depth必须等于edge_ids数量。

新增领域DTO M16PathQueryResult（由M16服务组装，不接受LLM直接构造）：

- contract_kind = M16_PATH_QUERY_RESULT；
- tenant_id；
- request_sha256；
- graph_release_ref；
- start_node_code、pathway_code、direction、allowed_relations；
- max_depth、max_rows、max_frontier、max_expansions；
- status：OK_WITHIN_BOUNDED_SCOPE / TRUNCATED / NOT_FOUND / WAIT_RELEASE / ERROR；
- paths：M16PathQueryPath数组；
- truncation_reason_code（可选）；
- algorithm_version；
- sql_contract_sha256；
- executed_at；
- result_sha256；
- clinical_completeness_claim固定为false。

状态语义：

- OK_WITHIN_BOUNDED_SCOPE：限定预算内找到路径并完成查询，不代表全生物学网络穷尽。
- TRUNCATED：预算截断，路径仅为部分结果，不能用于完整路径结论或HIGH。
- NOT_FOUND：当前Release、关系白名单和预算范围内未找到路径，不等于机制不存在。
- WAIT_RELEASE：发布不可查询、未封印、已撤回或已过期。
- ERROR：查询超时或执行失败；不产生可用路径结论。

### 4.3 重要修正：M04只保存Invocation引用，不重复保存PathQueryResult引用

现有m04_tool_invocations已经拥有：

- invocation_id；
- canonical_args_hash；
- tool_name；
- receipt_ref；
- external_state。

因此，M04评估表不再新增重复的path_query_result_ref。改为新增：

- path_query_invocation_id：指向本次M16_PATH_QUERY的M04调用账本记录。

完整引用链：

m04_pathway_hypothesis_assessments.path_query_invocation_id  
→ m04_tool_invocations.invocation_id  
→ m04_tool_invocations.receipt_ref（M05通用Receipt）  
→ M05 ToolExecutionReceipt.result_ref（M16PathQueryResult不可变结果工件）。

这样：

- M04仍是唯一调用账本Owner；
- M05仍是唯一通用Receipt签发和Archive Owner；
- M16PathQueryResult仍是M16领域结果；
- M00 AuditPort只存批准的摘要/引用；
- 不出现第二Receipt Archive或重复result_ref字段。

M04 assessment写入前的受控校验必须确认：path_query_invocation_id属于同一tenant、subject和hypothesis task；tool_name为M16_PATH_QUERY；external_state为SUCCEEDED；receipt_ref非空。M17还需核对M04 canonical_args_hash = M16PathQueryResult.request_sha256，以及M05 result_hash = M16PathQueryResult.result_sha256。当前P1 SQL没有向M17开放m04_tool_invocations或m04_hypothesis_evidence读取；必须通过subject-scoped列权限或专用M17只读Review Port补齐，不能假定M17可直接JOIN。

### 4.4 M04路径边规范化

修改M04PathwayHypothesisProposal：

- 新增knowledge_release_ref、graph_release_ref；
- 新增path_query_invocation_id；
- 新增selected_path_indexes；
- 保留retrieval_receipt_ref，明确它是M16领域检索回执，不是M05通用receipt_ref；
- graph_path_edge_refs不再作为LLM输入或权威持久化字段；如兼容读取需要，只能从规范化关联表派生。

修改m04_pathway_hypothesis_assessments：

- 新增graph_release_ref；
- 新增path_query_invocation_id；
- 删除graph_path_edge_refs权威数组列；
- 增加assessment复合UNIQUE键，以供关系表复合FK引用；
- graph_release_ref外键绑定m16_knowledge_releases(tenant_id, release_ref)；
- knowledge_release_ref继续绑定同一发布表，并由受控写入校验确保属于父hypothesis.knowledge_release_refs。

新增M04PathwayAssessmentEdge DTO及m04_pathway_assessment_edges：

- tenant_id、subject_person_id、hypothesis_id、hypothesis_version；
- graph_release_ref、path_index、edge_position、edge_id；
- PK建议：(tenant_id,hypothesis_id,hypothesis_version,path_index,edge_position)；
- FK一侧绑定M04 assessment(tenant,subject,hypothesis,version,graph_release_ref)；
- FK另一侧绑定M16边表(tenant_id,release_ref,edge_id)。

path_index建议从0开始；edge_position从1开始。M17必须检查每条路径边顺序、节点连续性、path_index及edge集合与M16PathQueryResult一致。

### 4.5 P0-B结果保存依赖

- M05 Receipt正文只保存P0-B批准的最小控制元数据、result_hash和result_ref，不默认保存完整M16路径响应。
- M05 result_hash必须等于M16PathQueryResult.result_sha256。
- M05 result_ref必须解析到同一不可变M16领域结果工件。
- M04通过path_query_invocation_id和receipt_ref追溯，不重复保存result_ref。M17通过受限M04 Review Port读取调用字段，并通过P0-B批准的M05 Receipt Port解析result_ref；不得假设M17拥有M05 Archive全表读取权限。
- P0B-10必须批准result_ref目标Owner、对象授权、数据分类、版本、过期与撤权。
- P0B-12必须批准Archive Owner、RLS、加密、留存删除、法律保留和灾备。
- 未批准前，不得声称路径结果已持久化闭环；不得将临时结果写成正式M04 assessment或HIGH。

M16不得新建m16_path_query_receipts；M05不得新建第二Archive；M04不得新建第二调用账本。

### 4.6 M17历史审计读取边界

M16 Release撤回/过期后，M04历史评估仍须保留，M17仍需能验证其历史引用。不能简单给M17授予全部M16表的宽泛SELECT权限。

M16/M17/M00必须在CR中选择并批准一种历史审计路径：

1. 可验证Hash/签名的不可变Release快照工件，由M17专用只读Port读取；或
2. 具有tenant隔离、审计目的限制和最小字段的M17历史Release审计视图。

该能力只用于历史技术验证，不得重新开放已撤回Release给M04运行时推理。

---

## 5. R03-CR-07：合成PG16图查询门禁

### 5.1 当前事实

- m16_release_active(t,r)只接受PRODUCTION + APPROVED + enabled + seal + 有效期 + 未撤回。
- 现有m16_recursive_path_contract.sql的params CTE直接调用m16_release_active。
- Python graph_paths()已有synthetic_switch/runtime_scope门禁。
- PG16 M16/M03测试目前只有合成Release被m16_release_active拒绝的负向断言，没有正向递归路径查询。

### 5.2 新增独立函数

候选函数：

fm_v14.m16_release_queryable(t uuid, r text) RETURNS boolean

属性：

- LANGUAGE SQL、STABLE、SECURITY INVOKER；
- 固定search_path = pg_catalog,fm_v14；
- 不使用SECURITY DEFINER；
- REVOKE EXECUTE FROM PUBLIC；
- 仅GRANT给fm_v14_m04、fm_v14_m16。

逻辑：

1. PRODUCTION分支直接委托原m16_release_active(t,r)，不得复制或放宽原生产规则。
2. SYNTHETIC分支必须同时满足：
   - current_database()匹配 ^fm_v14_synthetic_[a-z0-9_]+$；
   - current_setting('fm_v14.synthetic_switch',true)='on'；
   - current_user为fm_v14_m04或fm_v14_m16；
   - t等于fm_v14.ctx_tenant()；
   - Release.environment_scope = SYNTHETIC_DEV_SANDBOX_ONLY；
   - approval_status = SYNTHETIC_TEST_FIXTURE；
   - enabled = false；
   - 已存在m16_release_seals；
   - 不存在m16_release_revocations；
   - 当前时间处于valid_from与valid_until之间。

synthetic_switch只能用SET LOCAL/set_config(..., true)在测试事务开启；它不是认证凭据，不能替代数据库名、角色、tenant/RLS和Release状态验证。

### 5.3 只修改图节点/边RLS

允许使用m16_release_queryable的只有：

- m16_kg_nodes的受限SELECT策略；
- m16_kg_edges的受限SELECT策略；
- m16_recursive_path_contract.sql的查询入口。

以下必须继续使用m16_release_active：

- m16_kb_canonical_chunks；
- m16_rag_eligible_chunks；
- m16_rag_eligible_chunks安全视图；
- m16_kg_nodes_legacy_projection；
- m16_kg_edges_legacy_projection；
- 其他legacy/RAG投影。

合成图数据只用于PG16测试Judge；不得进入正式RAG、M11计划、用户健康档案或生产检索。

### 5.4 Python/SQL路径状态统一

当前Python graph_paths成功时返回OK，SQL返回OK_WITHIN_BOUNDED_SCOPE，必须统一为后者。

同时：

- Python和SQL统一node_ids/edge_ids结构及排序；
- SQL当前bounded CTE对递归walk直接LIMIT(max_expansions+1)，没有显式ORDER BY；仅对最终selected排序不足以保证预算截断前N条路径确定性。必须使用稳定BFS序号后再应用expansion cap；Python按相同顺序输出。
- frontier统一定义为单个BFS depth的path-state数量（含depth=0根节点），不是整个queue总长度；Python按层处理，SQL按depth分组统计。
- max_expansions统一定义为本次查询最多允许发现的path-state总数（含根节点）；SQL保留max_expansions+1哨兵行用于判定TRUNCATED，输出只保留预算内的稳定前缀。
- 节点/边插入顺序打乱后，SQL与Python应输出相同node_ids/edge_ids顺序和result_sha256。
- SQL的NOT_FOUND条件改为result_count=0，不能只检查expansions=0；
- NOT_FOUND解释为当前查询范围没有路径，不解释为生物学机制不存在；
- TRUNCATED应带明确预算截断原因；
- 超时/SQL无结果行不能伪装为NOT_FOUND或CLEAR；
- M16PathQueryResult必须带request_sha256、result_sha256、algorithm_version和sql_contract_sha256。

---

## 6. Ownership Registry与Manifest变更

### 6.1 新增4个物理对象Owner登记

| 对象 | module_owner | authoritative_write_owner | read_contract_owner | 状态 |
|---|---|---|---|---|
| m02_observation_groups | M02 | M02/FACT01 | M02完整；M04/M17仅限列SELECT | OWNED_CANDIDATE / NOT_APPROVED |
| m02_observation_group_members | M02 | M02/FACT01 | M02完整；M04/M17仅限列SELECT | OWNED_CANDIDATE / NOT_APPROVED |
| m04_pathway_assessment_observation_groups | M04 | M04 | M04完整；M17仅subject-scoped SELECT | OWNED_CANDIDATE / NOT_APPROVED |
| m04_pathway_assessment_edges | M04 | M04 | M04完整；M17仅subject-scoped SELECT | OWNED_CANDIDATE / NOT_APPROVED |

所有新增对象的migration_owner仍须按M00 reviewed candidate规则处理；不得因为Registry登记就认为已获得迁移批准。

M16PathQueryResult不新增物理表，结果工件Owner等待P0B-10决议。

### 6.2 Manifest

- CONTRACT_VERSION与Manifest从1.4.0-candidate.2升级到候选补丁版本（建议1.4.0-candidate.3）；BASELINE_RELEASE暂保持ARCH-20261102-V1.4-CANDIDATE，除非另有正式基线决议。
- core_contracts.schema.json由core_schemas.py生成。
Manifest.models新增7个模型定义：M02ObservationGroup、M02ObservationGroupMember、M04PathwayHypothesisDraft、M04PathwayAssessmentObservationGroup、M04PathwayAssessmentEdge、M16PathQueryPath、M16PathQueryResult。
- 更新R03-CR-01/04/07来源状态，全部标记OPEN_NOT_APPROVED。
- 更新文件bytes与SHA-256；不得猜测或沿用旧Hash。
- 更新M02/M04/M16候选模块补充清单，production_enabled仍为false。

### 6.3 全局Crosswalk工具缺口

当前p0a_global_contract_crosswalk.json约687KB；仓库中已找到只读验证器validate_p0a_global_crosswalk_inventory.py，但未找到与之配套的确定性生成器。

该验证器要求：

- Manifest.models与JSON Schema $defs一一对应；
- 每个模型、Registry对象、SQL表均有唯一Object Crosswalk行；
- 每个Schema字段和EventEnvelope字段均有唯一Field Crosswalk行；
- coverage计数与源文件实际计数一致。

因此实施时不得手工编辑大JSON或只改inventory_summary。必须先增加build_p0a_global_contract_crosswalk.py，确定性读取Manifest、JSON Schema、Owner Registry、core_contracts.sql/m04_runtime_extensions.sql/m00_dev05_worker_extensions.sql及EventEnvelope，重建objects/fields，同时保留ports/events原有PENDING状态和人工签核数据。生成器不得自动批准Owner/CR，不得把SQL同名字段推断成语义映射。

现有tests/test_p0a_python_schema_alignment.py硬编码94模型/1111字段；补丁后必须根据实际生成结果更新断言，不能凭估算写入新数字。README中的94/1111统计也同步更新。

---

## 7. PG16与Python验收清单

### 7.1 CR-01来源分组

- 同一标本多指标、多assay、多个菌属字段：1组。
- 同一collection event多个aliquot：1组。
- 同一报告多个标本但无标本身份：UNVERIFIED。
- 同一原始报告重复OCR/上传：不增加组数。
- 两个不同且可核验的采集事件：2组。
- UNKNOWN source_context_kind：不能形成VERIFIED group。
- 同一fact_version在同一rule_version映射两个group：数据库拒绝。
- 跨tenant/subject group或fact引用：FK/RLS拒绝。
- 同一事实在新grouping_rule_version重新分组：保留旧版本，不覆盖。
- 计数篡改、组引用缺失、M17重算不一致：拒绝HIGH。
- 0/1组可保留MECHANISM_ONLY/LOW，但不能HIGH。
- append-only和RLS负向测试通过。

### 7.2 CR-04双Release与路径结果

- knowledge/graph Release相同、分离两种情况；
- retrieval receipt的release_ref与knowledge_release_ref不一致拒绝；
- PathQuery.release_ref与graph_release_ref不一致拒绝；
- path_query_invocation_id跨tenant/subject/task/tool拒绝；
- invocation不是SUCCEEDED或receipt_ref为空，不得持久化assessment；
- M04 canonical_args_hash与M16 request_sha256不一致，M17 FAIL；
- M05 result_hash与M16 result_sha256不一致，M17 FAIL；
- M04 edge引用跨release、跨tenant、缺边、重复边、顺序错误、节点不连续，FK/Judge拒绝；
- NOT_FOUND不等于机制不存在；
- TRUNCATED/WAIT_RELEASE/ERROR不能支持HIGH；
- Release撤回/过期后追加重评估状态，历史记录不覆盖；
- P0B-10/12未批准时，结果存储闭环保持BLOCKED。

### 7.3 CR-07合成PG16门禁

正向：

- 新建fm_v14_synthetic_*数据库；
- M04/M16受限角色；
- synthetic_switch开启；
- 同一已seal、未撤回、有效的SYNTHETIC_TEST_FIXTURE release；
- 在同一个release内建立A→B节点/边；
- 执行m16_recursive_path_contract.sql，返回OK_WITHIN_BOUNDED_SCOPE及预期node_ids/edge_ids。

负向：

- 缺switch、错误角色、tenant不匹配、数据库名不匹配；
- 缺seal、已revoked、已过期、enabled=true或scope/status不匹配；
- synthetic fixture的m16_release_active仍必须false；
- synthetic图不得出现在canonical chunks、RAG view和legacy projection；
- 事务结束后switch自动恢复；
- 全程只在一次性合成PG16数据库执行并ROLLBACK。

### 7.4 运行顺序

1. 静态Python模型与JSON Schema对齐。
2. Manifest与P0A全局Crosswalk inventory检查。
3. Python R03 DTO/状态/Hash单元测试。
4. 一次性PG16合成数据库部署。
5. CR-01 M02分组和M04 HIGH门禁。
6. CR-04双Release、调用引用链、边复合FK。
7. CR-07正向递归SQL和负向RLS。
8. M17 Independent Judge独立重算与重放。
9. QA/Security/Privacy检查。
10. 所有Owner正式签核后才讨论开发准入。

---

## 8. 执行前阻断项

| 阻断项 | 必须先解决的内容 | 未解决时的行为 |
|---|---|---|
| CR-01 | M02确认source_context_kind、grouping_rule_version/hash、HMAC key version及分组Owner | 不允许HIGH |
| CR-04 | M16/M04/M05/M00确定M16结果工件Owner和授权读取方式 | 不允许持久化路径评估 |
| P0B-10 | result_ref目标Owner、授权、分类、版本、过期与撤权 | 不得声称结果回执闭环 |
| P0B-12 | Receipt Archive存储、加密、RLS、留存删除、灾备 | 不得启用正式Receipt Archive |
| M17历史审计 | 确定撤回Release后M17读取历史证据的最小权限路径 | 历史评估不能标记独立验收通过 |
| CR-07 | M16/M00/DB Owner批准synthetic queryable gate | 不运行正向SQL寻路 |
| P0A-24 | 补齐确定性Crosswalk生成方式并保持人工签核字段 | 不得以不完整Crosswalk PASS作为准入证据 |

---

## 9. 明确禁止事项

- 不连接生产数据库；不对真实患者数据执行测试。
- 不招募真实用户测试R03；仅用合成虚拟用户和合成PG16数据。
- 不在CR未批准前修改SingleSource权威合同。
- 不从R03分支整文件覆盖P1分支。
- 不手工修改生成的core_contracts.schema.json。
- 不手工编辑p0a_global_contract_crosswalk.json的大型生成清单。
- 不新建m16_path_query_receipts、第二M05 Receipt Archive、第二M04调用账本或第二M00 AuditLog。
- 不把synthetic fixture改成PRODUCTION/APPROVED。
- 不把合成测试通过写成临床有效性证明或Owner签核。
- 不合并main，不启动正式产品编码，不执行生产迁移。

---

## 10. 获批后的实际开发顺序

只有CR/Owner正式批准后，才按以下顺序实施：

1. 从当时最新P1候选基线创建隔离实施分支，记录所有受影响SingleSource文件的Blob SHA及Manifest文件内容SHA-256。
2. 修改core_schemas.py，完成模型与CoreContract注册。
3. 运行generate_contracts.py生成core_contracts.schema.json及PEV SQL守卫；检查无非预期差异。
4. 修改core_contracts.sql和deep_patch_extensions.fragment.sql；确认片段与唯一DDL正文一致。
5. 修改M16路径SQL和Python参考实现，统一结果状态与Hash。
6. 更新Ownership Registry、Manifest、字段Crosswalk和P0A全局Crosswalk。
7. 更新Python和PG16合成测试。
8. 执行静态审计、合成数据库部署、正负向SQL、RLS及M17独立Judge。
9. 将测试结果、文件SHA、Owner决议和正式CR编号登记到Issue。
10. 完成独立复核后，再由Owner决定是否进入Codex正式开发准入。

**本文件完成的只是精确补丁设计。三个CR、SingleSource变更、数据库执行和正式开发准入仍全部保持待批准。**
