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

读取权限：M02拥有完整SELECT/INSERT；M04和M17只获得必要列的SELECT（group_ref、subject、rule_version/hash、basis、key_version、verified_by/at及fact_version成员关系），不得读取source_identity_hmac。RLS仍按tenant+subject+HEALTH_READ约束。HMAC唯一约束由数据库执行，M17不需要取得HMAC密钥或原始身份。

不新增resolution_receipt_ref或assignment_receipt_ref字段，以免在M02内再造一套没有既有Owner合同的Receipt系统。M02 group/member本身append-only，M00按批准事件合同记录摘要/引用。

### 3.4 M04评估模型与关联表

修改M04PathwayHypothesisProposal：

- 新增observation_group_rule_version；
- 新增observation_group_rule_sha256；
- 新增observation_group_verification_state：VERIFIED / UNVERIFIED / NOT_EVALUATED；
- 新增observation_group_refs；
- observation_group_rule_version、observation_group_rule_sha256、observation_group_refs及selected_path_indexes均由M04受控服务根据M02/M16结果填充，不接受LLM直接输出；
- independent_observation_groups在最终Proposal中是M04服务生成的普通输出字段；LLM Draft不包含此字段；M04服务从M02关联关系派生，SQL缓存列由延迟约束核验；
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
- FactVersion.source_ref/source_context_ref和M02 member关系承担来源追溯；不在ObservationGroup重复存储source_report_ref或source_identity_ref。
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


---

## 11. 逐文件 Before/After 工程草案（供获批后Codex执行）

本节把前述CR转成文件级补丁合同。代码片段是目标形态，不是已经写入SingleSource的实现；标记为“受控服务生成”的字段，LLM、浏览器端和普通API调用方均不得直接提供。

### 11.0 P1实施基线Blob SHA（不可跳过）

下列SHA是本轮实际读取的p1/v1.2-remediation-20261105 Git Blob SHA，不是文件内容SHA-256。正式实施前必须重新读取当时最新P1基线；任何一项变化都要重新审查差异，禁止按路径直接覆盖。

| 文件 | P1基线Blob SHA | 处理 |
|---|---|---|
| core_schemas.py | 476dbdf8fbb4c967eb50750eeb5a0d6594300052 | 修改 |
| core_contracts.schema.json | ceb14224431c40e665dd8c03223696c9833626ac | 只由生成器重建 |
| core_contracts.sql | d11716f67d8395efebfc01d928af975aeb15052d | 修改 |
| deep_patch_extensions.fragment.sql | ff0b37dd5e30db2eb4766e41056e39a2fc2ff0fa | 修改并与内嵌块校准 |
| m16_recursive_path_contract.sql | b552101532be1b58e6e5e9d91f09de1a4f9c8ff7 | 修改 |
| m16_m03_reference.py | 708017e7e54ac62bb1336596d35e883c12775a98 | 修改 |
| ownership_registry.json | 89a5835c8b9332caa6c7a782baf2b12429a55ddc | 新增4个对象 |
| contract_manifest.json | db43376ed9d72d23301d60aa361f30941ee12242 | 新增模型/文件/候选状态 |
| deep_patch_field_crosswalk.json | d2d0841fc7e366f7d9a011529f1ae911075dd7ac | 更新新增字段映射 |
| p0a_global_contract_crosswalk.json | e471e968df8d3c4cbc9904a5e721130ed506156f | 只由确定性生成器重建 |
| generate_contracts.py | eb6df6626782b6062ee595c6652ae4ceb55e9a61 | 不修改，先在副本运行 |
| m04_runtime_extensions.sql | 6f2b00c02b3fae4b342dd378acccaf5735c8c480 | 不修改，M04-CR-06独立 |
| m00_dev05_worker_extensions.sql | 169e5582fa9244357ce532ab9e2611ac63749cc6 | 不修改，DEV05独立 |
| m16_retrieval_extensions.sql | c59d47607984ffd8b39435d7324e841fb69d31da | 不修改，embedding仍走生产门禁 |
| README_契约使用与隔离运行.md | ee5c360ee265b363818f5e1a57867bb0c5ef9261 | 更新候选版本和测试说明 |
| tests/test_p0a_python_schema_alignment.py | 24a338224af529c5200e9d7056d3b24e4824d787 | 修改断言 |
| tests/pg16_contract_regression.sql | 08694718240eba81d4dd66c1dfd52c9dd9ab012c | 增加CR-01/04测试 |
| tests/pg16_m16_m03_regression.sql | c43771ba5719f72ab33aa2092eaa6a5d1f6a7736 | 增加合成图正向查询 |

**基线差异事实：** 当前R03研究分支与P1候选分支的core_schemas.py Blob SHA相同，但core_contracts.sql、ownership_registry.json、contract_manifest.json不同。因此不能把R03分支视为SingleSource实施基线。

### 11.1 core_schemas.py：模型和字段 Before/After

#### A. FactVersion来源类型

Before：

~~~python
source_ref: OpaqueValue
source_context_ref: OpaqueValue
source_tier: SourceTier
~~~

After：

~~~python
source_ref: OpaqueValue
source_context_ref: OpaqueValue
source_context_kind: Literal[
    "REPORT_FIELD", "SPECIMEN", "COLLECTION_EVENT",
    "DEVICE_SESSION", "SELF_REPORTED_EVENT",
    "OTHER_VERIFIED", "UNKNOWN",
] = "UNKNOWN"
source_tier: SourceTier
~~~

约束：
- 旧FactVersion缺少该字段时默认UNKNOWN；不得根据旧source_context_ref字符串推断为SPECIMEN或COLLECTION_EVENT。
- REPORT_FIELD只是报告字段定位，不代表一个独立标本；M02来源解析器必须追溯到可核验采集事件后才允许建立ObservationGroup。
- source_context_ref仍是OpaqueValue，不改变现有字段语义，也不把原始标本号、设备账号或采集者身份放入模型上下文。

#### B. M02内部ObservationGroup DTO

新增模型，只有M02服务可以构造和序列化完整对象：

~~~python
class M02ObservationGroup(Contract):
    contract_kind: Literal["M02_OBSERVATION_GROUP"] = "M02_OBSERVATION_GROUP"
    tenant_id: UUID
    subject_person_id: UUID
    observation_group_ref: UUID
    grouping_rule_version: OpaqueValue
    grouping_rule_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    grouping_basis: Literal[
        "COLLECTION_EVENT_REF", "SPECIMEN_REF",
        "VERIFIED_SOURCE_CONTEXT",
    ]
    source_identity_hmac: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    source_identity_key_version: OpaqueValue
    verified_by_actor_ref: OpaqueValue
    verified_at: AwareDatetime
    created_at: AwareDatetime
~~~

**隐私修正：** 不新增source_identity_ref，不保存原始标本标识，也不复制source_report_ref。FactVersion.source_ref/source_context_ref与ObservationGroupMember承担来源追溯。HMAC是敏感伪名数据，只能由M02内部代码访问，禁止出现在M04/M17 DTO、普通日志、模型上下文、Issue和合成金标。

新增成员模型：

~~~python
class M02ObservationGroupMember(Contract):
    contract_kind: Literal["M02_OBSERVATION_GROUP_MEMBER"] = "M02_OBSERVATION_GROUP_MEMBER"
    tenant_id: UUID
    subject_person_id: UUID
    observation_group_ref: UUID
    grouping_rule_version: OpaqueValue
    fact_version_id: UUID
    assigned_by_actor_ref: OpaqueValue
    assigned_at: AwareDatetime
~~~

#### C. 将LLM草案和M04最终Proposal分离

新增模型M04PathwayHypothesisDraft，它才是LLM可以提交的窄输入：

~~~python
class M04PathwayHypothesisDraft(Contract):
    contract_kind: Literal["M04_PATHWAY_HYPOTHESIS_DRAFT"] = "M04_PATHWAY_HYPOTHESIS_DRAFT"
    pathway_code: OpaqueValue
    evidence_version_refs: tuple[UUID, ...] = Field(min_length=1)
    proposed_abnormality_severity: Literal["MILD", "SIGNIFICANT", "UNKNOWN"]
    proposed_confidence_band: Literal["MECHANISM_ONLY", "LOW", "MODERATE", "HIGH"]
    alternative_explanation_refs: tuple[OpaqueValue, ...] = Field(min_length=1)
