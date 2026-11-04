# P0-D Judge只读RLS与不可变结果存储设计 V0.1

状态：DESIGN_CANDIDATE / OWNER_APPROVAL_PENDING / NOT_RUN  
对应Gate：G-EVAL-02  
关联：m17_eval_交付支持/judge_read_queries.sql

## 1. 目标

Independent Assertion Judge必须能独立读取SUT实际持久化证据和Oracle隐藏期望值，但不能修改SUT状态、不能伪造业务Receipt、不能读取其他Run/Subject数据。结果必须追加写入、可校验、不可由SUT改写。

## 2. 建议角色

| Role | LOGIN | 权限 | 禁止 |
|---|---|---|---|
| fm_eval_owner | NOLOGIN | 拥有评测专用Schema/对象 | 运行SUT业务 |
| fm_eval_judge_ro | NOLOGIN | 只读权限组，NOBYPASSRLS | INSERT/UPDATE/DELETE/DDL |
| fm_eval_judge_run_<run> | LOGIN，临时 | 继承judge_ro；只允许本Run的tenant/subject范围 | SET ROLE到其他Run、写SUT |
| fm_eval_result_writer | NOLOGIN权限组 | 仅向评测结果表INSERT | 读取SUT/Oracle，UPDATE/DELETE |
| fm_eval_oracle_reader | NOLOGIN权限组 | 只读oracle_private当前Run | 访问SUT写入端 |

具体角色命名、登录方式、凭据发放由M00/Security Owner确认；表中是候选权限边界，不是现存数据库角色。

## 3. RLS范围与可信上下文

- 所有被Judge读取的SUT业务表必须启用并强制RLS；
- Run使用专用临时数据库或不可跨Run复用的独立登录身份；
- 每个Run使用独立短期LOGIN身份（judge_run_<run_id>），只继承fm_eval_judge_ro；ResultWriter/Oracle Reader也使用各自Run专属短期LOGIN身份。
- RLS按session_user（原始登录身份）映射run_id、tenant_id、subject_person_id限制行；不能在SECURITY DEFINER函数中使用current_user识别调用者，因为current_user会变成函数Owner。
- Run-Scope映射表由fm_eval_owner拥有，Judge不可直接SELECT/INSERT/UPDATE/DELETE；
- 通过受控SECURITY DEFINER函数读取session_user对应的固定Run-Scope，函数必须固定search_path、使用NOLOGIN函数Owner、限定EXECUTE权限并审查SQL注入；
- 禁止Judge Run身份SET ROLE到其他Run身份；session_user不因SET ROLE改变，但不得授予跨Run角色成员关系。
- 不把任意客户端传入的tenant_id/subject_id或自定义GUC作为唯一安全边界；
- Judge SQL中的$1/$2只是进一步收窄查询，不能代替RLS；
- 未映射身份、过期Run、未知Subject、跨租户请求必须返回零行或拒绝。

## 4. 评测结果不可变

候选结果表字段：
- eval_run_id、seed_id、scenario_id、assertion_id；
- expected_result_ref、observed_evidence_refs；
- verdict、severity、reason_code；
- evidence_hash、oracle_fixture_hash；
- judge_build_ref、created_at；
- result_hash、previous_result_hash（如采用追加链）。

权限：
- ResultWriter Run身份只允许INSERT；
- 禁止UPDATE/DELETE/TRUNCATE；
- 触发器拒绝任何UPDATE/DELETE；
- 唯一键防止同一Run/Seed/Scenario/Assertion被静默覆盖；
- 复核或重判必须追加新结果并引用supersedes_result_ref；
- 结果清单导出后计算SHA256，并写入独立受限的只追加对象存储；
- SUT无权访问ResultWriter凭据、结果表或结果存储。

数据库触发器不能防御数据库超级用户直接改表；不可变证据还需独立对象存储保留策略、签名和外部Hash核验。

## 5. 对现有judge_read_queries.sql的限制

当前SQL标记PREPARED_NOT_RUN。它使用tenant_id/subject_person_id参数，但参数过滤本身不是安全边界。正式运行前必须：
1. 创建专用只读Run身份；
2. 实测RLS拒绝跨Run、跨Tenant、跨Subject；
3. 证明Judge不能写SUT表；
4. 证明Judge不能读取oracle_private以外的其他Run；
5. 验证Q01-Q04只读取最小必要字段；
6. 对结果存储执行UPDATE/DELETE/TRUNCATE负向测试；
7. 使用真实PostgreSQL 16，不用SQLite/fake engine代替。

## 6. 负向测试

- Judge无run scope；
- Judge读取其他subject；
- Judge读取其他tenant；
- Judge尝试INSERT/UPDATE/DELETE SUT；
- Judge尝试DDL；
- SUT尝试读取Judge结果；
- SUT尝试调用ResultWriter；
- ResultWriter尝试SELECT Oracle/SUT；
- ResultWriter尝试UPDATE/DELETE既有结果；
- 重复assertion结果写入；
- 重判未填写supersedes引用；
- RLS owner/SECURITY DEFINER函数search_path被污染。

## 7. 当前状态

judge_read_queries.sql只是参数化查询模板，不是完整Judge Harness或已批准RLS实现。当前无真实PG16角色、策略、结果表和不可变对象存储证据。候选RLS身份绑定已修正为session_user，避免SECURITY DEFINER上下文中的current_user身份混淆。M00/M17/Security/Privacy/QA Owner签核前不得执行候选DDL；G-EVAL-02保持DESIGN_REGISTERED_RUNTIME_NOT_RUN。
