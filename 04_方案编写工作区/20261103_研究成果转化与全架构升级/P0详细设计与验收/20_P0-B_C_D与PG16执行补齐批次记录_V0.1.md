# P0-B/C/D 与 PG16 执行补齐批次记录 V0.1

日期：2026-11-04  
分支：research/full-agent-technology-transfer-v1  
PR：#2（Draft；不合并；main不变）  
性质：候选合同的执行准备与隔离测试；不是Owner批准、CR批准或生产发布许可。

## 1. 本批次新增文件

- `pg16_synthetic_harness.sql`：只在一次性 `fm_eval_synthetic` 数据库中建立合成测试Schema、回执/对账回执、append-only触发器、Judge RLS和专用角色。
- `test_pg16_synthetic_acceptance.py`：实际PostgreSQL连接测试，覆盖幂等唯一约束、UNKNOWN原回执不可变、ReconciliationReceipt追加、attempt唯一性、状态组合约束、Judge按run隔离读取及写入拒绝。
- `.github/workflows/p0-synthetic-pg16.yml`：GitHub Actions PostgreSQL 16临时服务，测试结束销毁；不连接项目现有数据库。

## 2. 已取得的运行证据

- GitHub Actions成功启动PostgreSQL 16.15，`server_version_num=160015`。
- 首轮运行Run #7因SQL角色初始化中包含字面量换行转义失败；修正后Run #13发现Judge RLS辅助函数的美元引用符错误。
- 已在分支修复以上SQL语法问题；最新修复提交：`9db9cc70b99294e7f052db88c55c3a269cf75855`。
- 因前述Run #13使用的是修复前的PR合并快照，不能将其失败归因于最新文件，也不能将其视为通过。最新修复版本的PG16 DDL和集成测试仍需一次完整成功运行作为证据。
- P0-A/P0-B/C/D现有静态合同与映射CI在Run #264成功；此前基线79/79静态测试通过。该结果不替代PG16集成测试或角色物理隔离验收。

## 3. 测试边界

此PG16 harness是独立合成数据库的验收夹具，不是正式M05生产表DDL，也不是对SingleSource的变更。它验证候选不变量的数据库实现可行性；字段语义、幂等键作用域、Receipt最终投影和角色授权仍须Owner/CR批准后才能成为正式合同。

## 4. 尚未通过/尚未执行

| 项目 | 当前状态 | 解除条件 |
|---|---|---|
| M05 Receipt正向/负向PG16测试 | PENDING_RERUN | 最新修复提交对应PG16工作流全绿，并补足并发、崩溃恢复和重试竞态 |
| P0-B/C事件目录运行验证 | STATIC_CI_PASS / RUNTIME_NOT_RUN | 15个事件逐项完成源Owner CR、消费者清单、Outbox/Inbox、乱序/重复/DLQ/回放与跨模块传播测试 |
| P0-D SyntheticActivationAdapter VU01 | NOT_RUN | 在隔离运行时执行1个正向和11个负向场景，Independent Judge独立取证 |
| P0-D四角色/五安全域物理隔离 | NOT_RUN | 容器/网络/凭据/卷隔离运行，完成全部禁止边和允许边探测 |
| P0-D Judge RLS真实数据库验证 | PENDING_RERUN | 最新PG16工作流全绿，并增加跨Run、缺失映射、错误身份和ResultWriter隔离测试 |
| 300节点×3种子/900节点评测 | NOT_RUN | 固定评测数据集、运行记录、独立断言结果和可复现报告 |
| P0-A Owner/CR签核 | BLOCKED_OWNER_CR | 各源Owner实际签名及正式CR批准记录 |
| P0-A数据库证据 | PARTIAL | 获批范围PG16测试成功；既有数据库只读基线由授权环境另行执行并留证 |

## 5. 禁止事项

- 不修改main，不合并Draft PR。
- 不连接生产库、真实会员库或旧业务数据库。
- 不执行候选Consent/M16生产DDL或迁移。
- 不将候选事件加入生产allowlist。
- 不把模拟专业审核写成真实专业人员批准。
- 不以CI静态测试通过替代Owner签核、CR或真实运行证据。

## 6. 当前总裁决

本批次已把独立PG16真实数据库测试工作流和测试夹具放入候选分支，并通过静态合同CI；PG16第一次DDL运行暴露SQL语法问题，已修复但最新版本尚无成功运行证据。P0-D运行隔离尚未执行。P0-A继续保持BLOCKED，不得关闭或宣称生产就绪。


## 7. 2026-11-04 最新实际运行结果（覆盖本文件第2、4、6节中的旧待运行状态）

本节记录 PR HEAD c135d74ed26efdf1ad1c868444499498f7e51b37 对应的最新 GitHub Actions 证据。以下均为一次性合成测试环境，不连接真实会员库、既有业务库或生产库。