~~~

proposed_confidence_band只是模型建议，不是最终置信等级。M04服务必须重新检查FactVersion、M02分组、M16路径、M08规则及证据等级。

修改M04PathwayHypothesisProposal：
- 删除LLM可输入的graph_path_edge_refs权威数组。
- 新增knowledge_release_ref、graph_release_ref、path_query_invocation_id、selected_path_indexes。
- 新增observation_group_rule_version、observation_group_rule_sha256、observation_group_verification_state、observation_group_refs。
- independent_observation_groups改为允许0；它是M04服务根据已验证关系行计算的输出字段。
- M04最终Proposal只能由受控服务构造，不能直接把M04PathwayHypothesisDraft反序列化成最终Proposal。
selected_path_indexes是从m04_pathway_assessment_edges.path_index集合派生的响应投影，不在SQL assessment表中另存一份数组；这样不会出现数组与规范化边行双写不一致。

目标字段片段：

~~~python
knowledge_release_ref: OpaqueValue
graph_release_ref: OpaqueValue
path_query_invocation_id: UUID
selected_path_indexes: tuple[Annotated[int, Field(ge=0)], ...] = Field(min_length=1)

observation_group_rule_version: OpaqueValue | None = None
observation_group_rule_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None
observation_group_verification_state: Literal[
    "VERIFIED", "UNVERIFIED", "NOT_EVALUATED",
] = "NOT_EVALUATED"
observation_group_refs: tuple[OpaqueValue, ...] = ()
independent_observation_groups: Annotated[int, Field(ge=0)] = 0
~~~

模型级校验：
1. 非VERIFIED时group refs必须为空、计数必须为0、rule version/hash不得被伪造为已验证值。
2. VERIFIED时rule version/hash必须存在，group refs去重后至少1个，计数必须等于distinct group refs数量。
3. HIGH必须同时满足VERIFIED、计数≥2、abnormality_severity=SIGNIFICANT。
4. 现有EVIDENCE_TIER_C、Grade和补充剂门禁全部保留。
5. 上述Pydantic校验只检查结构；是否真实存在M02成员关系必须由M04受控服务和数据库延迟约束验证。

**不使用computed_field的原因：** 当前export_json_schema()通过TypeAdapter(CoreContract).json_schema()生成默认验证Schema；现有AST审计器只统计AnnAssign模型字段。把independent_observation_groups改成property/computed_field可能造成验证Schema与字段Crosswalk漏项。这里采用“LLM Draft不含计数、M04服务生成Final Proposal”的边界，不依赖computed_field。

新增关联DTO：

~~~python
class M04PathwayAssessmentObservationGroup(Contract):
    contract_kind: Literal["M04_PATHWAY_ASSESSMENT_OBSERVATION_GROUP"] = "M04_PATHWAY_ASSESSMENT_OBSERVATION_GROUP"
    tenant_id: UUID
    subject_person_id: UUID
    hypothesis_id: UUID
    hypothesis_version: Annotated[int, Field(ge=1)]
    grouping_rule_version: OpaqueValue
    grouping_rule_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    observation_group_ref: UUID


class M04PathwayAssessmentEdge(Contract):
    contract_kind: Literal["M04_PATHWAY_ASSESSMENT_EDGE"] = "M04_PATHWAY_ASSESSMENT_EDGE"
    tenant_id: UUID
    subject_person_id: UUID
    hypothesis_id: UUID
    hypothesis_version: Annotated[int, Field(ge=1)]
    graph_release_ref: OpaqueValue
    path_index: Annotated[int, Field(ge=0)]
    edge_position: Annotated[int, Field(ge=1)]
    edge_id: UUID
    from_node_id: UUID
    to_node_id: UUID
~~~

#### D. M16路径DTO和双Release

M16PathQuery现有release_ref字段暂时保留，唯一语义固定为graph_release_ref；SQL参数$2仍映射到m16_kg_edges.release_ref。不能把它解释成knowledge_release_ref。

新增：

~~~python
class M16PathQueryPath(Contract):
    path_index: Annotated[int, Field(ge=0)]
    node_ids: tuple[UUID, ...] = Field(min_length=2)
    edge_ids: tuple[UUID, ...] = Field(min_length=1)
    depth: Annotated[int, Field(ge=1)]

    @model_validator(mode="after")
    def path_shape(self):
        if len(self.node_ids) != len(self.edge_ids) + 1:
            raise ValueError("PATH_NODE_EDGE_ARITY_MISMATCH")
        if self.depth != len(self.edge_ids):
            raise ValueError("PATH_DEPTH_MISMATCH")
        return self


class M16PathQueryResult(Contract):
    contract_kind: Literal["M16_PATH_QUERY_RESULT"] = "M16_PATH_QUERY_RESULT"
    tenant_id: UUID
    request_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    graph_release_ref: OpaqueValue
    start_node_code: OpaqueValue
    pathway_code: Literal[
        "ONE_CARBON", "TCA_ENERGY", "BIOTRANSFORMATION",
        "TRYPTOPHAN", "GUT_BRAIN", "ENDOCRINE",
    ]
    direction: Literal["UPSTREAM", "DOWNSTREAM"]
    allowed_relations: tuple[OpaqueValue, ...]
    max_depth: Annotated[int, Field(ge=1, le=6)]
    max_rows: Annotated[int, Field(ge=1, le=200)]
    max_frontier: Annotated[int, Field(ge=1, le=1000)]
    max_expansions: Annotated[int, Field(ge=1, le=5000)]
    statement_timeout_ms: Annotated[int, Field(ge=1, le=1500)]
    include_action_constraints: bool = False
    status: Literal[
        "OK_WITHIN_BOUNDED_SCOPE", "TRUNCATED",
        "NOT_FOUND", "WAIT_RELEASE", "ERROR",
    ]
    paths: tuple[M16PathQueryPath, ...] = ()
    truncation_reason_code: OpaqueValue | None = None
    algorithm_version: OpaqueValue
    sql_contract_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    executed_at: AwareDatetime
    result_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    clinical_completeness_claim: Literal[False] = False
~~~

Result模型的附加校验：
- paths按path_index严格递增、从0开始且不得重复。
- NOT_FOUND必须paths为空；OK_WITHIN_BOUNDED_SCOPE必须至少有一条path。
- WAIT_RELEASE/ERROR不得带可供临床推理使用的paths。
- TRUNCATED可以携带有界部分路径，但必须有truncation_reason_code，不能用于完整通路结论或HIGH。
- clinical_completeness_claim恒为false。

M16RetrievalReceipt新增knowledge_release_ref与graph_release_ref；原release_ref仅作为knowledge_release_ref过渡别名，model_validator强制两者相等。M16RetrievalRequest现有双Release字段不删除。

目标校验片段：

~~~python
knowledge_release_ref: OpaqueValue
graph_release_ref: OpaqueValue
release_ref: OpaqueValue  # 旧字段只作knowledge_release_ref别名

@model_validator(mode="after")
def release_pair_consistency(self):
    if self.release_ref != self.knowledge_release_ref:
        raise ValueError("RELEASE_ALIAS_MISMATCH")
    if any(hit.release_ref != self.knowledge_release_ref for hit in self.hits):
        raise ValueError("HIT_KNOWLEDGE_RELEASE_MISMATCH")
    return self
~~~

M16PathQueryResult还必须回显statement_timeout_ms和include_action_constraints；request_sha256覆盖这两个字段，避免相同Hash对应不同执行预算或约束开关。
request_sha256规范化时必须将allowed_relations排序并去重；tenant_id取已认证上下文，不接受LLM传入。graph_release_ref来自M16PathQuery.release_ref，不能来自知识Release字段。

公共CoreContract Union新增4个顶层合同模型：M04PathwayHypothesisDraft、M04PathwayAssessmentObservationGroup、M04PathwayAssessmentEdge、M16PathQueryResult。M16PathQueryPath作为M16PathQueryResult的嵌套模型进入公共JSON Schema $defs。M02ObservationGroup和M02ObservationGroupMember作为M02内部专用模型单独登记、单独生成内部Schema，不进入公共Union。Manifest模型定义新增7项，但必须分别统计公共Union与模块内部模型。

