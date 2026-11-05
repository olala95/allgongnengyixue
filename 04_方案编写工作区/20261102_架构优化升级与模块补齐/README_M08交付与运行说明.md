# M08候选交付与合成验证

入口为《04_M08确定性医疗安全规则与DSSI相互作用引擎工程规格_V1.0候选版.docx》。对应Markdown是可审阅正文源，完整DDL与Pydantic定义在既有SingleSource中增量合并，基线仍为ARCH-20261102-V1.4-CANDIDATE，未代填临床批准。

新增规则包覆盖20红旗、5人群、30 DSSI、12个有值UL及1个未建立UL语义、5 TTL、1变化率和3个动作前置条件。所有种子均为SYNTHETIC_DEV_SANDBOX_ONLY / SYNTHETIC_TEST_FIXTURE / enabled=false。只有受控合成环境、测试开关和已注册合成主体同时满足，纯参考求值器才允许内存求值；生产始终不能使用本包。

## 复查代码契约

在本目录运行以下命令，Python需安装requirements-candidate.txt列明的Pydantic版本。首次执行先确认解释器环境；本次验证使用Codex运行包Python。

```powershell
python ../../00_权威合同_SingleSource/generate_contracts.py
python ./verify_m08_delivery.py
```

verify_m08_delivery.py回归旧合同和新M08断言，更新单独日志、原件保护记录、验证结果、Owner注册和manifest。它不连接数据库、不调用模型、不执行暂停或专业转交。测试通过只证明合成契约行为。

## 沙箱调用示例

tests/test_m08_safety.py中的request、context、fact、med、exposure均为显式虚构测试工厂。`evaluate_synthetic(request, pack, trusted_context=..., runtime_environment="SYNTHETIC_DEV_SANDBOX_ONLY", synthetic_test_switch=True, authenticated_synthetic_subject=True)`可获得可重放回执。真实客户端不得控制这些部署参数或伪造TrustedContext；Pydantic验证不认证来源。

## 数据库脚本

core_contracts.sql仅用于全新fm_v14_synthetic_*隔离数据库，需显式设置`fm_v14.synthetic_ddl=on`。随后可运行tests/pg16_m08_regression.sql，测试全部回滚。种子导入另需`fm_v14.synthetic_test_rules=on`和psql变量seed_tenant，使用SingleSource/m08_synthetic_seed_rules.sql。运行者需使用单独合成库管理员，不能指向既有业务数据库。

种子SQL始终导入enabled=false且未封印的发布，不修改M02 freshness policy authority。JSON清单核验、子表一一对应检查、签名及封印必须由另行实现的publisher Port完成。JSON参考求值器自行验证清单hash，不声称已有数据库发布Port。

本轮没有可用PG16/psql服务，真实数据库脚本仍为NOT_RUN。当前M17工单、M11激活、回执原子持久化、可信来源认证、规则撤回屏障均待独立业务实现与验证，不能据本交付上线。

## 文件与原件保护

只改本工作目录内经授权的统一契约、同源Schema、Owner清单、manifest和验证记录；原规范Word、policy_candidates.json、原测试脚本及原日志保持原样。m08_原件保护_起始指纹.json和m08_原件保护_核验结果.json记录核验。

build_m08_assets.py生成种子及统一DDL中的M08块；build_m08_document.py生成新Word及Markdown；render_m08_word.ps1为隐藏只读Word导出回退。m08_审阅缓存仅存排版检查中间件，不是正式交付件。最终页图检查状态见m08_验证结果.json。
