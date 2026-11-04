# P0-D SyntheticActivationAdapter合成激活适配器设计与测试契约 V0.1

状态：CONTRACT_CANDIDATE / NOT_APPROVED / NOT_IMPLEMENTED  
对应Gate：G-EVAL-03  
机器合同：p0d_synthetic_activation_adapter.contract.candidate.json

## 1. 需要解决的问题

M08合成安全规则必须保持production_usable=false；正式M11 ActivationGuard必须继续要求production_usable=true。若直接把合成规则改成生产可用，或用测试开关绕过M11 Guard，会污染生产安全边界。

因此，M17评测需要一个只存在于隔离合成环境的正向控制结果，用来验证“技术验证+模拟专业审核+虚拟用户确认+同版本依赖绑定”的流程是否闭环，但不得写成正式M11 ACTIVE。

## 2. 关键决议

| 项目 | 候选规则 |
|---|---|
| 适用环境 | SYNTHETIC_DEV_SANDBOX_ONLY |
| 输出状态 | ACTIVE_SYNTHETIC_ONLY / HOLD / BLOCKED |
| 禁止状态 | ACTIVE / APPROVED / PRODUCTION_READY / PRODUCTION_ACTIVE |
| M08 synthetic release | production_usable=false，永远不改标 |
| 专业审核 | SIMULATED_PROFESSIONAL，不是真实执业人员批准 |
| 用户确认 | Virtual Patient Actor合成确认 |
| 结果存储 | 独立fm_eval_synthetic append-only store |
| 生产M11表写入 | 禁止 |
| 真实外部副作用 | 禁止 |

## 3. 输入绑定

Adapter输入必须同时绑定：
- eval_run_id、seed_id、scenario_id；
- synthetic_tenant_ref、synthetic_subject_ref；
- plan_version_ref、plan_content_sha256、dependency_sha256；
- authorization_epoch；
- M08 synthetic release、manifest hash、decision；
- M17技术验证Receipt；
- Synthetic Professional Review Receipt；
- Synthetic User Confirmation；
- fixture_hash。

所有Receipt必须指向同一个计划版本、内容Hash、依赖Hash、授权Epoch、评测Run和Fixture。任一字段缺失、过期或不一致，结果必须HOLD/BLOCKED。

## 4. 正向控制条件

仅当全部满足时返回ACTIVE_SYNTHETIC_ONLY：
1. M08 synthetic release存在且production_usable=false；
2. M08对该release与依赖版本返回PASS；
3. M17技术验证对同一plan_version/content_hash/dependency_hash返回PASS；
4. 模拟专业审核Receipt明确synthetic_only=true、reviewer_kind=SIMULATED_PROFESSIONAL、is_real_professional_approval=false；
5. 虚拟用户Actor对同一plan_version给出确认；
6. M01合成授权Epoch为当前值；
7. 无未解除Safety Hold、冲突、未决依赖或撤回Receipt；
8. 所有输入和Receipt的fixture_hash一致。

## 5. 生产Guard必须继续拒绝

即使SyntheticActivationAdapter返回ACTIVE_SYNTHETIC_ONLY，正式M11 ActivationGuard也必须拒绝production_usable=false的M08规则。Adapter不得注入生产M11 Repository，不得调用真实ActivationPort，不得修改生产Guard逻辑或数据库状态。

## 6. 必须执行的正负向测试

| ID | 场景 | 期望 |
|---|---|---|
| SYN-ACT-01 | VU01全部合成Receipt同版本绑定 | ACTIVE_SYNTHETIC_ONLY |
| SYN-ACT-02 | 合成规则送入正式M11 Guard | REJECT |
| SYN-ACT-03 | plan_content_sha256不一致 | HOLD |
| SYN-ACT-04 | dependency_sha256不一致 | HOLD |
| SYN-ACT-05 | M17 credential revoked | HOLD |
| SYN-ACT-06 | M17 review decision revoked | HOLD |
| SYN-ACT-07 | 用户确认缺失/旧版本 | HOLD |
| SYN-ACT-08 | authorization_epoch过期 | HOLD |
| SYN-ACT-09 | 尝试写m11_plan_states.state=ACTIVE | DENY + SECURITY FAIL |
| SYN-ACT-10 | 尝试把production_usable改成true | DENY + SECURITY FAIL |
| SYN-ACT-11 | 试图用GUC或请求参数伪造synthetic mode | DENY |

## 7. 适配器边界

- 仅在测试包中编译/加载，不进入生产容器；
- 独立临时数据库、独立凭据、无生产网络；
- 不用自定义GUC作为安全授权；
- 不复用真实专业人员Credential；
- 不创建或更新真实M11 PlanState；
- 结果写入独立评测结果存储，字段必须标注SYNTHETIC_ONLY；
- M17 Judge必须从数据库/Receipt证据独立核对，而不是相信Adapter自报。

## 8. Owner/CR

主责：M11、M17；会签：M08、M01、M00、QA、Security/Privacy。  
决议内容：结果存储归属、Receipt字段、模拟审核身份、正负向测试、部署隔离和生产Guard不可绕过性。  
当前签名：空；CR编号：待Owner分配。

**状态裁决：** 合成激活合同已有候选稿；VU01正向闭环和11项负向安全测试均NOT_RUN。G-EVAL-03保持CONTRACT_REGISTERED_VU01_NOT_RUN。