### 11.2 core_contracts.schema.json：只生成、不手改

Before：94个Manifest模型、1,111个Schema字段；M04 Proposal要求independent_observation_groups≥1，且包含graph_path_edge_refs。

After：
- Manifest与CoreContract Union及JSON Schema $defs必须包含101个模型。
- FactVersion增加source_context_kind，默认UNKNOWN。
- M04 Proposal增加分组、双Release和Invocation字段；independent_observation_groups最小值为0；graph_path_edge_refs不再是权威输入。
- M16RetrievalReceipt出现knowledge_release_ref、graph_release_ref及release_ref等值校验。
- 新增7个模型的$defs。
- 全部字段数以运行生成器后的真实结果为准，不得提前猜测。

generate_contracts.py不只是生成JSON Schema，还会重写core_contracts.sql中的GENERATED PEV GUARD。因此获批后只能在隔离副本运行：
1. 先备份当时P1的core_schemas.py、core_contracts.sql、core_contracts.schema.json。
2. 修改core_schemas.py。
3. 在副本运行generate_contracts.py。
4. 比较PEV GUARD块SHA；本次没有PEV_EDGES变更，生成器不得引入非预期PEV差异。
5. 检查Schema $defs、Manifest.models、AST字段审计三者完全一致。
6. 通过后才把生成结果纳入候选补丁；禁止手工编辑core_contracts.schema.json。

### 11.3 core_contracts.sql：字段、外键、调用门禁

#### A. FactVersion来源类型

Before：

~~~sql
metric_code text NOT NULL, source_ref text NOT NULL, source_context_ref text NOT NULL,
source_tier text NOT NULL CHECK(source_tier IN (...)),
~~~

After：

~~~sql
metric_code text NOT NULL,
source_ref text NOT NULL,
source_context_ref text NOT NULL,
source_context_kind text NOT NULL DEFAULT 'UNKNOWN'
 CHECK(source_context_kind IN (
  'REPORT_FIELD','SPECIMEN','COLLECTION_EVENT','DEVICE_SESSION',
  'SELF_REPORTED_EVENT','OTHER_VERIFIED','UNKNOWN'
 )),
source_tier text NOT NULL CHECK(source_tier IN (...)),
~~~

不允许通过SQL迁移把历史UNKNOWN批量改成SPECIMEN或COLLECTION_EVENT。

#### B. M04 Pathway Assessment表

Before核心字段：

~~~sql
pathway_code text NOT NULL,
knowledge_release_ref text NOT NULL,
graph_path_edge_refs uuid[] NOT NULL CHECK(cardinality(graph_path_edge_refs)>0),
retrieval_receipt_ref text NOT NULL,
...
independent_observation_groups integer NOT NULL CHECK(independent_observation_groups>0),
~~~

After核心字段：

~~~sql
pathway_code text NOT NULL,
knowledge_release_ref text NOT NULL,
graph_release_ref text NOT NULL,
path_query_invocation_id uuid NOT NULL,
retrieval_receipt_ref text NOT NULL,
observation_group_rule_version text,
observation_group_rule_sha256 text
 CHECK(observation_group_rule_sha256 IS NULL OR observation_group_rule_sha256~'^[0-9a-f]{64}$'),
observation_group_verification_state text NOT NULL DEFAULT 'NOT_EVALUATED'
 CHECK(observation_group_verification_state IN ('VERIFIED','UNVERIFIED','NOT_EVALUATED')),
independent_observation_groups integer NOT NULL DEFAULT 0
 CHECK(independent_observation_groups>=0),
...
FOREIGN KEY(tenant_id,knowledge_release_ref)
 REFERENCES fm_v14.m16_knowledge_releases(tenant_id,release_ref),
FOREIGN KEY(tenant_id,graph_release_ref)
 REFERENCES fm_v14.m16_knowledge_releases(tenant_id,release_ref),
FOREIGN KEY(tenant_id,path_query_invocation_id)
 REFERENCES fm_v14.m04_tool_invocations(tenant_id,invocation_id),
UNIQUE(tenant_id,hypothesis_id,hypothesis_version,subject_person_id,graph_release_ref),
UNIQUE(tenant_id,hypothesis_id,hypothesis_version,subject_person_id,
       observation_group_rule_version,observation_group_rule_sha256),
CHECK(
 confidence_band<>'HIGH'
 OR (
  observation_group_verification_state='VERIFIED'
  AND independent_observation_groups>=2
  AND abnormality_severity='SIGNIFICANT'
 )
),
CHECK(
 (observation_group_verification_state='VERIFIED'
  AND observation_group_rule_version IS NOT NULL
  AND observation_group_rule_sha256 IS NOT NULL
  AND independent_observation_groups>=1)
 OR
 (observation_group_verification_state<>'VERIFIED'
  AND observation_group_rule_version IS NULL
  AND observation_group_rule_sha256 IS NULL
  AND independent_observation_groups=0)
)
~~~

说明：
- 删除graph_path_edge_refs权威数组，不做双写。
- path_query_invocation_id只指向M04自己的调用账本；不能直接指向M05 Receipt或M16结果工件。
- knowledge_release_ref必须属于父ClinicalHypothesis.knowledge_release_refs；这是跨表条件，由M04 BEFORE INSERT受控触发器检查。
- Invocation必须同tenant、同subject、同hypothesis task、tool_name=M16_PATH_QUERY、external_state=SUCCEEDED且receipt_ref非空；由M04 BEFORE INSERT触发器检查。
- FK保证Invocation存在；触发器负责FK无法表达的subject/task/tool/state语义。
- 结果工件与M05 result_hash/result_ref的一致性由M17 Review Port独立核对，不能仅靠数据库FK声称闭环。
- independent_observation_groups是缓存输出，不是权威输入；延迟约束触发器核对其与关联行数量一致。

#### C. M16边端点复合引用

在m16_kg_edges现有主键(tenant_id,release_ref,edge_id)之外增加：

~~~sql
UNIQUE(tenant_id,release_ref,edge_id,from_node_id,to_node_id)
~~~

这允许M04规范化边关系通过同一graph_release_ref和edge_id绑定实际from/to节点，防止只存UUID数组却无法验证节点连续性。

#### D. M04调用与分组校验触发器

新增m04_pathway_assessment_guard()：
1. 按tenant、subject、hypothesis_id、hypothesis_version读取父m04_clinical_hypotheses。
2. 检查knowledge_release_ref属于父记录knowledge_release_refs。
3. 检查path_query_invocation_id在m04_tool_invocations中属于同一tenant、subject和父hypothesis.task_id。
4. 检查tool_name=M16_PATH_QUERY、external_state=SUCCEEDED、receipt_ref非空。
5. 任一不满足抛出明确异常码，拒绝插入assessment。

新增DEFERRABLE INITIALLY DEFERRED的m04_pathway_group_consistency_guard()：
触发器实际校验必须使用同一事务快照，并在M04 assessment写入后、所有group关系行插入后延迟执行；不得把仅存在于Proposal JSON中的group refs当成数据库成员证据。
- VERIFIED时，关联组行数必须等于independent_observation_groups。
- 每个m04_hypothesis_evidence.fact_version_id必须能按同一grouping_rule_version映射到一个M02已验证group/member。
- M04关联group集合必须与从M02 member/group重算的集合相等。
- 非VERIFIED状态不允许关联组行、不允许非零计数、不允许HIGH。
- 任一跨tenant、跨subject、规则hash不一致、事实缺组、组不属于本hypothesis evidence或计数篡改均拒绝事务提交。

### 11.4 deep_patch_extensions.fragment.sql：M02 group/member及镜像校准

当前P1基线核对发现：fragment与core_contracts.sql内嵌块只有两处内容差异，不能假称已经字节一致。

获批补丁首先把fragment中的：
1. GRANT SELECT ON fm_v14.m01_consents,fm_v14.m01_authorization_barriers ... 改为只授予现存的m01_authorization_barriers；AUTH03仍处于BLOCKED_BASELINE，不能重新引入m01_consents。
2. 删除delivery_grade说明注释这一行非执行注释，使fragment与core内嵌块相同。

然后在现有m02_panel_groups定义之后追加以下候选DDL：

