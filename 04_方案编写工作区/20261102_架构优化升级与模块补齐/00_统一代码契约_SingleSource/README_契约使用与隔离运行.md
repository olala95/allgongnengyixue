# 契约使用与隔离运行

当前为1.4.0-candidate.2，仅用于方案审阅、静态检查和新建合成库。此目录不是生产应用、已批准迁移或完整认证服务。

## 单一来源关系

- core_schemas.py定义候选Pydantic模型、三级Router、PEV边表、预算、调用哈希、TTL边界、出站白名单和执行者铁律。
- core_contracts.schema.json由上述Python源生成，禁止独立手工改动。Schema正确不等于身份已认证。
- domain_capability_contract.schema.json是独立候选配置契约Schema，不由core_schemas.py生成；其版本和批准状态由domain_capability_composition_decision.json管理，不得把它误解为M11多引用字段。
- core_contracts.sql是唯一DDL正文，创建fm_v14隔离Schema；PEV SQL守卫由相同Python边表生成，其他跨层字段通过field_crosswalk及检查报告核对。
- ownership_registry.json记录模块与formal slice的候选单写归属。SQL当前只示范模块级角色隔离，不证明FACT01/02/04切片权限已完成。
- identity_field_crosswalk.json记录32个候选规范字段；CR-M01-033矩阵的22项源字段/字段组由cr033_reconciliation.json逐项映射、拆分或标记范围外/遗留。旧subject_id仍需逐表举证，不是全库改名。
- policy_candidates.json仅保留用户TTL示例和来源权重，全部未批准、未启用。
- M16检索扩展入口已形成候选裁决：m16_retrieval_extensions.sql是唯一Canonical候选；retrieval_extensions.sql已硬停止并保留审计。该候选尚未M16/M00 Owner批准，execution_allowed=false；任何自动部署必须拒绝执行两者，直到签核和PG16验收完成。

Python源和SQL之间仍有物理存储列、服务端生成字段及Port字段差异；应看契约manifest及映射，不能假定一个请求模型直接等于一张表。完整Policy、Eligibility、Provider验证、列级义务、M11计划与M17审核业务不在此候选样例中实现。

## 可复现检查

从本轮目录运行，使用已验证的Python环境（本轮为Python 3.12.14、Pydantic 2.14.1）：

```powershell
python .\00_统一代码契约_SingleSource\generate_contracts.py
python -m unittest discover -s .\tests -p 'test_*.py' -v
```

第一条从Python源重新生成JSON Schema和SQL中的PEV守卫；不得手工维护第二份状态边。第二条执行完全合成的合同检查；两条命令均不会连接数据库、模型API或真实用户。

## PG16执行前提

必须先准备全新的、可丢弃的PostgreSQL16数据库，名称匹配fm_v14_synthetic_*。连接身份须具有创建Schema、角色及相关函数权限，但应用角色本身不得拥有SUPERUSER／BYPASSRLS。不要对既有项目数据库执行，也不要复用生产连接变量。SQL不会删除原业务表，重复部署不覆盖已存在fm_v14 Schema。

本轮环境未发现可用psql／postgres服务，Docker Desktop Linux引擎未运行，因此以下命令尚未执行。仅在独立合成环境准备完成后使用实际地址和独立凭据；不在文档中粘贴密码。

```powershell
psql -X --set=ON_ERROR_STOP=1 --dbname=fm_v14_synthetic_review --file=.\02_M02健康事实双时态与假设分表_DDL.sql
psql -X --set=ON_ERROR_STOP=1 --dbname=fm_v14_synthetic_review --file=.\tests\pg16_contract_regression.sql
```

第二个脚本包含16项基础权限和事务断言，最后ROLLBACK全部合成夹具；尚未执行，不能写PG16 PASS。它不覆盖并发、真实AUTH01/02/03、生产迁移、SSE或检索扩展性能。

## RLS信任边界和撤权竞态

SET LOCAL上下文只能由已完成AUTH01认证及AUTH03授权的中间件构造；自定义GUC本身可被拥有SQL能力的服务设置，不能当防伪令牌。禁止任意SQL入口，生产前需完整身份认证、SQL注入防护、受信工作负载、连接池清理与Owner签核。

候选has_scope把数据tenant、资源主体、Actor、用途、当前Consent、Policy与Eligibility引用及epoch相交。它是RLS落实样例，不执行完整的Policy引擎或字段级脱敏。RLS只保证按可见快照检查行；所有事实提交和出站路径还需按联动条款在新的短READ COMMITTED事务中先取得相同主体锁，再用下一语句重验，不能复用旧事务快照。

