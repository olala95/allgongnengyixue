# M16-RETRIEVAL-ADR-01 唯一检索扩展入口裁决提案 V1.0

状态：PROPOSED_NOT_APPROVED；不得执行任一检索扩展。

## 唯一入口候选

- Canonical候选：`m16_retrieval_extensions.sql`，目标是当前`m16_kb_canonical_chunks`和M16当前发布/图谱结构。
- Legacy：`retrieval_extensions.sql`，原目标为历史`m16_knowledge_chunks`。保留文件仅作审计；当前已改为抛出`LEGACY_DISABLED`异常，禁止执行。
- 两份脚本不得同时部署，不得将旧Corpus重新作为第二套权威知识库。

## 新入口执行前置

1. M16/M00 Owner签核PostgreSQL、pgvector、ParadeDB/pg_search扩展版本及namespace。
2. 固定中文Tokenizer、embedding model release、向量维度和模型校验和。
3. 核验租户隔离、RLS、release_state、撤销过滤和索引权限。
4. 合成PG16迁移、回滚和重复执行测试。
5. 中文语料召回/精确率、空结果、混合检索、租户隔离、P95性能测试。
6. 版本升级和模型维度变更策略。

Owner签核前`execution_allowed=false`；Canonical只代表技术选择提案，不代表扩展可用或性能验收通过。