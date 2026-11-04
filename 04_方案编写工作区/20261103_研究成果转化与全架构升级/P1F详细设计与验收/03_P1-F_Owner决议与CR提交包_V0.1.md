# P1-F｜Owner决议与CR提交包

**版本：V0.1-CANDIDATE｜状态：DECISION_PACKAGE_READY / SIGNATURES_PENDING / CR_NOT_APPROVED**

本文件不是代替Owner签字的决议，也不为未分配的CR虚构编号。目的是把必须由谁回答、需要什么证据、批准后才允许什么工作写清楚。

## 1. 决议清单

| 决议ID | Owner/参与方 | 必须作出的明确决议 | 需要的证据 | 未批准时系统行为 |
|---|---|---|---|---|
| P1F-OD-01 | M02 FACT05、M03、M00 | PersonProfileProjection同名对象究竟是M02 FACT05快照、M03读投影，还是两个不同合同；明确正式名称、物理对象、ReadPort、Writer | ownership_registry修订、模型/表/Port交叉表、迁移与回滚说明 | 不新增快照表，不把两个对象当同一个 |
| P1F-OD-02 | M02、M03 | M02 missing_reason与M03ProjectedField missing_reason不一致如何无损表达 | 全枚举映射、未知/拒答/不适用/单位错误正负向用例、是否CR | 禁止丢失语义或映射为UNKNOWN |
| P1F-OD-03 | F01/A01用户入口Owner待确认、原始会话/文件存储Owner待确定、M00安全、M01、M02/M03/M04 | F01 InboundEvent.text/ChatMessageAccepted/source_event_id/source_span是否只为入口/提案引用；原始消息、上传报告、OCR全文/片段、医生备注的权威存储、ReadPort、版本、原文定位、留存、撤权、删除、恢复、跨租户隔离 | F01 V0.5候选合同、F01 V0.6 F01-A07/A08/A11/A13/A21/A22、M00 DEV04 payload限制、数据资产清单、存储位置/Owner、Port、Purpose/Field、保留政策、AUTH04消费者清单 | 不启用个人叙述语义检索；不把raw_text写入M00事件；不建个人向量索引 |
| P1F-OD-04 | M16、M00数据库/迁移Owner | M16PathQuery.release_ref如何绑定graph release；唯一检索扩展入口和扩展版本 | Schema映射、pgvector/pg_search/Tokenizer/Embedding版本、RLS、PG16迁移回滚、Recall/Precision/P95 | execution_allowed=false；返回WAIT_EXTENSION/WAIT_RELEASE |
| P1F-OD-05 | M01 AUTH03、M00迁移、AUTH04、M02/M03/M04/M05/M16 ConsumerGuard | AUTH03兼容路线、Legacy Grant语义、逐请求Guard、epoch推进、Barrier/ACK与消费者撤权 | 只读Schema/Alembic基线、CR、PG16正负向、旧快照出站拒绝、消费者ACK | DENY_ALL_SENSITIVE_HEALTH_ACCESS |
| P1F-OD-06 | M04、M00 DEV05 | M04运行时状态/Checkpoint与M00 Worker租约边界、恢复预算、Worker集成 | M04-CR-06签核、Port/事件契约、并发与恢复PG16证据 | 不启用持久化Worker路径，不声称运行时集成通过 |
| P1F-OD-07 | M17、M00、Security | P1-F场景去重注册、四角色隔离、Judge只读RLS、Oracle独立性和结果不可变 | Scenario Crosswalk、Judge DB权限、隔离部署/网络/密钥/日志证据、真实CI运行工件 | 24场景保持CANDIDATE_NOT_REGISTERED/NOT_RUN |
| P1F-OD-08 | M05、M00、安全/隐私 | 外部Embedding/网页检索是否可处理任何个人健康原文，供应商/地区/留存/训练/合同边界 | 数据流图、供应商DPA、地区、留存、训练声明、脱敏与出站测试 | 禁止发送个人健康原文；只允许已批准的去标识公共概念查询 |

