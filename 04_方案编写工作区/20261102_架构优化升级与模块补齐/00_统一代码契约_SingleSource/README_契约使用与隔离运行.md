# 契约使用与隔离运行

当前为1.4.0-candidate.2，仅用于方案审阅、静态检查和新建合成库。此目录不是生产应用、已批准迁移或完整认证服务。

## 单一来源关系

- core_schemas.py定义候选Pydantic模型、三级Router、PEV边表、预算、调用哈希、TTL边界、出站白名单和执行者铁律。
- core_contracts.schema.json由上述Python源生成，禁止独立手工改动。Schema正确不等于身份已认证。
- core_contracts.sql是唯一DDL正文，创建fm_v14隔离Schema；PEV SQL守卫由相同Python边表生成，其他跨层字段通过field_crosswalk及检查报告核对。
- ownership_registry.json记录模块与formal slice的候选单写归属。SQL当前只示范模块级角色隔离，不证明FACT01/02/04切片权限已完成。
- identity_field_crosswalk.json记录22项字段与边界；旧subject_id需逐表举证，不是全库改名。
- policy_candidates.json仅保留用户TTL示例和来源权重，全部未批准、未启用。
- 检索扩展脚本入口存在P0-A-09冲突：retrieval_extensions.sql对应旧m16_knowledge_chunks候选结构；m16_retrieval_extensions.sql对应m16_kb_canonical_chunks及新Embedding表。两者的Canonical/Legacy状态须由M16/M00 Owner签核；签核前部署流程不得自动选择或执行任一脚本。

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


## P0-A临时安全门禁（2026-11-04）

- **A01 Registry：** 当前静态审查发现31条对象记录缺少projection_writer键。缺失键不等于显式null；在M07/M09/M11/M17 Owner逐条确认前，不得批量补值。
- **A02 身份字段：** CR-M01-033仍为OPEN_NOT_APPROVED；identity_field_crosswalk是候选映射，不得据此推定未决字段已获得正式API/DDL语义。
- **A03 FactSnapshot：** CR-032与Registry状态存在冲突；Owner/CR裁决前不得将OWNER_DECISION改为OWNED或新增正式表/API/迁移。
- **A08 Consent：** core_contracts.sql中的m01_consents仅属于候选隔离Schema；不得将其当作既有数据库迁移，也不得在Consent兼容CR批准前对既有数据库执行。
- **A09 M16检索扩展：** 两个扩展脚本的Canonical/Legacy状态待M16/M00 Owner签核；签核前不得自动部署。

以上为P0-A整改期间的阻断说明，不构成Owner决议或CR批准。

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
