# P0A-24 Python与JSON Schema字段对齐审计报告 V1.0

日期：2026-11-04  
状态：STATIC_AUDIT_ADDED / CI_PENDING  
范围：Python Pydantic模型字段与JSON Schema属性结构对齐；不包含SQL语义映射批准。

## 1. 为什么新增此审计

P0A-24源清单检查器只能证明Manifest、JSON Schema、Registry、SQL表和Crosswalk源引用的盘点数量/集合一致。它不能证明每个Python模型实际字段与JSON Schema属性逐字段一致。

因此新增独立只读审计器：
'00_统一代码契约_SingleSource/validate_p0a_python_schema_alignment.py'。

该审计器不导入业务模型、不执行代码、不连接数据库、不写文件、不自动修改字段；使用Python AST解析core_schemas.py和deep_patch_models.py，递归合并本项目类继承字段，再与JSON Schema $defs[*].properties逐模型比较。

## 2. 审计内容

1. Manifest 94个模型必须全部存在对应Python类；
2. Manifest模型名与JSON Schema $defs必须一对一；
3. 每个模型的Python注解字段（含本项目继承字段）与JSON Schema properties精确相等；
4. 逐条核对1,111个schema field Crosswalk行的source_field、target_field、Python类字段和JSON Schema路径；
5. 每个模型字段的SQL目标必须保持sql:OWNER_REVIEW、OWNER_DECISION、PENDING_OWNER，不允许把仅按字段名推测的SQL对应关系标成EXACT；
6. EventEnvelope 13个字段必须引用DEV04源Schema，并保持CR_REQUIRED/PENDING_CR；
7. 94个模型Object Crosswalk必须同时指向真实Python类和对应Schema定义。

## 3. 当前预期检查口径

| 项目 | 期望数量 | 通过含义 |
|---|---:|---|
| Manifest模型 | 94 | 全部有Python类和JSON Schema定义 |
| Python模型字段 | 1,111 | 与JSON Schema属性逐模型精确相等 |
| EventEnvelope字段 | 13 | 源字段引用正确，CR仍未批准 |
| schema Field Crosswalk | 1,111 | 每条Python/Schema路径可追溯 |
| SQL语义映射 | 0条已批准 | 所有字段仍待Owner确认 |

这里的“Python/Schema对齐PASS”只证明结构字段集合一致，不证明：
- Pydantic注解与JSON Schema约束在所有边界值上的运行行为完全等价；
- SQL列与Python/Schema字段的业务语义相同；
- Port请求/响应或Event Payload已完成；
- Owner/CR已批准。

## 4. 负向测试

新增'tests/test_p0a_python_schema_alignment.py'，5项测试包括：
- 94模型/1,111字段/13 EventEnvelope字段结构对齐；
- SQL语义映射必须显式保持OWNER_REVIEW；
- EventEnvelope保持CR_REQUIRED；
- 删除Schema属性必须被检测为FAIL；
- 将SQL目标伪装成EXACT必须被检测为FAIL。

这两项负向测试是关键：避免源清单数量正确但字段已漂移，也避免根据相同字段名自动宣称SQL语义一致。

## 5. CI接入

GitHub Actions新增：
- Validate P0-A Python and JSON Schema field alignment；
- test_p0a_python_schema_alignment.py测试步骤；
- workflow push与pull_request路径过滤修正为仓库实际目录20261102_架构优化升级与模块补齐，确保新测试文件修改会触发CI。

## 6. 后续未完成项

P0A-24仍然需要：
1. SQL列与模型字段逐项语义映射（EXACT/TRANSFORMED/DERIVED/OUT_OF_SCOPE等）；
2. JSONB内部Schema和版本映射；
3. 全模块Port请求/响应/错误码/授权/可信来源映射；
4. 生产业务Event源Owner、Schema、消费者、幂等和失效传播映射；
5. 所有Owner/CR正式签核。

**本报告不能把P0A-24整体改成PASS。** Python/Schema结构字段对齐是其中一个可自动验证的子项，SQL/Port/Event语义与Owner/CR门禁继续保持阻断。