## 2. 当前已存在的CR/ADR状态

| 现有决议/CR | 仓库状态 | P1-F处理 |
|---|---|---|
| M01-AUTH03-COMPAT-01 | BLOCKED_BASELINE；兼容CR尚未创建；CR编号需Owner分配 | 不创建重复CR，不虚构编号；等待AUTH03/M00分配 |
| M16-RETRIEVAL-ADR-01 | PROPOSED_NOT_APPROVED；execution_allowed=false | 不执行m16_retrieval_extensions.sql或legacy脚本 |
| M04-CR-06 | PROPOSED_NOT_APPROVED | 不把M04持久化运行时标记为已批准/已联调 |
| CR-032 / CR-033 | OPEN_NOT_APPROVED | M03字段和身份映射继续候选 |
| G-EVAL-02 / G-EVAL-05 | Judge RLS/结果存储和隔离部署待实测/签核 | P1-F Judge不进入正式PASS |
| G-P0D-01 / G-P0D-02 | 场景映射待Owner冻结；隔离/E2E未部署 | P1-F注册与E2E保持阻断 |

## 3. 必须提交CR的触发条件

1. 新增个人叙述数据Owner、正式ReadPort或跨模块API；
2. 新增个人叙述索引、向量表、全文索引、存储表、RLS、角色或物理Schema；
3. 扩展M03 missing_reason枚举或更改投影Owner；
4. 修改M16PathQuery字段/版本语义或检索扩展入口；
5. 修改M01 Purpose/Action/Resource/Field/Consent或撤权消费者；
6. 新增M00事件、AUTH04传播消费者、删除墓碑/恢复水位；
7. 新增持久化PersonalRetrievalReceipt/EvidenceBundle/PersonalMemory；
8. 修改M04 PEV/Checkpoint/预算或M00 DEV05边界；
9. 修改M17正式Registry/断言模型/四角色权限。

CR编号必须由相应Owner分配；本文件不代替GitHub Issue、正式CR编号或审批记录。

## 4. Owner签核记录表

| 决议ID | Owner签字/账号 | 决议结果 | 证据链接/提交SHA | 日期 | 状态 |
|---|---|---|---|---|---|
| P1F-OD-01 | 待填写 | 待决 | 待提交 | — | PENDING |
| P1F-OD-02 | 待填写 | 待决 | 待提交 | — | PENDING |
| P1F-OD-03 | 待填写 | 待决 | 待提交 | — | PENDING |
| P1F-OD-04 | 待填写 | 待决 | 待提交 | — | PENDING |
| P1F-OD-05 | 待填写 | 待决 | 待提交 | — | PENDING |
| P1F-OD-06 | 待填写 | 待决 | 待提交 | — | PENDING |
| P1F-OD-07 | 待填写 | 待决 | 待提交 | — | PENDING |
| P1F-OD-08 | 待填写 | 待决 | 待提交 | — | PENDING |

**批准原则：** 不接受“口头同意”或文档作者自签。签核必须能回到对应Owner身份、版本、CR/ADR和可审查证据。


## P1-F统一规格追溯与阶段边界

P1-F与P1-A至P1-E共用以下统一开发前规格：
- 04_方案编写工作区/20261104_P1方案统一与开发前规格/01_P1-A至P1-F全链路统一架构与接口合同_V1.0候选版.md
- 04_方案编写工作区/20261104_P1方案统一与开发前规格/02_P1-A至P1-F统一实验协议与验收证据合同_V1.0候选版.md
- 04_方案编写工作区/20261104_P1方案统一与开发前规格/03_P1-A至P1-F跨模块依赖与Owner决策台账_V1.0候选版.json

本项目当前仍为方案阶段。24个PHR场景和23条断言仍为候选；Pack 9正式注册、真实Owner Port、AUTH03/AUTH04、PG16业务集成和L3四角色Judge均未完成。本文列出的Owner决议必须由相应Owner按正式身份签核，文档作者不能代签。