~~~sql
CREATE TABLE fm_v14.m02_observation_groups (
 tenant_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 observation_group_ref uuid NOT NULL,
 grouping_rule_version text NOT NULL,
 grouping_rule_sha256 text NOT NULL CHECK(grouping_rule_sha256~'^[0-9a-f]{64}$'),
 grouping_basis text NOT NULL CHECK(grouping_basis IN
  ('COLLECTION_EVENT_REF','SPECIMEN_REF','VERIFIED_SOURCE_CONTEXT')),
 source_identity_hmac text NOT NULL CHECK(source_identity_hmac~'^[0-9a-f]{64}$'),
 source_identity_key_version text NOT NULL,
 verified_by_actor_ref text NOT NULL,
 verified_at timestamptz NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,subject_person_id,observation_group_ref,grouping_rule_version),
 UNIQUE(tenant_id,subject_person_id,grouping_rule_version,
        grouping_basis,source_identity_key_version,source_identity_hmac),
 UNIQUE(tenant_id,subject_person_id,observation_group_ref,
        grouping_rule_version,grouping_rule_sha256),
 FOREIGN KEY(tenant_id,subject_person_id)
  REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

CREATE TABLE fm_v14.m02_observation_group_members (
 tenant_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 observation_group_ref uuid NOT NULL,
 grouping_rule_version text NOT NULL,
 fact_version_id uuid NOT NULL,
 assigned_by_actor_ref text NOT NULL,
 assigned_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,subject_person_id,observation_group_ref,
             grouping_rule_version,fact_version_id),
 UNIQUE(tenant_id,subject_person_id,grouping_rule_version,fact_version_id),
 FOREIGN KEY(tenant_id,subject_person_id,observation_group_ref,grouping_rule_version)
  REFERENCES fm_v14.m02_observation_groups
   (tenant_id,subject_person_id,observation_group_ref,grouping_rule_version),
 FOREIGN KEY(tenant_id,fact_version_id,subject_person_id)
  REFERENCES fm_v14.m02_health_facts
   (tenant_id,fact_version_id,subject_person_id)
);
~~~

新增m02_observation_group_rule_guard() BEFORE INSERT触发器：
advisory lock键必须显式规范化为hashtextextended(NEW.tenant_id::text || ':' || NEW.grouping_rule_version,0)，禁止依赖uuid与text的隐式拼接转换。
- 使用pg_advisory_xact_lock(hashtextextended(tenant_id || grouping_rule_version,0))串行化同tenant、同rule version的写入。
- 检查已有同tenant、同grouping_rule_version的记录，其grouping_rule_sha256和source_identity_key_version必须与新记录完全一致。
- 不一致抛出OBSERVATION_GROUP_RULE_VERSION_COLLISION。
- HMAC key rotation必须升级grouping_rule_version；同一rule version不得混用key version或算法配置。

两个M02表均要求：
- UPDATE/DELETE由append_only触发器拒绝。
- ENABLE ROW LEVEL SECURITY + FORCE ROW LEVEL SECURITY。
- SELECT策略按has_scope(tenant_id,subject_person_id,'HEALTH_READ')。
- INSERT策略只授予fm_v14_m02并要求FACT_WRITE。
- M02拥有完整SELECT/INSERT。
- M04/M17仅列级SELECT：tenant_id、subject_person_id、observation_group_ref、grouping_rule_version、grouping_rule_sha256、grouping_basis、source_identity_key_version、verified_by_actor_ref、verified_at、created_at，以及member表的fact_version_id/assigned_at。
- 不向M04/M17授予source_identity_hmac列权限；不保存source_identity_ref或原始标本号。

**M04关联表放置位置：** m04_pathway_hypothesis_assessments在core_contracts.sql中先创建；M02 group/member由fragment内嵌到core_contracts.sql后创建。因此m04_pathway_assessment_observation_groups必须放在fragment执行之后、PEV GUARD之前，避免引用尚未创建的M02 group表。

m04_pathway_assessment_observation_groups：
- 字段：tenant_id、subject_person_id、hypothesis_id、hypothesis_version、grouping_rule_version、grouping_rule_sha256、observation_group_ref。
- PK：(tenant_id,hypothesis_id,hypothesis_version,observation_group_ref)。
- FK绑定M04 assessment的tenant/subject/hypothesis/version/rule version/hash。
- FK绑定M02 group的tenant/subject/group/rule version/hash。
- M04拥有SELECT/INSERT；M17只拥有subject-scoped列级SELECT。
- append-only、RLS；M04 INSERT要求HYPOTHESIS_WRITE，SELECT要求HEALTH_READ。

m04_pathway_assessment_edges：
- 字段：tenant_id、subject_person_id、hypothesis_id、hypothesis_version、graph_release_ref、path_index、edge_position、edge_id、from_node_id、to_node_id。
- PK：(tenant_id,hypothesis_id,hypothesis_version,path_index,edge_position)。
- FK绑定M04 assessment的tenant/subject/hypothesis/version/graph_release_ref。
- FK绑定m16_kg_edges(tenant_id,release_ref,edge_id,from_node_id,to_node_id)。
- path_index>=0，edge_position>=1。
- DEFERRABLE约束触发器检查每条path的edge_position从1连续递增，且前一条edge.to_node_id等于后一条edge.from_node_id。
- M04拥有SELECT/INSERT；M17只拥有subject-scoped列级SELECT。
- 不再把graph_path_edge_refs作为权威数组写入。

最终同步测试：
- fragment规范化后必须完整出现在core_contracts.sql中，且恰好一次。
- 内嵌块必须位于BEGIN GENERATED PEV GUARD之前。
- 任何差异都FAIL，不允许手工忽略。
- 不得重跑apply_deep_patches.py；它不是可重复生成器。


### 11.5 core_contracts.sql：M04关联表、约束触发器和M17最小读取链

#### A. M04观察组关联表目标DDL

该表放在deep_patch_extensions.fragment.sql内嵌块之后、PEV GUARD之前：

~~~sql
CREATE TABLE fm_v14.m04_pathway_assessment_observation_groups (
 tenant_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 hypothesis_id uuid NOT NULL,
 hypothesis_version bigint NOT NULL,
 grouping_rule_version text NOT NULL,
 grouping_rule_sha256 text NOT NULL CHECK(grouping_rule_sha256~'^[0-9a-f]{64}$'),
 observation_group_ref uuid NOT NULL,
 PRIMARY KEY(tenant_id,hypothesis_id,hypothesis_version,observation_group_ref),
 FOREIGN KEY(tenant_id,hypothesis_id,hypothesis_version,subject_person_id,
             grouping_rule_version,grouping_rule_sha256)
  REFERENCES fm_v14.m04_pathway_hypothesis_assessments
    (tenant_id,hypothesis_id,hypothesis_version,subject_person_id,
    observation_group_rule_version,observation_group_rule_sha256),
 FOREIGN KEY(tenant_id,subject_person_id,observation_group_ref,
             grouping_rule_version,grouping_rule_sha256)
  REFERENCES fm_v14.m02_observation_groups
   (tenant_id,subject_person_id,observation_group_ref,
    grouping_rule_version,grouping_rule_sha256)
);
~~~

M04PathwayHypothesisProposal的observation_group_refs和selected_path_indexes均是服务端结果投影；数据库权威关系分别是m04_pathway_assessment_observation_groups行和m04_pathway_assessment_edges行，不再额外维护第二份UUID数组。

#### B. M04路径边关联表目标DDL

~~~sql
CREATE TABLE fm_v14.m04_pathway_assessment_edges (
 tenant_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 hypothesis_id uuid NOT NULL,
 hypothesis_version bigint NOT NULL,
 graph_release_ref text NOT NULL,
 path_index integer NOT NULL CHECK(path_index>=0),
 edge_position integer NOT NULL CHECK(edge_position>=1),
 edge_id uuid NOT NULL,
 from_node_id uuid NOT NULL,
 to_node_id uuid NOT NULL,
 PRIMARY KEY(tenant_id,hypothesis_id,hypothesis_version,path_index,edge_position),
 FOREIGN KEY(tenant_id,hypothesis_id,hypothesis_version,subject_person_id,graph_release_ref)
  REFERENCES fm_v14.m04_pathway_hypothesis_assessments
    (tenant_id,hypothesis_id,hypothesis_version,subject_person_id,graph_release_ref)
 FOREIGN KEY(tenant_id,graph_release_ref,edge_id,from_node_id,to_node_id)
  REFERENCES fm_v14.m16_kg_edges
   (tenant_id,release_ref,edge_id,from_node_id,to_node_id)
);
~~~

