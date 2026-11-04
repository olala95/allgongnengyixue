# P1-F剩余工作包｜Owner决议包、CR草案与签核记录模板

**版本：V0.1｜状态：READY_FOR_OWNER_REVIEW / NOT_APPROVED**

> 本文件是待签核决议包，不代表任何模块Owner已经批准。不得把空白签名栏、候选决议或本文件的提交记录解释为审批通过。

## 1. 本轮SingleSource复核发现

### 1.1 不能忽略的Owner映射冲突

当前 `ownership_registry.json` 同时登记：
- `PersonProfileProjection`：module_owner=M02、formal_slice=FACT05、read_contract_owner=M02；
- `m03_person_profile_base`、`m03_current_trend_points`：module_owner/read_contract_owner=M03、M03_CANDIDATE、READ_PROJECTION_NO_SECOND_AUTHORITY。

同时M03模块规格将个人档案/趋势描述为M03投影能力。不能简单把它们视为同一个物理对象，也不能把M03投影写权限推定为M03拥有M02事实。**P1-F不得在这个Owner冲突解决前冻结个人档案的唯一读取路径。**

建议决议：
1. M02 FACT05仅拥有健康事实快照/事实读取资格及来源版本权威；
2. M03拥有个人档案呈现投影、跨域聚合和纵向趋势的读取服务与投影维护职责，但不得成为健康事实权威写入者；
3. `PersonProfileProjection` 与 `m03_person_profile_base` 是否为同一逻辑对象/不同层级对象，必须由M02/M03/M00通过字段级映射表确认；未确认前不合并、不重复建表、不迁移。
4. CR-032/CR-033仍OPEN_NOT_APPROVED时，不将候选映射当正式Schema或执行迁移。

### 1.2 当前原始叙述Owner的准确结论

在本轮核对的ownership_registry对象列表中，未发现可直接承担用户原始对话消息、上传报告全文/OCR全文、医生备注全文的已批准权威检索对象。M02的`source_ref`、`source_context_ref`是来源引用，不足以证明其持有全文正文；M00审计日志和M04任务日志亦不能自动转为个人健康叙述检索库。

因此先由M00/产品数据Owner提交“原始数据资产清单”，再由M01/M02/M03/M04确认读取与授权边界。若确实没有合规可用的原始叙述源，本期明确不支持“模糊历史原话回忆”，不建个人向量索引。

## 2. Owner决议清单（建议决议文本）

| 决议ID | Owner | 建议决议 | 需要提交的证据 | 当前状态 |
|---|---|---|---|---|
| P1F-OD-01 | M00/数据Owner | 对话消息、上传文件、OCR结果、医生备注分别列明权威存储、生命周期、删除与保留规则 | 数据资产目录、数据流图、存储Owner、保留策略 | NOT_SUBMITTED |
| P1F-OD-02 | M02 | M02只对已接受健康事实、事实版本、来源引用和HFG结果负责；不因source_ref存在就承诺报告全文检索 | M02 Read Port字段清单、source_ref语义、事实版本示例 | NOT_SUBMITTED |
| P1F-OD-03 | M03+M02+M00 | 决定PersonProfileProjection与m03_person_profile_base的逻辑/物理关系、唯一Owner、读写Port | 字段级映射、projection writer、rebuild流程、CR-032/033状态 | NOT_SUBMITTED |
| P1F-OD-04 | M04 | READ Gate、最小通道选择、证据组合仅在任务内进行；不新增第二PEV | M04任务状态/Port映射、预算和Checkpoint测试 | NOT_SUBMITTED |
| P1F-OD-05 | M01 | 个人读取统一逐请求AUTH03 Guard；撤权与传播由AUTH04；未完成兼容基线不开放个人检索 | Purpose/Action/Resource/Field矩阵、授权/撤权竞态测试 | BLOCKED_BY_AUTH03_BASELINE |
| P1F-OD-06 | M16+M00 | M16仅共享非个人知识；M16-RETRIEVAL-ADR-01批准前不得执行扩展 | 扩展版本、中文Tokenizer、Embedding checksum、RLS/PG16报告 | BLOCKED_BY_M16_ADR |
| P1F-OD-07 | M17 | 将P1F场景候选去重后注册为P1场景族，不改写既有P0断言 | 场景ID映射、Oracle、Judge查询与运行工件 | NOT_SUBMITTED |
| P1F-OD-08 | M05+M01+M00 | 外部检索/Embedding个人数据出站必须有独立审批；默认不出站 | 数据分类、供应商/区域/留存/训练条款、scrubber和回执 | NOT_SUBMITTED |
| P1F-OD-09 | M00+各Owner | P1-F不新建持久化个人RAG库；若Owner证明现有检索不足，再提交独立CR比较SQL/全文/向量 | 方案对比、收益基线、风险评估 | NOT_SUBMITTED |

