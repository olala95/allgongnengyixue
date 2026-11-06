# M16与M03候选规格与验证说明

## 当前规格入口

- [M16受控循证知识库与六大功能医学通路图谱V1.0候选规格](../../03_模块方案/M16_循证知识库与功能医学通路/05_M16受控循证知识库与六大功能医学通路图谱工程规格_V1.0候选版.md)
- [M03纵向患者状态模型与个人档案读投影V1.0候选规格](../../03_模块方案/M03_纵向患者状态与个人档案/06_M03纵向患者状态模型与个人档案读投影工程规格_V1.0候选版.md)

以上Markdown是唯一持续维护的规格正文。对应DOCX排版副本和一次性构建/渲染脚本已归档，不再生成或更新DOCX副本。

## 代码入口

- ../../00_权威合同_SingleSource/core_contracts.sql：唯一DDL正文。
- ../../00_权威合同_SingleSource/core_schemas.py及自动导出的JSON Schema：严格契约。
- ../../00_权威合同_SingleSource/m16_synthetic_pathway_seed.json：六大体系合成种子，enabled=false，来源待策展，不得直接作为生产知识导入。
- ../../00_权威合同_SingleSource/m16_recursive_path_contract.sql：参数化PL/pgSQL显式FIFO有界BFS函数合同；ReadPort负责设置不超过1500ms的statement_timeout，SQLSTATE 57014映射TIMEOUT。
- ../../00_权威合同_SingleSource/m16_retrieval_extensions.sql：新canonical表的检索扩展入口。
- ../../00_权威合同_SingleSource/m03_projection_field_map.json：M03读投影字段映射。
- ../../00_权威合同_SingleSource/m16_m03_reference.py：与PL/pgSQL FIFO BFS逐字段对齐的合成参考实现及读投影辅助函数。

旧retrieval_extensions.sql仅作历史候选参考；新M16不要执行旧入口。M03只建立可重建读视图，不新建患者事实库、PersonStateSnapshot或M11计划表。

## 合成测试

tests/test_m16_m03_contracts.py覆盖FIFO BFS、方向/环路、frontier/expansion/max_rows截断、超时、关系白名单、路径排序与Hash、RRF、比值及趋势参考函数。

python -m unittest discover -s tests -p "test_m16_m03_contracts.py"

数据库回归只能在全新fm_v14_synthetic_* PG16库运行。本轮SQL语法执行、RLS、CTE超时、HNSW/词法版本和中文召回仍为NOT_RUN，不能由Python文本检查替代。

## 历史脚本

build_m16_seed.py、add_m16_m03_sql.py、build_m16_m03_documents.py、render_m16_m03_word.ps1和verify_m16_m03_delivery.py已移入90_归档与历史/20261102_一次性生成与渲染脚本/。只保留作历史追溯，不再执行生成副本。


## 2026-11-05有界BFS补充状态

M16 V1.0第14节已冻结候选算法语义：FIFO队列、真实frontier、expansion/max_rows+1截断、路径排序、query/path/result SHA、TIMEOUT和合成Release隔离。BFS-001至BFS-020已登记为验收合同；当前SQL编译、RLS、SQL/Python黄金向量及PG16实测仍为NOT_RUN。不得把旧递归CTE说明当成当前算法入口。