### 7.1 PostgreSQL 16 集成测试：PASS

- 工作流：P0 Synthetic PostgreSQL 16 Acceptance，Run #137。
- Run URL：https://github.com/olala95/allgongnengyixue/actions/runs/41808875726
- PostgreSQL：16.15。
- 四组测试全部通过：
  - M05 Receipt / PG16 / RLS / 权限测试：40项。
  - P0-C 候选事件及投递机制测试：15项。
  - SyntheticActivationAdapter 正向/负向测试：11项。
  - 虚拟用户多日仿真与独立Judge：7项。
- 合计：73项测试通过。
- 独立Judge对900个SUT证据节点与900个Oracle预期节点完成匹配，结果为 PASS / INDEPENDENT_900_NODE_ORACLE_MATCH。
- Evidence digest：98bb42daad1e8a45542ec900ab755d77181201bbd924c9c26ba8b9f263761b5f。
- PG16证据报告SHA-256：11e2c14eacca1de712dd5cd9e50bdb0d9a9c6b5deaada6c3f7d7694d776cf939。
- GitHub Actions Artifact ID：13311182706（p0-pg16-synthetic-evidence，90天保留）。

### 7.2 P0-D物理角色隔离：PASS

- 工作流：P0-D Physical Role Isolation，Run #73。
- Run URL：https://github.com/olala95/allgongnengyixue/actions/runs/41808875722
- Compose配置校验、隔离容器启动、容器身份/挂载/数据库卷/无宿主机端口检查全部成功。
- GroundTruth、Disclosure Broker、Actor、Simulator、SUT、Independent Judge、ResultWriter七个核心角色的网络探测步骤全部成功。
- 物理隔离证据导出与Artifact上传成功。
- GitHub Actions Artifact ID：13310814492（p0d-role-isolation-evidence，90天保留）。
- 该结果证明当前CI合成环境的隔离配置和探测通过，不等同于生产部署安全认证。

### 7.3 SingleSource / P0-A静态合同验证

- 工作流：SingleSource Contract Crosswalk Validator，Run #360。
- Run URL：https://github.com/olala95/allgongnengyixue/actions/runs/41808876055
- 测试组：56 + 18 + 5 + 18，共97项，全部通过。
- P0-A只读诊断：39项发现，22 PASS、8 BLOCKED_CR、7 BLOCKED_OWNER、2 NOT_RUN、0 FAIL。
- 总体状态仍为 BLOCKED_CR。
- 静态诊断器输出的 RUNTIME-PG16=NOT_RUN 表示该静态诊断器本身不执行/不导入独立PG16工作流证据；不得据此否定上面已成功的PG16 Run #137。
- RUNTIME-LEGACY-DB 仍为 NOT_RUN，既有数据库只读基线尚未执行。

### 7.4 仍然没有获得批准或关闭的事项

1. P0-A的CR及Owner签核仍未完成；不得因测试通过而关闭A01-A09。
2. P0-C的15个业务事件仍为 PENDING_CR、未注册生产目录；本轮验证的是候选目录和合成Outbox/Inbox机制。
3. P0-B的候选Receipt字段语义、幂等键正式作用域、最终合同投影仍需M04/M05及相关Owner/CR批准。
4. P0-D的合成评测通过不代表临床有效性认证、真实患者试验或专业人员实际审核。
5. 既有数据库Schema/Alembic只读基线、Consent兼容性和M16扩展/检索性能仍未执行。
6. 本轮没有运行候选Consent/M16生产DDL，没有修改main，没有合并PR。

### 7.5 当前裁决

- P0-B：候选合同在隔离PG16合成环境中的核心数据库不变量测试通过；正式合同批准仍待完成。
- P0-C：候选事件目录及合成Outbox/Inbox机制测试通过；15个生产业务事件仍待CR和源Owner批准。
- P0-D：合成激活适配器、900节点独立Judge和当前CI物理角色隔离测试通过；不构成生产安全或临床认证。
- P0-A：继续 BLOCKED_CR，不得关闭。
- PR #2：继续保持 Draft / NOT_READY_TO_MERGE；main不变。


## 8. 2026-11-04 七项收口批次的最新综合证据

### 8.1 PG16与P0-B/C/D/M16/Consent/M04/DEV05

- 最新完整PG16综合Run #195：https://github.com/olala95/allgongnengyixue/actions/runs/41819684377
- PostgreSQL 16.15；97/97测试通过。
- 分组：核心PG16 40项、附加Release Gate 18项、P1-F参考RLS 6项、P0-C事件机制15项、SyntheticActivationAdapter 11项、虚拟用户/Independent Judge 7项。
- 18项附加测试包含Consent fail-closed 2项、M16参考门禁6项、M04/DEV05 CAS/Fencing/Checkpoint/Attempt 8项、M05外部副作用恢复/供应商幂等2项。
- 900节点Independent Judge：PASS；Evidence digest 98bb42daad1e8a45542ec900ab755d77181201bbd924c9c26ba8b9f263761b5f。
- 报告SHA-256 9219d3781fad7f5e04d5170327c7ea0bd7e8a1d665ee0714b394c608b66f3984；Artifact ID 13316491598。

