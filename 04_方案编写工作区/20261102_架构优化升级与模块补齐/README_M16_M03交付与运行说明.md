# M16与M03候选交付说明

新增规格为05_M16受控循证知识库与六大功能医学通路图谱工程规格_V1.0候选版.docx及06_M03纵向患者状态模型与个人档案读投影工程规格_V1.0候选版.docx，对应Markdown是可审阅正文源。全部新增件位于本工作区，原规范、M08规则包及历史记录保持原样；统一代码契约与当前验证清单作授权增量。

M16通用知识图不含患者主体、报告值或剂量；患者假设仍归M04。M03只建立可重建读视图，不新建患者事实库、PersonStateSnapshot或M11计划表。CR-032/033继续OPEN_NOT_APPROVED。

## 代码入口

- SingleSource/core_contracts.sql：M16正式知识、图、隔离策展、M04假设证据附表与M03读视图的完整隔离DDL。
- core_schemas.py及自动导出的core_contracts.schema.json：严格Pydantic/JSON Schema合同。
- m16_synthetic_pathway_seed.json：6体系、241节点、272边；仅合成开发，enabled=false，来源待策展，不能直接当生产知识导入。
- m16_recursive_path_contract.sql：参数化递归CTE，循环检测、范围与预算过滤；调用前另行SET LOCAL statement_timeout。
- m16_retrieval_extensions.sql：新canonical表的HNSW和pg_search索引入口；需要预装且精确匹配的扩展版本、模型及维度，并显式匹配PDB_JIEBA_T2S_DEFAULT_SEARCH配置。禁止默认分词回退。
- m03_projection_field_map.json：11个字段的Owner、源字段、只读及未决映射状态。
- m16_m03_reference.py：合成图遍历、状态边、白名单、RRF、比值与趋势参考辅助函数；不执行生产调用、外部网络、专业审核或持久化。

旧retrieval_extensions.sql仍是历史候选入口，对应旧m16_knowledge_chunks；新M16不要执行该文件。新DDL冻结旧kg_nodes、kg_edges和m16_knowledge_chunks运行读写，仅发布/迁移角色可读归档；兼容读视图指向新受控发布，避免同时维护两个活跃权威。

## 重建与验证

```powershell
python ./build_m16_seed.py
python ./add_m16_m03_sql.py
python ../../00_权威合同_SingleSource/generate_contracts.py
python ./verify_m16_m03_delivery.py
```

上述操作只处理本工作区的候选文本和合成测试，不连接数据库。Python环境需满足SingleSource/requirements-candidate.txt，本次使用Codex运行包Python。build_m16_m03_documents.py需要python-docx，用于生成两份新Word；render_m16_m03_word.ps1只读导出PDF作视觉QA。

tests/pg16_m16_m03_regression.sql备妥10项数据库负向断言，只能在全新fm_v14_synthetic_* PG16库、执行core_contracts.sql后由合成库管理员运行，事务最终ROLLBACK。本轮没有可用PG16/psql，SQL语法执行、RLS、CTE超时、HNSW/词法版本和中文召回均NOT_RUN，不能由Python文本检查替代。

## 三个未解析的M08绑定

M08-BIOTRANSFORM-PRECONDITION、M08-KYN-TRP-QUINOLINATE-REVIEW和M08-GI-CALPROTECTIN-REFERRAL是候选引用，尚不在当前M08发布中。M16不填阈值，也不升级M08规则状态。依赖动作保持WAIT_RULE/HOLD并按风险转M17；急症和既有ADR拦截独立执行。

II/III相先于I相诱导是拟议行动的安全前置依赖，不是代谢发生次序。rT3比值、Zonulin、菌群丰度、Kyn/Trp和单项轻度异常均不能直接形成诊断或高置信补充剂建议。

## 交付证据

m16_m03_验证结果.json记录本轮检查与未运行项；m16_m03_原件保护核验.json记录原件指纹；m16_m03_delivery_manifest.json记录本轮最终文件hash。当前SingleSource/contract_manifest.json为更新后的统一契约清单。旧M08交付清单保留其历史时点hash，不用于校验本轮已增量更新的统一契约。

生产前仍需来源内容hash与章节、专业策展、M08规则新发布、M01/M02/M11读Port认证、M17审核、实际数据库与端到端验证，当前状态为S1候选。