在m16_kg_edges新增endpoint复合UNIQUE后，上述FK保证每条M04边引用确实属于该graph_release_ref，且from/to端点与M16权威图边一致。

新增DEFERRABLE INITIALLY DEFERRED的m04_pathway_edge_chain_guard()：
- 按tenant、hypothesis、version、path_index分组。
- 每条path的edge_position必须从1开始连续递增，不允许缺号。
- 按edge_position排序后，上一条to_node_id必须等于下一条from_node_id。
- 同一路径不允许重复edge_id；同一edge可在不同path_index中重复出现。
- 触发器在事务提交时核验，允许同一事务先插入assessment、再批量插入边行。
- M16PathQueryResult的path_index/node_ids/edge_ids还须由M17通过结果Review Port独立复核；SQL连续性检查不能替代M17重放。

#### C. M02 group/member表RLS与列权限目标片段

~~~sql
ALTER TABLE fm_v14.m02_observation_groups ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_observation_groups FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_observation_group_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_observation_group_members FORCE ROW LEVEL SECURITY;

CREATE POLICY observation_groups_read ON fm_v14.m02_observation_groups
 FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY observation_groups_insert ON fm_v14.m02_observation_groups
 FOR INSERT TO fm_v14_m02
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));

CREATE POLICY observation_group_members_read ON fm_v14.m02_observation_group_members
 FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY observation_group_members_insert ON fm_v14.m02_observation_group_members
 FOR INSERT TO fm_v14_m02
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));

CREATE TRIGGER observation_groups_immutable
 BEFORE UPDATE OR DELETE ON fm_v14.m02_observation_groups
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE TRIGGER observation_group_members_immutable
 BEFORE UPDATE OR DELETE ON fm_v14.m02_observation_group_members
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();

REVOKE ALL ON fm_v14.m02_observation_groups,
              fm_v14.m02_observation_group_members FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_observation_groups,
                       fm_v14.m02_observation_group_members TO fm_v14_m02;

GRANT SELECT (
 tenant_id,subject_person_id,observation_group_ref,grouping_rule_version,
 grouping_rule_sha256,grouping_basis,source_identity_key_version,
 verified_by_actor_ref,verified_at,created_at
) ON fm_v14.m02_observation_groups TO fm_v14_m04,fm_v14_m17;

GRANT SELECT (
 tenant_id,subject_person_id,observation_group_ref,grouping_rule_version,
 fact_version_id,assigned_by_actor_ref,assigned_at
) ON fm_v14.m02_observation_group_members TO fm_v14_m04,fm_v14_m17;
~~~

source_identity_hmac不在任何M04/M17列级GRANT中。PostgreSQL列级SELECT与现有FORCE RLS共同生效；不得另外授予M04/M17整表SELECT。

#### D. M04关系表RLS与权限

两个M04关联表均要求ENABLE/FORCE RLS、append_only触发器和以下策略语义：
- SELECT：has_scope(tenant_id,subject_person_id,'HEALTH_READ')。
- INSERT：仅fm_v14_m04，且has_scope(...,'HYPOTHESIS_WRITE')。
- UPDATE/DELETE：append_only拒绝。
- M04拥有SELECT/INSERT。
- M17只获subject-scoped列级SELECT。

M04路径assessment本体保留现有assessment_read/assessment_insert策略；在原M04角色授权之外新增M17列级SELECT，不增加全表权限。

#### E. M04受控写入触发器的准确查询条件

m04_pathway_assessment_guard()读取父假设：

~~~sql
SELECT task_id,knowledge_release_refs
INTO parent_task_id,parent_release_refs
FROM fm_v14.m04_clinical_hypotheses
WHERE tenant_id=NEW.tenant_id
  AND subject_person_id=NEW.subject_person_id
  AND hypothesis_id=NEW.hypothesis_id
  AND hypothesis_version=NEW.hypothesis_version;
~~~

以下任一条件不满足即拒绝：
- 父假设不存在；
- NEW.knowledge_release_ref不属于parent_release_refs；
- 找不到同时满足tenant_id、subject_person_id、parent_task_id、path_query_invocation_id的m04_tool_invocations；
- tool_name不是M16_PATH_QUERY；
- external_state不是SUCCEEDED；
- receipt_ref为空或空字符串。

数据库触发器不能读取尚未获P0B-10批准的M16结果工件；因此graph_release_ref、request_sha256、result_sha256与M05 result_ref的端到端匹配仍由M04受控Port和M17 Review Port核验。

#### F. M17列级读取授权

P1当前m04_clinical_hypotheses、m04_hypothesis_evidence、m04_tool_invocations和m04_pathway_hypothesis_assessments没有授予M17完整读取链。新增：

~~~sql
GRANT SELECT (
 tenant_id,subject_person_id,hypothesis_id,task_id,hypothesis_version,
 hypothesis_code,status,knowledge_release_refs,rule_release_ref,created_at
) ON fm_v14.m04_clinical_hypotheses TO fm_v14_m17;

GRANT SELECT (
 tenant_id,subject_person_id,hypothesis_id,hypothesis_version,fact_version_id
) ON fm_v14.m04_hypothesis_evidence TO fm_v14_m17;

GRANT SELECT (
 tenant_id,subject_person_id,invocation_id,task_id,turn_id,node_ref,
 tool_name,tool_version,canonical_args_hash,receipt_ref,external_state
) ON fm_v14.m04_tool_invocations TO fm_v14_m17;

GRANT SELECT (
 tenant_id,subject_person_id,hypothesis_id,hypothesis_version,pathway_code,
 knowledge_release_ref,graph_release_ref,path_query_invocation_id,
 retrieval_receipt_ref,m07_ratio_receipt_refs,m08_rule_eval_receipt_ref,
 evidence_tier,grade_level,independent_observation_groups,
 observation_group_rule_version,observation_group_rule_sha256,
 observation_group_verification_state,abnormality_severity,
 confidence_band,intervention_target,alternative_explanation_refs,is_diagnosis
) ON fm_v14.m04_pathway_hypothesis_assessments TO fm_v14_m17;
~~~

M17对两个新M04关联表也只获subject-scoped列级SELECT。现有runtime_read、assessment_read和M02 HEALTH_READ RLS继续生效；不得创建BYPASSRLS角色或SECURITY DEFINER宽权限读取函数。

~~~sql
GRANT SELECT (
 tenant_id,subject_person_id,hypothesis_id,hypothesis_version,
 grouping_rule_version,grouping_rule_sha256,observation_group_ref
) ON fm_v14.m04_pathway_assessment_observation_groups TO fm_v14_m17;

GRANT SELECT (
 tenant_id,subject_person_id,hypothesis_id,hypothesis_version,
 graph_release_ref,path_index,edge_position,edge_id,from_node_id,to_node_id
) ON fm_v14.m04_pathway_assessment_edges TO fm_v14_m17;
~~~

### 11.6 m16_release_queryable：生产门禁不变、合成查询单独开放

新增函数只用于图节点/边受控查询：