### 签核记录

| Owner | 结论 | 姓名/账号 | 日期 | 证据/PR/CR链接 |
|---|---|---|---|---|
| M00 | PENDING |  |  |  |
| M01 | PENDING |  |  |  |
| M02 | PENDING |  |  |  |
| M03 | PENDING |  |  |  |
| M04 | PENDING |  |  |  |
| M05 | PENDING |  |  |  |
| M16 | PENDING |  |  |  |
| M17 | PENDING |  |  |  |

## 3. CR候选清单（仅在Owner确认需要变更后提交）

| 草案编号 | 变更主题 | 可能触及SingleSource | 是否当前必须提交 |
|---|---|---|---|
| CR-DRAFT-P1F-01 | PersonProfileProjection与M03投影Owner/字段映射统一 | ownership_registry、m03_projection_field_map、contract_manifest | 若现有CR-032/033未覆盖则提交；先核对已有CR |
| CR-DRAFT-P1F-02 | 原始对话/报告叙述Owner及受控读取Port | ownership_registry、core_schemas、M01 Purpose/Resource、M00数据目录 | 只有确认原始数据存在且需检索后提交 |
| CR-DRAFT-P1F-03 | 若必要，个人叙述检索投影/索引生命周期 | 新索引Schema、RLS、AUTH04消费者、删除/重建合同 | 条件性；不得先建库后补CR |
| CR-DRAFT-P1F-04 | M04检索路由所需的最小合同补充 | M04能力Registry/Port/Checkpoint | 仅在现有合同无法表达READ Gate时提交 |
| CR-DRAFT-P1F-05 | M17 P1-F场景Registry登记 | M17 scenario registry/eval manifest | Owner确认场景去重后提交 |
| CR-DRAFT-P1F-06 | M16检索扩展审批 | M16-RETRIEVAL-ADR-01及唯一canonical SQL入口 | 不是新建个人RAG CR；需完成现有ADR签核 |

**CR边界：** 不把文档增加、候选DTO命名、测试夹具或合成场景草案冒充正式Schema变更。若CR-032/033、AUTH03兼容CR或M16 ADR已有覆盖，必须复用原编号与审批流，禁止重复开票。

## 4. 个人叙述索引技术决策树

1. 原始消息/报告是否存在明确Owner和可授权Read Port？
   - 否：本期不支持原文语义回忆；提示用户重新提供资料。
   - 是：继续。
2. 结构化M02事实和来源定位是否已足以回答？
   - 是：只调用M02/M03，不引入索引。
   - 否：继续。
3. 关键词/全文检索能否满足召回和定位？
   - 是：优先复用Owner现有全文检索。
   - 否：继续。
4. 是否需要语义向量召回且有冻结合成Gold证明净收益？
   - 否：不建向量索引。
   - 是：提交CR，明确本地/受控Embedding、数据隔离、版本、撤权、删除、回源和重建。
5. 所有向量命中都必须在当前授权下回源；向量片段不得直接作为最终健康事实。

## 5. 决议完成标准

- 每项决议有Owner本人明确结论和可追溯证据；
- 对Owner映射冲突给出唯一逻辑对象/物理对象/读写Port；
- 原始叙述资产有数据源、Owner、Purpose、保留、删除和回源合同，或正式决定本期不支持；
- 所有CR有复用/新建裁决及状态；
- 未批准的个人检索能力保持关闭；
- 不因本文件创建而改变AUTH03、AUTH04、M16 ADR、M04-CR-06、CR-032/033状态。

**状态：** READY_FOR_OWNER_REVIEW / SIGNATURES_PENDING / CR_NOT_APPROVED。
