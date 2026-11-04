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
