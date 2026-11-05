# M07 M09 M11 M17候选交付说明

本轮新增07号计算与求解规格、08号正式计划与专业审核规格；原Word、旧种子与历史验证件保持原样。统一SQL、Python、JSON Schema、Ownership与契约清单作授权增量。全部文件均在本候选工作区。

M07负责可追溯Decimal计算；M09保持全部安全硬约束，区分MILP IIS、CP-SAT不可满足核心和UNKNOWN；M11拥有不可变正式计划；M17拥有技术回执、队列及专业决定。修改后批准必须创建新版本、重验、取得该新版APPROVED并重新用户确认。付款不构成激活或K1生产许可。

## 代码与复现

- `../../00_权威合同_SingleSource/core_contracts.sql`：四模块新增31张PG16隔离表、RLS、复合外键、不可变/CAS及本地激活守卫。
- `core_schemas.py`与自动生成的`core_contracts.schema.json`：严格合同；参数名绑定精确事实版本，数值使用十进制字符串，正式内容和完整依赖指向不可变快照。
- `m07_m09_m11_m17_reference.py`：纯函数合成参考，不是生产服务。小型穷举必须显式开启，不能充当MILP、CP-SAT或IIS实现。
- `tests/test_m07_m09_m11_m17_contracts.py`：计算、营养/批次/预算/文字、安全审核、同版确认、K1门禁负向回归。
- `tests/pg16_m07_m09_m11_m17_regression.sql`：7项预备数据库断言，尚未执行；只可在全新`fm_v14_synthetic_*` PG16合成库运行并回滚。

运行以下脚本只修改候选文件、运行本地合成断言，不连接数据库：

```powershell
python ./add_m07_m09_m11_m17_sql.py
python ./verify_m07_m09_m11_m17_delivery.py
```

使用SingleSource/requirements-candidate.txt规定的Python依赖；本轮使用Codex捆绑Python。Word构建脚本另需python-docx，并导入此前只读Spec格式类。渲染脚本用隐藏、只读Word导出，页图仅供内部检查。不要运行旧模块verifier覆盖当前增量清单；旧交付hash保持其历史时点含义。

## 验收范围

当前为S1未审批候选。PG16执行、外键/RLS/触发器/并发、真实MILP IIS、CP-SAT核心与超时、B/C端身份和专业资质验真、完整激活Unit of Work与K1端到端均未执行或未实现。SQL本地守卫不证明外部签名、实时机构/监护关系及全量远端依赖，认证Port仍须完成这些工作。

CR-032/033及生产医学策略保持OPEN_NOT_APPROVED。旧M03 PORT_ONLY描述是前一阶段记录；本轮用户明确要求增加的M11物理表及读Port绑定详见08号规格，没有重写M03原件。

最终测试、原件保护、25页视觉检查和hash见`m07_m09_m11_m17_验证结果.json`、`m07_m09_m11_m17_原件保护核验.json`及`m07_m09_m11_m17_delivery_manifest.json`。