### 8.2 P0-D物理隔离

- Run #74：https://github.com/olala95/allgongnengyixue/actions/runs/41815357045
- 七个核心角色探测、容器/卷/挂载检查、外部Egress DENY和证据归档通过。
- 报告SHA-256 8b648ff0f08441f7b15de9da27b2ba4de7b626523d4b76eecf5236bf84e6eb73；Artifact ID 13314577108。
- Run #99针对后续PR HEAD重跑；以该Run最终结论作为下一次交付记录的最新物理隔离证据。

### 8.3 P1-F L1/L2

- SingleSource Run #398：https://github.com/olala95/allgongnengyixue/actions/runs/41821212945
- 21/24 L1 Mock场景MOCK_ONLY_PASS；3个需PG16/M17的场景保持BLOCKED_GATE。
- P1-F Mock专属23项回归通过；官方24场景manifest未被修改，仍NOT_RUN。
- PG16 Run #195中的6项P1-F参考RLS/主体/租户/epoch测试通过；这不是AUTH03/AUTH04正式兼容或真实Owner ReadPort验收。

### 8.4 P0-A当前状态

SingleSource只读诊断仍为39项：22 PASS、8 BLOCKED_CR、7 BLOCKED_OWNER、2 NOT_RUN、0 FAIL。静态诊断器的RUNTIME-PG16=NOT_RUN表示该诊断器本身不导入独立PG16工作流结果；PG16真实合成运行证据以Run #195及其Artifact为准。RUNTIME-LEGACY-DB仍未执行。

### 8.5 人工签核追踪

P0-A、P0-B、P0-C、P1-F的Owner/CR签核与既有数据库只读基线已集中建立Issue #4：
https://github.com/olala95/allgongnengyixue/issues/4

**最终裁决：** P0-B/C/D和M16/Consent/M04/DEV05的合成技术参考测试已有显著运行证据；正式Owner/CR批准、真实旧库只读基线、M16真实扩展性能、M04/DEV05批准后候选DDL验收仍未完成。不得关闭P0-A，不得合并PR，不得生产放行。


## 8. 2026-11-04 再次重跑结果（优先于第7节旧Run编号）

第7节记录的是Run #137/#73。本节更新为本轮最新提交对应的Run #138/#74，旧证据仍保留作历史记录。

### PG16 Run #138
- URL：https://github.com/olala95/allgongnengyixue/actions/runs/41815357032
- PostgreSQL 16.15，Job SUCCESS。
- M05 Receipt / PG16 / RLS / 权限：40项通过。
- P0-C候选事件机制：15项通过。
- SyntheticActivationAdapter：11项通过。
- 虚拟用户仿真与独立Judge：7项通过。
- 合计73项通过。
- 900个SUT证据节点与900个Oracle节点匹配，Independent Judge为PASS / INDEPENDENT_900_NODE_ORACLE_MATCH。
- Evidence digest：98bb42daad1e8a45542ec900ab755d77181201bbd924c9c26ba8b9f263761b5f。
- 报告SHA-256：4e8684bc7fc19fe1a0bdce31ae3c7ca1e6cc4dc6ab49f521be4cd169107f32fb。
- Artifact ID：13314700610。

### P0-D物理角色隔离 Run #74
- URL：https://github.com/olala95/allgongnengyixue/actions/runs/41815357045
- Job SUCCESS，12个服务容器隔离检查完成。
- GroundTruth、Disclosure Broker、Actor、Simulator、SUT、Independent Judge、ResultWriter Client七个角色的网络探测全部PASS。
- 容器身份、挂载、独立数据库卷、无宿主机端口、允许/禁止网络边及外部出口阻断均通过。
- 报告SHA-256：8b648ff0f08441f7b15de9da27b2ba4de7b626523d4b76eecf5236bf84e6eb73。
- Artifact ID：13314577108。

### SingleSource Run #361
- URL：https://github.com/olala95/allgongnengyixue/actions/runs/41815357184
- 静态/合同测试97项通过。
- P0-A诊断39项：22 PASS、8 BLOCKED_CR、7 BLOCKED_OWNER、2 NOT_RUN、0 FAIL。
- P0-A仍为BLOCKED_CR；既有数据库只读基线仍未执行。

### 当前裁决
P0-B/C/D在本轮合成PG16和CI隔离范围内取得成功运行证据；不等于Owner/CR正式批准、生产事件注册、生产环境隔离认证或临床有效性认证。P0-A及P1-F正式Owner/CR/M17门禁继续保持未关闭。PR #2保持Draft，不修改main、不合并。
