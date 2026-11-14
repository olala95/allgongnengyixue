# P0-B M05 Receipt候选JSON Schema与待决字段说明 V0.1

状态：CANDIDATE_SCHEMA / CR_REQUIRED / NOT_APPROVED  
适用：P0-B M05 ToolExecutionReceipt与M04唯一调用账本闭环

## 1. 候选Schema文件

1. `p0b_m05_tool_execution_receipt.schema.candidate.json`
2. `p0b_m05_tool_reconciliation_receipt.schema.candidate.json`

两份文件均为独立评审用JSON Schema候选稿，不属于SingleSource，不代表正式API/Pydantic/SQL合同，不得直接生成数据库迁移或生产代码。

## 2. 设计约束

### 2.1 M05ToolExecutionReceipt

候选Schema覆盖P0-B第3.2节全部主要字段：
- invocation/task/turn/node引用；
- server/tool binding及协议/适配器/工具版本；
- actor/service/subject可信上下文；
- purpose、authorization_ref、authorization_epoch、policy_ref、scope_fingerprint；
- input schema版本、canonical args hash、业务幂等键；
- started/ended/deadline、budget consumption；
- transport/protocol/tool三个独立状态轴；
- result hash/ref、sanitization、output schema validation；
- side effect、external operation、reconciliation状态；
- error code/retry count、M00 audit/trace引用；
- M05 issuer service、issued_at和receipt_sha256。

Schema使用additionalProperties=false。哈希字段使用64位十六进制候选约束。时间字段要求带时区date-time格式。

### 2.2 身份规则仍待Owner确认

候选Schema要求actor_ref或service_ref至少有一个非空；允许二者同时存在，以保留“受信服务代表已验证Actor执行”的可能性。最终规则由M01/M05确认：
- 人类身份必须来自M01已验证TrustedContext；
- 服务身份必须来自注册的workload identity；
- 不能因为有service_ref就伪造人类session；
- subject_ref只能是服务端解析的opaque ref；
- PUBLIC工具不得伪造subject_ref。

### 2.3 成功条件

候选Schema加入条件约束：tool_status=SUCCEEDED时，传输必须CONNECTED、协议必须VALID或NOT_APPLICABLE、清洗必须PASSED或REDACTED、输出Schema必须PASSED、副作用必须NOT_APPLICABLE或CONFIRMED、对账不得处于PENDING/UNRESOLVED。

side_effect_status=UNKNOWN时，原始Receipt只能保持PENDING/UNRESOLVED；后续结果必须生成新的ReconciliationReceipt，不得UPDATE原Receipt。

### 2.4 M05ToolReconciliationReceipt

候选Schema包含：
- original_receipt_ref和invocation_id；
- attempt_no、observed_at；
- external_operation_ref；
- observed_external_status；
- evidence_ref/response_hash；
- reconciler_service_ref、source_version；
- supersedes_reconciliation_ref；
- reconciliation_status、audit_ref、issued_at。

对账回执只追加，不覆盖历史。执行状态最终投影由有效对账链派生。

## 3. CR必须明确的待决项

| ID | 待决项 | 主责Owner |
|---|---|---|
| RC-01 | receipt_ref、invocation_id及external_operation_ref格式/唯一域 | M04/M05 |
| RC-02 | actor_ref/service_ref互斥或可同时存在的语义 | M01/M05 |
| RC-03 | PUBLIC调用authorization_ref与authorization_epoch规则 | M01 |
| RC-04 | budget_consumption单位、精度和M04预算核对规则 | M04/M05 |
| RC-05 | protocol_status与transport_status组合及合法状态机 | M05 |
| RC-06 | reconciliation_status是否只存初始状态，最终状态如何投影 | M04/M05 |
| RC-07 | error_code目录、retry_count和attempt_no的不同含义 | M04/M05 |
| RC-08 | receipt_sha256规范化序列化规则、签名/服务身份认证方式 | M05/M00 |
| RC-09 | result_ref目标Owner、字段授权、数据分类与留存 | M02/M16/M01 |
| RC-10 | Receipt Archive物理位置、put_once、索引、加密、RLS和回滚 | M05/M00 |
| RC-11 | 留存期限、删除、法律保留和访问审计 | Security/Privacy/数据Owner |
| RC-12 | M04 external_state现有枚举与Receipt映射 | M04 |

## 4. 不得越过的实施边界

- 不把候选Schema复制到core_contracts.schema.json；
- 不新增m05_tool_execution_receipts表；
- 不改m04_tool_invocations物理结构；
- 不由M05直接写M04/M00表；
- 不把Receipt正文放入AuditLog；
- 不持久化原始患者报告、canonical_args、Prompt或Token；
- 不开放不可对账的不可逆副作用工具；
- 不以JSON Schema文件存在替代CR批准。

## 5. 当前验收状态

候选Schema结构已形成，待M05/M04/M01/M00/Security/Privacy评审。PG16、Mock Server、并发、崩溃、UNKNOWN对账均NOT_RUN。
