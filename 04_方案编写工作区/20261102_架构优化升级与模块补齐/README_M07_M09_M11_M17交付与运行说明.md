# M07 / M09 / M11 / M17候选规格与验证说明

## 当前规格入口

- [M07确定性营养计算与M09多目标配餐运筹求解器V1.0候选规格](../../03_模块方案/M07_M09_营养计算与配餐求解/07_M07确定性营养计算与M09多目标配餐运筹求解器工程规格_V1.0候选版.md)
- [M11正式健康计划版本与M17专业审核双侧闭环V1.0候选规格](../../03_模块方案/M11_健康计划与专业审核/08_M11正式健康计划版本与M17专业审核双侧闭环工程规格_V1.0候选版.md)
- [M17四角色隔离仿真与独立断言评测V1.0候选规格](../../03_模块方案/M17_独立验证与四角色评测/09_M17虚拟用户四角色隔离仿真与独立断言评测系统工程规格_V1.0候选版.md)

上述Markdown为唯一规格正文。此前DOCX排版副本及一次性交付脚本已归档；不再批量生成DOCX/XLSX、截图或重复回执。

## 代码与测试入口

- ../../00_权威合同_SingleSource/core_contracts.sql：M07/M09/M11/M17候选数据库契约。
- ../../00_权威合同_SingleSource/core_schemas.py与自动导出的Schema：机器可读合同。
- ../../00_权威合同_SingleSource/m07_m09_m11_m17_reference.py：纯函数合成参考，不是生产服务。
- tests/test_m07_m09_m11_m17_contracts.py：计算、营养/批次/预算/文字、安全审核、同版确认和K1门禁负向回归。
- m17_eval_交付支持/release_gate_reference.py：合成评测门禁参考。
- m17_eval_交付支持/judge_read_queries.sql：M17 SUT只读查询模板Q01-Q16；PREPARED_NOT_RUN，不负责创建权限或绕过RLS。
- m17_eval_交付支持/eval_design_registry.json：原25组断言之外，新增RP-P01至RP-P13和RP-N01至RP-N26的ReadPort层测试注册。
- m17_eval_交付支持/split_judge_dataset.py及其测试：数据集拆分工具；不得将Oracle放入业务Agent可访问范围。

可执行的合成测试命令：

python -m unittest discover -s tests -p "test_m07_m09_m11_m17_contracts.py"

## 不可误读的状态

M07负责可追溯Decimal计算；M09保持全部安全硬约束，区分MILP IIS、CP-SAT不可满足核心和UNKNOWN；M11拥有不可变正式计划；M17拥有技术回执、队列及专业决定。修改后批准必须创建新版本、重验、取得该新版APPROVED并重新用户确认。付款不构成激活或K1生产许可。

当前为S1未审批候选。PG16执行、外键/RLS/触发器/并发、真实MILP IIS、CP-SAT核心与超时、B/C端身份和专业资质验真、完整激活Unit of Work与K1端到端均未执行或未实现。合成参考和静态检查不能替代生产验证。

## 历史脚本

原工作区的add_*、build_*、prepare_*、finalize_*、render_*、verify_*一次性脚本已移动到90_归档与历史/20261102_一次性生成与渲染脚本/。仅供审计追溯，不作为当前执行入口，不要运行它们生成新交付副本。


## 2026-11-05 M17 ReadPort补充状态

M17 V1.0第14节已补齐SUTReadPort、OracleReadPort、EvalEvidenceWritePort分离、run-scoped身份、权限矩阵、13项正向和26项负向测试。原25组核心断言ID及分母保持不变。SampleGroup、EvidenceGroupManifest和M04调用事件等尚未获批的对象标记BLOCKED；真实只读角色、网络隔离、M05 Receipt适配及PG16正负向权限测试均为NOT_RUN。
