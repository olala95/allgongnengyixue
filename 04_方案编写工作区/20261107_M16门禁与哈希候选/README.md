# M16 CR19 / CR20 合成实现候选

本目录是供工程决议审阅的独立实现与验收包，不是第二份权威 SingleSource，不是生产迁移，也不签发专业审批。2026-11-07 Owner 已批准 CR20 的固定两文件补丁，仅用于开发/合成；它已进入权威 SQL，并由测试直接执行，不再在 Harness 中覆盖门禁。CR19 仍为独立提案，不进入权威 BFS，也不启用生产或结果存储。

## 已实现和实际验证

- CR20：production-only `m16_release_active`；独立的 graph-only `m16_release_queryable`；仅图节点/边 SELECT 策略和BFS使用新门禁；RAG/chunks/legacy继续使用生产门禁。19项真实PG16测试通过。
- 可信测试Port：只接受隔离测试操作方的tenant/actor上下文；限定非高权限的M04/M16服务身份、一次性合成数据库和只读事务；用当前事务ID检测陈旧会话标记，事务外RESET清理连接。GUC或事务ID均不是认证凭据，不能证明其来自SET LOCAL；身份、RLS和可信Port仍是授权边界。
- CR19：保留PL/pgSQL FIFO BFS，按单个depth计算frontier，按发现/入队状态计算expansions并包含root；邻居按edge UUID、next-node UUID排序，结果按depth、edge UUID数组、node UUID数组排序。超限只保留一个计数哨兵，不发布部分路径。
- 领域结果DTO验证请求、路径及结果Hash，拒绝路径篡改、第二Receipt字段、HIGH/临床穷尽声明和截断部分结果。结果仅当前调用临时返回，不写入M04路径评估、不创建Archive。
- 新Port复用现有M16PathQuery，核对请求与构建摘要绑定；真实BFS超时映射TIMEOUT，返回空路径并清理连接。

## 明确的字节编码提案

编码版本为 `M16CR19:*:1`，算法版本为 `M16-BFS-V2-CANDIDATE`。这是一份待Owner批准的显式字节协议，不称为RFC 8785/JCS；不对`jsonb::text`或任意JSON序列化文本作Hash。

1. 文本是4字节大端非负int32 UTF-8字节长度，加原始UTF-8字节；不作Unicode规范化，不接受NUL。
2. UUID使用16字节网络序；数组为4字节数量后依次编码元素。整型为非负int32网络序；布尔为00/01。
3. nullable reason使用00表示null，01加文本帧表示存在，空字符串与null不相同。
4. request按固定字段顺序编码authenticated tenant、graph release、start、pathway、direction、排序后的关系、五项预算与action-constraint开关。
5. path绑定graph release、path_index、depth、node UUID数组、edge UUID数组及算法版本。
6. result绑定request SHA、status、预算、发现数/frontier峰值、reason、算法/SQL摘要及有序完整path字节。executed_at是带时区执行元数据，不参与结果Hash。
7. SQL合同摘要覆盖按固定顺序长度分帧的CR20 gate、CR19 codec和BFS SQL源；由受信任构建步骤设置函数级配置，调用者不能用session同名设置覆盖它。

黄金向量覆盖Unicode组合形式、空数组、UUID、数值边界、关系顺序、预算N-1/N/N+1、root、环路、插入顺序扰动、上下游和空结果。实际结果见CI工件；本包不包含隐藏Oracle或盲测结论。

## 执行范围与限制

在新的`fm_v14_synthetic_m16cr20_*` PG16数据库中设置`M16_CR20_DATABASE_URL`，直接执行对应`test_cr19_pg16_candidate.py`或`test_cr20_pg16_candidate.py`。CR20 直接执行权威 SQL；CR19 仅在该合成实例加载独立 v2 算法提案。两组必须使用各自全新PG实例，因为基线会创建集群角色和schema。工作流已按matrix隔离实例并保存原始证据。

Embedding只验证原guard函数及相同SELECT策略在隔离探针表中的行为，没有安装或冒充pgvector/pg_search/中文分词扩展验收。生产Release审批没有被合成数据伪造。本Port不是已经注册的真实M00/M16生产Owner Port。

CR19的不可变结果工件Owner、M05 P0-B归档/留存/加密、M04规范化路径边持久化及历史迁移仍待正式决议；未获批前继续禁止持久化闭环与HIGH。Issue #11的独立Judge、历史清理与远端引用不由这些测试代替。

事务行为参考：[PostgreSQL 16 RESET](https://www.postgresql.org/docs/16/sql-reset.html)、[事务ID函数](https://www.postgresql.org/docs/16/functions-info.html)。