撤权后普通M04写路径应拒绝继续业务；后续CANCELLED状态持久化与消费者ACK须通过经批准的维护Port，不能为了让旧Worker更新状态而放宽所有健康行读取。此生产取消Port尚未实现。已发送数据和在途外部调用不保证可收回。

## 扩展与图的能力门禁

检索脚本先检查vector和pg_search可用，再要求提供已发布embedding_model_release_ref与维度；不会编造默认模型维度。BM25兼容访问方法和新版paradedb名称按安装版本检查，但扩展版本仍须固定并完成RLS／租户过滤、中文分词、召回和P95性能测试。基础DDL通过也不能表示扩展可用。

候选图只存已发布非个人文献通路，个人假设保留M04。递归查询应绑定tenant、graph_release、最大深度、最大结果数及超时，循环检测与撤回知识过滤属于后续M16验收。AGE不属于首版必需依赖。

## 正式迁移前必须补齐

旧表与Alembic heads盘点；M01会话与Actor Registry；Policy和Eligibility实时判定；M02类型Payload与多来源关联细规；FACT01/02/04端口权限；M04并发预算预占及取消维护；出站串行化和PII网关；扩展版本冻结；恢复墓碑验证；独立复审和Owner批准。候选SQL不可替代这些工程工作。

## 七项深层补丁修订入口

2026年11月2日追加修订总控V1.4、M02 V1.2、M04 V1.2及SingleSource。最新变更和分层验证见[七项补丁联动与验收](../七项深层补丁_联动与验收.md)。M04 V1.1及历史manifest保留各自时点，不再作为当前M04入口。deep_patch_models.py只定义新增字段，由core_schemas.py统一导出JSON Schema；deep_patch_reference.py提供有界合成参考函数；deep_patch_extensions.fragment.sql为构建输入，唯一可执行DDL仍为core_contracts.sql。apply_deep_patches.py是一次性修订脚本，不在日常生成流程重复执行。


## P0-A技术裁决状态（2026-11-04，候选未批准）

- **A01 Registry：** 之前缺失的31条`projection_writer`在工作分支暂填显式`null`作为候选处置；这不是Owner确认。`projection_writer_decision.json`仍为`PROPOSED_NOT_APPROVED`，31条均为`PENDING_OWNER`且`owner_signatures`为空。结构不缺键不等于Owner决议通过，校验器必须保持`BLOCKED_OWNER`。
- **A02 身份字段：** 当前Crosswalk含32个规范字段；CR-M01-033原始22项字段/字段组已在`cr033_reconciliation.json`逐项处置，明确直接映射、内部主键、上下文拆分、范围外及遗留逐表审查。CR仍为OPEN_NOT_APPROVED，不生成生产身份DDL。
- **A03 Snapshot：** FactSnapshot/FactSnapshotItem归M02/FACT05候选；TaskSnapshot归M04运行时；PersonStateSnapshot暂不建立独立表/API/迁移，等待独立用途证明。CR-032仍待签核。
- **A04 required_roles：** 已从M11DomainSection SQL移除；M08适用规则生成required_roles，M17 ReviewWorkItem绑定M08评估回执并保存不可变快照。M11激活守卫从当前M08回执读取必需角色。
- **A05 Capability：** M11保持单数capability_contract_ref，指向版本化组合根；DOM-MEDINFO/DOM-CARE必须显式绑定动作、Owner、ScopeGrant和版本，权限按交集计算。候选Schema和决议已新增，Owner签核未完成。
- **M04/DEV05：** 已形成M04四类追加式候选表与M00两类Worker候选表。`m04_execution_attempts`采用`attempt_ref + event_seq + event_kind`追加事件流，禁止更新旧事件；最新事件派生当前状态。Checkpoint使用`worker_work_id`与`lease_fencing_token`成对字段：Fast Path两者均空，DEV05 Worker路径两者均有值并由LeaseGuard核验。M04拥有Checkpoint正文，M00只存指针，不创建第二套AgentTask/ExecutionAttempt/Checkpoint表。扩展DDL仍受合成环境与CR/平台门禁约束。
- **A08 Consent：** 已从`core_contracts.sql`移除`m01_consents`物理CREATE、外键、撤回函数及相关表权限；`has_scope`在兼容CR前恒DENY。真实Slice0旧表/Alembic基线缺失，因此Consent迁移路线保持BLOCKED_BASELINE，不猜测、不新建同名表。
- **A09 M16：** `m16_retrieval_extensions.sql`是唯一Canonical候选；`retrieval_extensions.sql`已改为硬停止Legacy文件。新入口仍需M16/M00 Owner签核及PG16扩展、分词、模型维度、RLS、召回和性能验收。

