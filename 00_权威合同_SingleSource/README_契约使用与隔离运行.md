# 契约使用与隔离运行

**当前对账（2026-11-10 / PR #34）：** 根级contract_manifest.json的contract_version为1.4.0-candidate.5，状态仍为PROPOSED_NOT_APPROVED；2026-11-02原始快照为1.4.0-candidate.2。本目录是开发/合成候选机器合同的唯一入口，不是main已批准迁移、生产服务或临床认证。请按当前精确Commit/Manifest和Owner/CR范围阅读，不能用旧候选SQL覆盖新版本。

## 本文件旧执行说明的时点限制

下方“本轮环境无psql/Docker”“PG16尚未执行”、2026-11-02测试命令和旧输出路径均为**初始交付时点**的执行说明。PR #34已有部分合成PG16候选测试的历史运行证据，但不能把那些PASS扩张为所有模块、当前README提交、M05/P0-C/独立Judge、生产或临床验收通过。具体参见[项目总控第14.1节](../01_项目总控/01_项目总控与唯一架构基线裁决清单_V1.4候选版.md)和[当前PR工程复核](../00_文件管理/16_分支PR全量复核与工程补充_20261107.md)。

- **M02：** source_context_kind已在当前候选SQL/Python/JSON Schema中存在并默认UNKNOWN；ObservationGroup/Member、KMS/HMAC和HIGH重算仍未实施。Issue #18仅部分Owner批准与首原子批次实施授权。
- **M16：** 检索扩展现行唯一候选入口为本目录m16_retrieval_extensions.sql；原retrieval_extensions.sql属于legacy，不按本文件旧段落执行。CR20只获准并应用于**开发/合成环境的图/BFS查询门禁**；RAG/Embedding/legacy读取仍为production-only，不能因此打开生产检索或HIGH。M16详情见m16_cr20_decision.json及m16_source_policy.json（位于03_模块方案/M16目录）。
- **生成与验收：** 本文件中的旧PowerShell路径和原始运行环境记录不可作为当前可执行部署说明。除非有独立已批准的CR、精确源Blob、隔离数据库和明确验收计划，**不运行历史一键修订/DDL脚本，不连生产或已有业务数据库**。

## 单一来源关系

- core_schemas.py定义候选Pydantic模型、三级Router、PEV边表、预算、调用哈希、TTL边界、出站白名单和执行者铁律。
- core_contracts.schema.json由上述Python源生成，禁止独立手工改动。Schema正确不等于身份已认证。
- core_contracts.sql是唯一DDL正文，创建fm_v14隔离Schema；PEV SQL守卫由相同Python边表生成，其他跨层字段通过field_crosswalk及检查报告核对。
- ownership_registry.json记录模块与formal slice的候选单写归属。SQL当前只示范模块级角色隔离，不证明FACT01/02/04切片权限已完成。
- identity_field_crosswalk.json记录22项字段与边界；旧subject_id需逐表举证，不是全库改名。
- policy_candidates.json仅保留用户TTL示例和来源权重，全部未批准、未启用。
- m16_retrieval_extensions.sql是当前候选受控检索扩展入口；旧retrieval_extensions.sql是legacy历史候选，不应作为新部署入口。版本、Owner/CR、扩展安装及真实RLS/检索性能仍须单独批准和验证。

Python源和SQL之间仍有物理存储列、服务端生成字段及Port字段差异；应看契约manifest及映射，不能假定一个请求模型直接等于一张表。完整Policy、Eligibility、Provider验证、列级义务、M11计划与M17审核业务不在此候选样例中实现。

## 可复现检查

在仓库的 `04_方案编写工作区/20261102_架构优化升级与模块补齐/` 目录运行，使用此前已验证的Python环境（本轮为Python 3.12.14、Pydantic 2.14.1）：

```powershell
python ..\..\00_权威合同_SingleSource\generate_contracts.py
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

候选图只存已发布非个人文献通路，个人假设保留M04。图路径唯一算法为m16_recursive_path_contract.sql中的显式FIFO有界BFS，Python参考为m16_m03_reference.py；查询绑定tenant、Release、pathway、关系白名单、深度、结果数、真实frontier、expansion及statement_timeout。SQLSTATE 57014映射TIMEOUT且不返回可用部分路径；TRUNCATED不能作为完整循证依据。合成Release读取还需synthetic_path_query测试开关、fm_v14_synthetic_*数据库和受限M04/M16角色，GUC本身不是认证凭据。AGE不属于首版必需依赖。

## 正式迁移前必须补齐

旧表与Alembic heads盘点；M01会话与Actor Registry；Policy和Eligibility实时判定；M02类型Payload与多来源关联细规；FACT01/02/04端口权限；M04并发预算预占及取消维护；出站串行化和PII网关；扩展版本冻结；恢复墓碑验证；独立复审和Owner批准。候选SQL不可替代这些工程工作。

## 七项深层补丁修订入口

2026年11月2日追加修订总控V1.4、M02 V1.2、M04 V1.2及SingleSource。最新变更和分层验证见[七项补丁联动与验收](../04_方案编写工作区/20261102_架构优化升级与模块补齐/七项深层补丁_联动与验收.md)。M04 V1.1及历史manifest保留各自时点，不再作为当前M04入口。deep_patch_models.py只定义新增字段，由core_schemas.py统一导出JSON Schema；deep_patch_reference.py提供有界合成参考函数；deep_patch_extensions.fragment.sql为构建输入，唯一可执行DDL仍为core_contracts.sql。apply_deep_patches.py是一次性修订脚本，不在日常生成流程重复执行。


### M16有界路径查询补充

m16_recursive_path_contract.sql是参数化PL/pgSQL FIFO BFS函数合同，不是生产迁移。执行前必须先部署同一SingleSource候选core_contracts.sql到全新合成PG16库；查询由M16 ReadPort设置不超过1500ms的事务级statement_timeout。SQLSTATE 57014必须回滚并返回TIMEOUT；TRUNCATED结果必须保留截断原因且complete=false。SQL/Python黄金向量、RLS和实际PG16编译未执行前均为NOT_RUN。