~~~sql
CREATE FUNCTION fm_v14.m16_release_queryable(t uuid,r text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY INVOKER
SET search_path=pg_catalog,fm_v14 AS $$
 SELECT CASE
  WHEN t IS DISTINCT FROM fm_v14.ctx_tenant() THEN false
  WHEN fm_v14.m16_release_active(t,r) THEN true
  ELSE
   current_database() ~ '^fm_v14_synthetic_[a-z0-9_]+$'
   AND current_setting('fm_v14.synthetic_switch',true)='on'
   AND current_user IN ('fm_v14_m04','fm_v14_m16')
   AND EXISTS(
    SELECT 1
    FROM fm_v14.m16_knowledge_releases k
    JOIN fm_v14.m16_release_seals s
      ON s.tenant_id=k.tenant_id AND s.release_ref=k.release_ref
    WHERE k.tenant_id=t AND k.release_ref=r
      AND k.environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY'
      AND k.approval_status='SYNTHETIC_TEST_FIXTURE'
      AND NOT k.enabled
      AND k.valid_from<=statement_timestamp()
      AND statement_timestamp()<k.valid_until
      AND NOT EXISTS(
       SELECT 1 FROM fm_v14.m16_release_revocations v
       WHERE v.tenant_id=t AND v.release_ref=r
      )
   )
 END
$$;

REVOKE ALL ON FUNCTION fm_v14.m16_release_queryable(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m16_release_queryable(uuid,text)
 TO fm_v14_m04,fm_v14_m16;
~~~

m16_release_active()函数体必须逐字保持不变。仅修改两条图表策略：

~~~sql
ALTER POLICY m16_nodes_published ON fm_v14.m16_kg_nodes
 USING(fm_v14.m16_release_queryable(tenant_id,release_ref));

ALTER POLICY m16_edges_published ON fm_v14.m16_kg_edges
 USING(fm_v14.m16_release_queryable(tenant_id,release_ref));
~~~

不得修改：
- m16_kb_canonical_chunks的published策略；
- m16_rag_eligible_chunks；
- m16_kg_nodes_legacy_projection / m16_kg_edges_legacy_projection；
- m16_retrieval_extensions.sql中的embedding_guard和embedding_release_active；
- 任何生产Release审批、seal、有效期、revocation规则。

合成开关只能由PG16 Harness在事务内通过set_config('fm_v14.synthetic_switch','on',true)设置；事务结束自动清理。它不是认证凭据，仍需合成数据库名、受限current_user、tenant/RLS、synthetic fixture字段、seal、有效期和未撤回全部通过。

### 11.7 m16_recursive_path_contract.sql：确定性BFS Before/After

Before的关键缺陷：

~~~sql
bounded AS MATERIALIZED (
 SELECT * FROM walk
 LIMIT (SELECT max_expansions+1 FROM params)
)
~~~

没有ORDER BY，预算截断前的路径集合不确定。仅对selected最终排序不能修复此前已被不确定截掉的行。
**重要执行器风险：** SEARCH BREADTH FIRST生成排序键，但在递归CTE结果上ORDER BY bfs_order再LIMIT，可能要求先完整物化/排序walk，令max_expansions不再是实际计算上限。不得仅凭SQL文本认为预算已生效。获批实现必须先在PG16密集合成图上用EXPLAIN (ANALYZE,BUFFERS)证明递归执行确实受限；若需要完整排序/物化，则不得使用该CTE作为最终执行器，改用下述只读、有界PL/pgSQL层级BFS。

After目标：
1. params的Release gate改为m16_release_queryable($1,$2)。
2. walk使用PostgreSQL SEARCH BREADTH FIRST生成稳定BFS序号。
3. 按该序号取max_expansions+1行，额外一行只用于证明超预算。
4. frontier按depth统计path-state数量。
5. selected只从预算内稳定前缀输出，按BFS序号分配从0开始的path_index。
6. result_count=0才是NOT_FOUND。
7. SQL无params结果行仍由Port映射为WAIT_RELEASE/拒绝，不得映射成NOT_FOUND。

目标结构：
下列递归CTE只定义目标排序与状态语义，不代表已经批准为最终执行器；是否采用必须通过PG16 EXPLAIN证明max_expansions确实限制实际展开量。若ORDER BY触发全量物化，必须改用后文的有界PL/pgSQL执行器。

~~~sql
walk(node_id,node_path,edge_path,depth) AS (
  -- 原始root与recursive term保持tenant/release/relation/cycle过滤
  ...
)
SEARCH BREADTH FIRST BY edge_path,node_path SET bfs_order
bounded AS MATERIALIZED (
 SELECT node_id,node_path,edge_path,depth,bfs_order
 FROM walk
 ORDER BY bfs_order
 LIMIT (SELECT max_expansions+1 FROM params)
),
bounded_output AS MATERIALIZED (
 SELECT node_id,node_path,edge_path,depth,bfs_order
 FROM bounded
 ORDER BY bfs_order
 LIMIT (SELECT max_expansions FROM params)
),
frontier AS (
 SELECT depth,count(*) AS cnt
 FROM bounded
 GROUP BY depth
),
stats AS (
 SELECT count(*) AS discovered_states,
        count(*) FILTER(WHERE depth>0) AS result_count,
        coalesce((SELECT max(cnt) FROM frontier),0) AS max_frontier_seen
 FROM bounded
),
selected AS (
 SELECT row_number() OVER(ORDER BY bfs_order)-1 AS path_index,
        node_path,edge_path,depth
 FROM bounded_output
 WHERE depth>0
 ORDER BY bfs_order
 LIMIT (SELECT max_rows FROM params)
)
~~~

最终状态优先级：
- discovered_states > max_expansions：TRUNCATED / MAX_EXPANSIONS。
- result_count > max_rows：TRUNCATED / MAX_ROWS。
- max_frontier_seen > max_frontier：TRUNCATED / MAX_FRONTIER。
- result_count=0：NOT_FOUND。
- 其他情况：OK_WITHIN_BOUNDED_SCOPE。

SQL结果适配器必须把node_path/edge_path映射为M16PathQueryPath.node_ids/edge_ids；path_index稳定从0开始。TRUNCATED必须输出明确原因码。statement_timeout取消时产生ERROR/timeout执行回执，不产生NOT_FOUND或CLEAR。

**预算定义：**

**优先执行器合同（推荐）：** 新增M16-owned的只读函数fm_v14.m16_path_query_bounded(...)，LANGUAGE plpgsql STABLE SECURITY INVOKER，固定search_path；只使用内存数组/JSONB保存当前frontier和next_frontier，不创建临时表、不写数据库。函数每层按父path的(edge_ids,node_ids)稳定顺序遍历，每个父节点的出边按edge_id、next_node_id排序；每层形成完整next_frontier后再进入下一层。这样BFS顺序可重放，max_expansions可在生成下一条path-state前硬停止，max_frontier可按层计数，max_rows可限制结果数组。函数返回status、paths、truncation_reason_code、discovered_states、max_frontier_seen；外层M16适配器补齐tenant、hash、Release和时间字段。

建议函数签名：

~~~sql
-- 接口签名示意，省略函数体；不得把此片段当作可直接执行的DDL。
CREATE FUNCTION fm_v14.m16_path_query_bounded(
 t uuid, r text, start_node_code text, pathway_code text,
 direction text, allowed_relations text[],
 max_depth integer, max_rows integer, max_frontier integer,
 max_expansions integer, include_action_constraints boolean
) RETURNS jsonb
LANGUAGE plpgsql STABLE SECURITY INVOKER
SET search_path=pg_catalog,fm_v14;
~~~

算法伪代码必须固定为：
1. 校验t=ctx_tenant()且m16_release_queryable(t,r)为true。
2. 找到root node；不存在返回NOT_FOUND。
3. frontier初始化为仅含root的depth=0状态，discovered_states=1。
4. 当前frontier按(edge_ids,node_ids)排序；每个父状态的候选出边按(edge_id,next_node_id)排序。
5. 逐层生成next_frontier；每个新状态包含完整node_ids、edge_ids和depth。
6. discovered_states允许暂时达到max_expansions+1作为超限哨兵；最终paths只输出前max_expansions个状态。
7. 每层记录frontier count；结果路径数只计算depth>0。
8. 状态优先级固定为MAX_EXPANSIONS、MAX_ROWS、MAX_FRONTIER、NOT_FOUND、OK_WITHIN_BOUNDED_SCOPE。
9. 所有排序、状态与Python参考实现使用相同的UUID规范化和比较规则。

- 该函数不得使用TEMP TABLE、INSERT/UPDATE或SECURITY DEFINER，必须能在现有READ ONLY事务内执行。
- 如果采用此函数，m16_recursive_path_contract.sql改为调用该函数；递归CTE保留为参考实现/对照测试，不作为线上预算执行器。
- 函数EXECUTE只授予fm_v14_m04、fm_v14_m16；M17通过Review Port读取结果，不直接调用生产路径查询。
M17只能独立重算M04 evidence fact refs与M02 group/member关系集合，并检查group rule hash、key version、verified actor/time和M04引用一致性；由于M17不持有HMAC密钥，它不重新计算source_identity_hmac。原始来源身份真实性仍由M02受控解析器负责，不能声称M17独立验证了原始标本号。
- 若M16 Owner坚持递归CTE，必须提供PG16 EXPLAIN证据证明max_expansions确实限制数据库实际展开量；否则CR-04不得通过。

- max_expansions是发现的path-state总数上限，包含depth=0根节点。
- SQL多取一条哨兵记录只用于判定是否超限；selected不得输出哨兵记录。
- max_frontier是单个BFS depth的path-state数量上限，包含根节点层，不是整个queue长度。
- max_rows只统计depth>0的结果路径。

### 11.8 m16_m03_reference.py：Python/SQL相同算法语义

当前Python实现存在：
- 输出node_codes，而SQL输出node UUID路径；
- 成功状态为OK，而SQL为OK_WITHIN_BOUNDED_SCOPE；
- Python按整个queue长度判断max_frontier，而SQL按depth分组；
- Python的路径状态和SQL返回的状态结构不完全一致。

After必须：
1. nodes同时建立canonical_code→node_id映射，输出node_ids而不是node_codes。
2. 以BFS分层处理；当前frontier按(edge_ids,node_ids)排序，每个父状态的出边按(edge_id,next_node_id)排序。
3. max_frontier定义为单个depth的path-state数量，包含根节点层；frontier状态排序必须与SQL的edge_path,node_path一致。
4. max_expansions定义为发现的path-state总数，包含根节点；SQL的max_expansions+1哨兵与Python完全一致。
5. max_rows只计算depth>0的路径结果。
6. 统一状态名：OK_WITHIN_BOUNDED_SCOPE、TRUNCATED、NOT_FOUND、WAIT_RELEASE、ERROR。
7. 输出path_index、node_ids、edge_ids、depth，路径索引和SQL一致。
8. 节点/边输入顺序打乱后，输出路径顺序与result_sha256不变。

Canonical Hash：
- request_sha256覆盖authenticated tenant、graph_release_ref、start_node_code、pathway_code、direction、排序去重后的allowed_relations、全部预算参数和include_action_constraints。
- result_sha256覆盖request_sha256、graph_release_ref、status、稳定paths、truncation_reason_code、algorithm_version、sql_contract_sha256及clinical_completeness_claim=false。
- executed_at不进入result_sha256，避免相同输入/结果因时间戳不同产生不同Hash。
- M04 canonical_args_hash必须按同一规范化函数计算，且等于M16PathQueryResult.request_sha256。
- M05 result_hash必须等于M16PathQueryResult.result_sha256。

M16PathQueryResult的持久化工件Owner仍由P0B-10/P0B-12决定；本节不新增第二Archive或虚构M16回执表。

### 11.9 测试文件 Before/After

tests/test_p0a_python_schema_alignment.py：
- 保留Python AST、JSON Schema、Manifest三方一致性审计。
- 原94项Manifest模型定义新增7项，目标登记数为101；公共CoreContract变体数不得直接写成101，必须由实际Union成员统计。M02内部模型不进入公共Union。
- 1,111字段断言必须在生成器执行后按实际字段数更新；不准预估。
- 增加M04PathwayHypothesisDraft不含group refs/count/Release/Invocation字段的断言。
- 增加M04最终Proposal中independent_observation_groups最小值为0、HIGH必须VERIFIED的断言。
- 增加M16RetrievalReceipt.release_ref等于knowledge_release_ref的模型校验测试。
- 增加M16PathQueryResult路径节点/边数量、depth、状态与Hash字段测试。

新增静态测试tests/test_r03_contracts.py：
- source_context_kind默认UNKNOWN；REPORT_FIELD不能自动成为独立样本组。
- 同rule_version不同grouping_rule_sha256或key_version必须拒绝。
- 同fact_version同rule_version只能归属一个group。
- HMAC字段不能进入M04/M17 DTO。
- M04 Draft不能提交group计数、group refs、graph_path_edge_refs、path_query_invocation_id。
- Final Proposal的count/ref/state不一致必须拒绝。
- PathQuery的allowed_relations规范化排序去重。
- SQL/Python状态枚举和canonical hash字段一致。
- deep_patch fragment规范化后在core_contracts.sql中恰好出现一次且位于PEV GUARD前。
- Crosswalk builder连续运行两次输出相同Hash，且不改变ports/events人工签核区。

扩展现有tests/pg16_contract_regression.sql：
- 同一标本多个fact_version只能归为一个group。
- 同一报告不同标本只有身份可核验时才能分组。
- 未知来源不得创建verified group。
- 同一fact在同rule version重复归组拒绝。
- 跨tenant/subject group-member FK拒绝。
- M04 relation集合缺失、额外、重复、计数篡改、rule hash错配均在事务提交时拒绝。
- M04 invocation跨task/subject/tool、非SUCCEEDED、receipt_ref为空均拒绝。
- path edge跨release、错误endpoint、position不连续、节点不连续均拒绝。
- M17可以读取最小列，但不能读取HMAC列；不能直接SELECT未授权的M05 Archive或M16全量表。

扩展现有tests/pg16_m16_m03_regression.sql：
- 保留原跨release边拒绝、synthetic release inactive、legacy表权限、quarantine隔离等负向断言。
- 新增SYN-01至SYN-15真实SQL路径测试，必须由fm_v14_m04或fm_v14_m16受限角色在一次性合成PG16数据库执行。
- 至少建立同一synthetic release的A→B路径，调用原m16_recursive_path_contract.sql，验证node_ids/edge_ids/path_index/status。
- synthetic fixture的m16_release_active仍必须为false；只有m16_release_queryable在合成开关下为true。
- chunks、embedding、RAG view、legacy projections仍不得读取synthetic fixture。

所有PG16测试只能在新建一次性fm_v14_synthetic_*数据库中执行并ROLLBACK；不连接生产数据库、不使用真实患者数据、不招募真实用户。

### 11.10 ownership_registry.json与contract_manifest.json

Owner Registry新增4个物理对象，全部保持OWNED_CANDIDATE / NOT_APPROVED：

| object_name | module_owner | authoritative_write_owner | read_contract_owner |
|---|---|---|---|
| m02_observation_groups | M02 | M02/FACT01 | M02完整；M04/M17列级只读 |
| m02_observation_group_members | M02 | M02/FACT01 | M02完整；M04/M17列级只读 |
| m04_pathway_assessment_observation_groups | M04 | M04 | M04完整；M17 subject-scoped只读 |
| m04_pathway_assessment_edges | M04 | M04 | M04完整；M17 subject-scoped只读 |

Manifest：
- models新增7个模型。
- files更新core_schemas.py、core_contracts.schema.json、core_contracts.sql、deep_patch_extensions.fragment.sql、deep_patch_field_crosswalk.json、m16_recursive_path_contract.sql、m16_m03_reference.py、ownership_registry.json、README和相关测试文件的bytes/SHA-256。
- 新增CR候选状态R03-CR-01、R03-CR-04、R03-CR-07，全部OPEN_NOT_APPROVED。
- M02、M04、M16的production_enabled均保持false。
- 不新增m16_path_query_results物理表；M16结果工件的持久化Owner仍等待P0B-10/P0B-12。
- M04 runtime persistence extension与DEV05 worker extension保持独立，不因R03顺带改动。

### 11.11 P0A Global Crosswalk生成器的精确职责

新增build_p0a_global_contract_crosswalk.py是获批后才实施的只读源清单生成工具，不是自动审批器。

输入：
- contract_manifest.json；
- core_contracts.schema.json（公共Schema）；
- M02内部Schema生成目标（独立文件/命名空间，路径由M02 Owner批准）；
- ownership_registry.json；
- core_contracts.sql；
- deep_patch_extensions.fragment.sql；
- m04_runtime_extensions.sql；
- m00_dev05_worker_extensions.sql；
- DEV04 EventEnvelope schema；
- 当前p0a_global_contract_crosswalk.json中的人工维护区。

生成规则：
1. 公共models与公共Schema $defs逐项对应；M02内部模型与独立M02内部Schema逐项对应，禁止将内部模型混入公共Schema。
2. Registry对象和SQL物理表分别生成Object行；逻辑模型、物理表、视图不自动认定语义等价。
3. 每个Schema字段生成唯一Field行；SQL目标默认sql:OWNER_REVIEW，disposition=OWNER_DECISION，approval_status=PENDING_OWNER。
4. 不通过字段同名推断SQL语义映射。
5. 读取并保留现有ports/events分区、人工签核、evidence_ref和PENDING状态；不得重置、删除或自动批准。
6. 输入缺失、源重复、模型/Schema不一致、人工签核区无法安全保留时直接FAIL，不生成覆盖文件。
7. 同一输入运行两次，输出必须字节级相同。
8. 新增模型/物理表后自动更新源清点数，但不能把清点PASS解释为Owner批准。
9. fragment只用于与core_contracts.sql内嵌块做一致性检查，不作为第二份SQL表清单重复计数。

### 11.12 本轮工程草案验收门

本节完成后，只能认定“Before/After候选工程草案已形成”。以下项目仍是独立阻断：
- M02 Owner确认source_context_kind和分组算法。
- M04 Owner确认Final Proposal与调用账本关联。
- M16 Owner确认双Release和路径结果工件合同。
- M05/M00/M04/M16完成P0B-10/P0B-12结果存储Owner裁决。
- M17批准历史Review Port和最小读取权限。
- M00/DB Owner批准合成PG16部署门禁。
- 正式CR签核后才能修改SingleSource候选文件。
- PG16真实合成数据库正向/负向测试通过后，才能申请Codex开发准入。

未取得以上决议前，不执行DDL，不改SingleSource，不运行PG16，不合并main，不启动产品编码。



## 11.13 独立审查发现的P0级草案修正（Before/After审查补丁）

本节是对11.1—11.12的强制修订；与前文冲突时，以本节为准。它仍是候选规格，不授权SingleSource写入。

### A. M02敏感内部模型不得进入公共CoreContract Union

**原草案问题：** 11.1要求把M02ObservationGroup和M02ObservationGroupMember作为顶层模型加入CoreContract Union。M02ObservationGroup包含source_identity_hmac。即使SQL不给M04/M17列权限，公共Union仍可能使内部敏感对象进入通用JSON Schema、API反序列化、日志和模型工具可见面，形成不必要的暴露面。

**修订后的模型边界：**

| 模型 | 模型基类/注册方式 | 公共CoreContract Union | 说明 |
|---|---|---|---|
| M02ObservationGroup | M02内部专用模型，不继承公共Contract；由M02内部Schema单独校验 | 否 | 含source_identity_hmac，只允许M02受控服务构造、读取和序列化 |
| M02ObservationGroupMember | M02内部专用模型，不继承公共Contract | 否 | 仅M02写入；M04/M17通过数据库最小列视图读取 |
| M04PathwayHypothesisDraft | Contract | 是 | LLM可提交的窄输入，不含组数、组refs、Release和Invocation |
| M04PathwayAssessmentObservationGroup | Contract | 是 | 受控服务/内部Port输出的非敏感关系合同 |
| M04PathwayAssessmentEdge | Contract | 是 | 受控服务/内部Port输出的路径边关系合同 |
| M16PathQueryResult | Contract | 是 | 仅M16服务生成；调用方不得直接构造权威结果 |
| M16PathQueryPath | 嵌套Contract | 作为M16PathQueryResult的$defs | 不独立暴露写入入口 |

M02内部模型可以由独立M02InternalContract/TypeAdapter生成内部Schema，但不得加入通用CoreContract解析入口，不得注册为LLM可调用的工具参数，不得进入通用对话日志、普通事件Envelope或外部导出Schema。Manifest需新增visibility=MODULE_INTERNAL、owner=M02、public_union=false、sensitive_fields=[source_identity_hmac]等显式元数据；Crosswalk将其列为内部模型，不生成公共API Field映射。

**计数修正：** 原“94模型→101模型”只能表示Manifest登记的模型定义总数，不得继续称为公共CoreContract Union模型数。生成器必须分别输出：
- manifest_model_definition_count；
- public_core_contract_variant_count；
- module_internal_model_count；
- schema_defs_count（按实际导出Schema统计，区分公共Schema与内部Schema）。

AST/JSON Schema对齐测试分别核对公共Union与M02内部Schema；不得通过把内部模型塞进公共Union来满足模型数量对齐。

### B. 修正m04_pathway_assessment_edges的SQL语法

11.5.B原候选DDL两个FOREIGN KEY之间缺少逗号。正确目标形态：

~~~sql
 PRIMARY KEY(tenant_id,hypothesis_id,hypothesis_version,path_index,edge_position),
 FOREIGN KEY(tenant_id,hypothesis_id,hypothesis_version,subject_person_id,graph_release_ref)
  REFERENCES fm_v14.m04_pathway_hypothesis_assessments
   (tenant_id,hypothesis_id,hypothesis_version,subject_person_id,graph_release_ref),
 FOREIGN KEY(tenant_id,graph_release_ref,edge_id,from_node_id,to_node_id)
  REFERENCES fm_v14.m16_kg_edges
   (tenant_id,release_ref,edge_id,from_node_id,to_node_id)
~~~

获批前必须将完整DDL放入独立临时PG16 schema执行CREATE验证；不得只依靠字符串/正则测试。

### C. M04 assessment表的唯一键与分组规则版本

原草案建议：

~~~sql
UNIQUE(tenant_id,hypothesis_id,hypothesis_version,subject_person_id,
       observation_group_rule_version,observation_group_rule_sha256)
~~~

这条约束会限制同一hypothesis/version只能保留一个分组规则版本的assessment；如果后续需要按新规则重算，应明确采用append-only新hypothesis_version或新assessment_revision，不允许UPDATE覆盖旧评估。当前候选方案选择：**每次分组规则升级必须产生新的hypothesis_version/assessment revision**，保留旧版规则与旧结果；M04 assessment PK/UNIQUE需显式纳入assessment_revision（若现有hypothesis_version已承担不可变revision，则文档需明确一对一映射，不再新增重复revision字段）。M04 group relation PK/FK同步纳入该版本键。不得让同一assessment混用两个grouping_rule_version。

### D. M02 HMAC唯一键与同组定义一致

原M02 group表唯一键为：

~~~sql
UNIQUE(tenant_id,subject_person_id,grouping_rule_version,
       grouping_basis,source_identity_key_version,source_identity_hmac)
~~~

同时规则规定同一rule_version只能绑定唯一grouping_rule_sha256和source_identity_key_version。M02受控触发器需在同一事务中先锁定(tenant_id,grouping_rule_version)，验证规则Hash/key version唯一，再检查HMAC唯一键。HMAC规范化输入必须包含tenant、subject、basis和来源身份；不得把不同basis下相同字符串合并为同一组。对重复上传、OCR重跑和同一采集事件多指标，M02必须使用同一规范化身份与basis，不能由LLM推断。

### E. RLS与列权限必须增加角色矩阵回归

原文中M02/M04/M17表策略只描述语义，获批DDL还必须验证：
1. PUBLIC无表级/列级SELECT、INSERT、UPDATE、DELETE。
2. M02仅能完整读写其Owner表；M04/M17没有source_identity_hmac列权限。
3. M04只读M02必要列；M17只读Review所需最小列。
4. FORCE ROW LEVEL SECURITY下跨tenant、跨subject查询返回0行或权限拒绝。
5. 列级GRANT不得被已有整表GRANT继承；必须对M04/M17执行has_table_privilege和has_column_privilege双重检查。
6. 不允许通过SECURITY DEFINER函数、视图owner绕过RLS、BYPASSRLS角色或继承角色间接读取敏感列。

### F. 本次审查结论

- M02内部敏感模型公共暴露：**必须修正后才可进入Schema生成**。
- M04路径边表DDL缺逗号：**必须修正后才可进入PG16**。
- assessment版本升级策略：**必须明确为append-only新版本，不允许原地覆盖**。
- HMAC规则锁与唯一性：**必须在同一事务中原子校验**。
- M17最小读取：**必须通过真实角色权限测试，不接受只审查GRANT文本**。

上述修订完成后，仍需执行全量Python/Schema/Manifest一致性检查、临时PG16 DDL编译、RLS角色矩阵和M17独立重算测试。所有测试继续使用合成数据；未获CR/Owner批准前不修改P1 SingleSource。