机器决议文件：`cr032_object_ownership_decision.json`、`cr033_reconciliation.json`、`domain_capability_composition_decision.json`、`m04_cr06_decision.json`、`m00_dev05_worker_decision.json`、`consent_compatibility_decision.json`、`m16_retrieval_owner_decision.json`。

**状态原则：** 技术结构修复PASS不等于Owner批准；所有Owner签名数组保持空，CR状态不擅自改为APPROVED。所有扩展SQL只作为候选，不执行真实migration，不连接真实/生产数据库。

## 只读Contract Crosswalk Validator（2026-11-04）

新增统一静态校验器：

- `validate_contract_crosswalk.py`
- 测试：`../tests/test_contract_crosswalk.py`

从仓库根目录运行：

```bash
python "04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/validate_contract_crosswalk.py"
python "04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/validate_contract_crosswalk.py" --format json
python -m unittest discover -s "04_方案编写工作区/20261102_架构优化升级与模块补齐/tests" -p "test_contract_crosswalk.py" -v
```

**只读边界：**

- 仅解析本目录Manifest、Registry、Crosswalk、Python/JSON Schema/SQL，以及相关CR原始DOCX/XLSX和模块规格。
- 不修改任何输入文件，不自动补Owner、不改变字段、不生成DDL、不执行迁移。
- 不连接PG16或既有数据库，不调用外部服务，不使用真实或去标识化患者资料。
- 输出状态只允许PASS、FAIL、BLOCKED_OWNER、BLOCKED_CR、NOT_RUN；BLOCKED/NOT_RUN绝不计入PASS。
- 文本输出适合人工审阅；`--format json`适合CI归档和后续差异比较。

**退出码：** 0=全部静态检查PASS；1=存在确定性FAIL；2=存在Owner/CR阻断；3=存在未运行或缺失证据。多个状态并存时按FAIL、BLOCKED_CR、BLOCKED_OWNER、NOT_RUN的优先级汇总。

该校验器的PASS只代表其覆盖的静态文件检查通过，不代表Owner签核、CR批准、PG16运行验收、临床安全认证或生产放行。当前P0-A尚未关闭，预期报告会明确列出已知FAIL和BLOCKED项。


### V0.1覆盖范围与未覆盖项

V0.1已实现首轮P0-A01至P0-A09的静态检查入口，能够读取CR-033原始XLSX字段列、CR-032/AUTH03/DEV05原始DOCX文本，并交叉核对Registry、Crosswalk、Python模型、JSON Schema、SQL和M16脚本入口。

**V0.1不是完整P0-A验收器。** 以下仍需后续版本或独立验收任务覆盖：

- P0A-13至P0A-28全部验收项的完整实现；
- 全量Canonical Object、Port、Event字段双向映射；
- 默认分区Owner/RLS继承；
- 正式迁移白名单、真实旧库Schema/Alembic heads兼容；
- PG16权限、并发、恢复、迁移和回滚运行验收；
- 跨文件变更影响分析。

校验报告会将这些未覆盖项标为NOT_RUN；不得把V0.1总体状态或局部PASS解释为P0-A关闭。


## P0-A全局静态覆盖补充 V0.4（2026-11-04）

只读校验器已扩展到P0A-13至P0A-28的可静态核验范围：
- P0A-13/14：Manifest、Python类、JSON Schema、SQL表及Registry对象清点；Owner唯一性与投影分类。
- P0A-23：新增partition_ownership_inheritance.json，检查m00_outbox_default和m00_audit_log_default是否继承父表Owner、迁移Owner、RLS和保留策略。父表保留策略与Owner签核仍未完成。
- P0A-24：CI报告输出模型/Schema/SQL/Registry清点。全量字段、SQL列、Port/API及Event Payload双向Crosswalk仍为BLOCKED_OWNER，不得把基础清点当成全量映射。
- P0A-25：新增负向测试覆盖检查，测试缺Owner、SQL列漂移、未批准执行、分区、Legacy和业务事件缺失。
- P0A-26：新增p0a_change_impact_map.json，候选映射覆盖P0A-01至P0A-28；Owner签核未完成，execution_allowed均为false。
- P0A-27：新增m16_legacy_object_lifecycle_decision.json，逐项登记旧知识块/图节点/图边与Canonical候选的关系；读写、迁移和下线条件仍待M16 Owner裁决。
- P0A-28：核验DEV04事件目录。当前只有m00.test.echo测试事件，没有获批生产业务事件，继续BLOCKED_CR，不猜测或补造业务事件。

