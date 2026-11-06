# M17 Judge 隔离迁移工具

本目录中的 split_judge_dataset.py 用于把虚拟用户测试来源拆分成两个不同信任域：

- scenario-controller-*.zip：包含完整 agent_visible.json，只供Scenario Controller读取；不得直接挂载给业务Agent。
- judge-private-*.zip：包含私有Oracle载荷、原始来源归档和隐藏真值来源文档；只上传到独立Judge私有域。私有成员名由Judge私有manifest在运行时提供。
- agent-package-receipt-*.json：仅包含Scenario Controller包和公开场景输入的完整性信息，不包含混合来源归档SHA、Oracle内容或Oracle SHA。

## 运行

从主工程仓库根目录运行。输入路径、期望SHA256和私有Oracle成员名必须由受限本地启动器从Judge私有manifest注入；不得把这些值写入命令历史、工程文件、Issue、PR或普通日志。

~~~powershell
$RepoRoot = (Get-Location).Path
$Out = Join-Path $env:USERPROFILE 'Judge-Isolation'

$RequiredVars = @(
  'JUDGE_PRIVATE_ARCHIVE_PATH',
  'JUDGE_PRIVATE_DOCX_PATH',
  'JUDGE_EXPECTED_SOURCE_SHA256',
  'JUDGE_EXPECTED_DOCX_SHA256',
  'JUDGE_ORACLE_MEMBER_NAME'
)
foreach ($Name in $RequiredVars) {
  if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($Name))) {
    throw "Missing private Judge runtime setting: $Name"
  }
}

python '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/split_judge_dataset.py' --source $env:JUDGE_PRIVATE_ARCHIVE_PATH --private-source-docx $env:JUDGE_PRIVATE_DOCX_PATH --output-dir $Out --expected-source-sha256 $env:JUDGE_EXPECTED_SOURCE_SHA256 --expected-docx-sha256 $env:JUDGE_EXPECTED_DOCX_SHA256 --oracle-member-name $env:JUDGE_ORACLE_MEMBER_NAME
~~~

**不提供默认期望SHA256。** 缺少任一私有运行时参数或SHA格式不正确时，工具拒绝继续；SHA不匹配时只报告校验失败，不打印期望值或实际值。

## 安全边界

- 工具不会把Oracle内容、私有来源SHA或Oracle SHA写入Scenario Controller包、公开回执或CLI返回结果。
- 私有Judge包的manifest可保留私有来源指纹；该包必须写入Git工作树之外的Judge私有目录。
- 工具拒绝把输出写入源Git工作树，避免误提交Judge包。
- Scenario Controller包包含完整300日时间表，不是业务Agent输入。业务Agent每次只能收到当前病例/当前虚拟日的最小投影。
- project_current_turn()是供评测控制器使用的纯函数参考，不代表已部署的生产API或四角色运行服务。

## 本地单元测试

~~~powershell
$ToolDir = '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持'
$env:PYTHONPATH = (Get-Location).Path + '/' + $ToolDir
python -m unittest discover -s ($ToolDir + '/tests') -v
~~~

合成单元测试只使用虚构成员名和合成数据，不读取Judge私有manifest，不替代真实GitHub权限、全refs历史清理、Agent拒绝读取、Judge允许读取或M17物理隔离验收。
