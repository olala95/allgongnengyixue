# M08候选规格与合成验证说明

## 当前规格入口

[M08确定性医疗安全规则与DSSI相互作用引擎V1.0候选规格](../../03_模块方案/M08_医疗安全规则与DSSI/04_M08确定性医疗安全规则与DSSI相互作用引擎工程规格_V1.0候选版.md)是唯一持续维护的规格正文。对应DOCX排版副本和一次性构建/渲染脚本已归档，不再生成或更新DOCX副本。

## 代码与测试入口

- ../../00_权威合同_SingleSource/core_contracts.sql：唯一可执行DDL正文。
- ../../00_权威合同_SingleSource/core_schemas.py：唯一Python模型定义入口；JSON Schema由该入口统一导出。
- ../../00_权威合同_SingleSource/m08_reference_evaluator.py：合成参考求值器，不是生产服务。
- ../../00_权威合同_SingleSource/m08_synthetic_seed_rules.json及m08_synthetic_seed_rules.sql：合成开发种子，所有规则均为enabled=false。
- tests/test_m08_safety.py：规则边界和负向安全回归。

可执行的合成测试命令：

python -m unittest discover -s tests -p "test_m08_safety.py"

## 安全与运行边界

规则包覆盖红旗、人群限制、DSSI、UL语义、TTL、变化率和动作前置条件。所有种子均为SYNTHETIC_DEV_SANDBOX_ONLY / SYNTHETIC_TEST_FIXTURE / enabled=false。只有受控合成环境、测试开关和已注册合成主体同时满足，纯参考求值器才允许内存求值；生产始终不能使用本包。

真实数据库脚本只能在全新fm_v14_synthetic_* PG16合成库执行。本轮真实PG16/psql执行仍为NOT_RUN。M17工单、M11激活、回执原子持久化、可信来源认证和规则撤回屏障仍待独立业务实现与验证，不能据本交付上线。

## 历史脚本

build_m08_assets.py、build_m08_document.py、render_m08_word.ps1和verify_m08_delivery.py已移入90_归档与历史/20261102_一次性生成与渲染脚本/。这些脚本只作历史复现，不再作为日常生成或验收入口。