V0.4仍不连接数据库、不执行DDL/migration。PG16隔离验收、真实旧库/Alembic只读基线和全量Field/Port/Event Crosswalk分别保留独立状态。


### V0.4 CI实测

GitHub Actions run #107（commit `4b84bea56ba7b936dc9962b2f68d222796e09246`）执行45/45单元测试通过；静态诊断39项：22 PASS、7 BLOCKED_CR、8 BLOCKED_OWNER、2 NOT_RUN、0 FAIL。整体仍BLOCKED_CR。P0A-26测试映射明确区分MAPPED/PARTIAL/NOT_IMPLEMENTED，未实现测试不会伪装为已覆盖。

## P0A-24字段/Port/Event Crosswalk内容门禁 V0.5（2026-11-04）

只读校验器V0.5.0新增`check_global_field_port_event_crosswalk`，不再把全局Crosswalk文件“存在”视为验收完成。

候选Crosswalk必须同时具备：
- `objects`、`fields`、`ports`、`events`四类映射分区；
- 每类源清单完整性、源项数、映射项数、未映射项数；计数必须一致；
- 每条映射有source_ref、target_ref、disposition、owner、approval_status和evidence_ref；字段、Port、Event还必须具备各自标识；
- 显式区分EXACT、TRANSFORMED、DERIVED、INTENTIONAL_DIVERGENCE、OUT_OF_SCOPE、OWNER_DECISION、CR_REQUIRED；
- 所有必需Owner签核及其签核人、时间、决议引用。

**门禁行为：**
- 文件缺失、仅有占位文件、缺分区、源清单未证明完整、存在未映射项或Owner未签核：BLOCKED_OWNER；
- 存在未批准CR：BLOCKED_CR；
- 映射结构、字段或计数自相矛盾：FAIL；
- 只有四类映射覆盖完整、所有映射处置获批、所有必需Owner签核齐备，才允许PASS。

当前尚未创建完整的`p0a_global_contract_crosswalk.json`；V0.5只修复“文件存在即可解除阻断”的潜在误判路径，不会自动生成或批准任何字段、Port、Event映射。P0A-24仍须由M00与各模块Owner完成逐项Crosswalk。

## P0A-24全局Object/Field/Port/Event候选清单（2026-11-04）

新增`p0a_global_contract_crosswalk.json`，当前候选盘点为：
- 94个Manifest模型、1,111个核心模型字段；
- 13个DEV04 EventEnvelope字段；
- 108条Owner Registry对象；
- core_contracts.sql、M04扩展和DEV05扩展共90个CREATE TABLE；
- 293条对象源清单映射行、1,124条字段源清单映射行；
- 8个已发现Port标识、4个Event示例（含3个明确未注册业务事件）。

这不是Owner批准的正式Crosswalk：
- SQL字段同名只作为线索，不视为语义映射；
- 逻辑对象、JSONB快照、临时模型、读投影与物理表的关系仍须Owner确认；
- Port与业务Event源清单均明确标记为不完整；
- 所有映射保持PENDING_OWNER/PENDING_CR，签名数组为空。

新增只读源清单检查器：`validate_p0a_global_crosswalk_inventory.py`。它核对Manifest/JSON Schema模型数、模型字段数、Registry对象数、SQL表数、EventEnvelope字段数和Crosswalk逐项覆盖；不修改文件、不批准映射、不执行DDL。

从仓库根目录运行：

~~~bash
python "04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/validate_p0a_global_crosswalk_inventory.py"
~~~

GitHub Actions已将该检查置于单元测试和只读静态诊断之前。检查PASS只证明源清单计数和引用覆盖一致，不代表Port/Event完整、SQL语义映射完成或Owner/CR批准。

## P0A-24 Python↔JSON Schema逐字段结构审计（2026-11-04）

新增只读审计器`validate_p0a_python_schema_alignment.py`，以AST解析core_schemas.py与deep_patch_models.py，不导入模型、不执行代码、不连接数据库。审计Manifest 94个模型的Python注解字段（含本项目继承字段）是否与JSON Schema $defs properties逐模型完全一致，并检查全局Crosswalk目标路径。

从仓库根目录运行：

~~~bash
python "04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/validate_p0a_python_schema_alignment.py"
~~~

当前CI实测：94/94模型、1,111/1,111字段结构对齐，13个EventEnvelope字段保持CR_REQUIRED。新增5项测试包含删除Schema字段和伪造SQL EXACT的负向用例。

该检查只证明Python↔JSON Schema结构字段一致；所有模型字段的SQL目标仍必须保持sql:OWNER_REVIEW/OWNER_DECISION/PENDING_OWNER，SQL语义、Port/Event、Owner/CR仍待完成。

