# M17 Judge 隔离迁移工具

本目录中的 `split_judge_dataset.py` 用于把V0.1虚拟用户测试来源拆分成两个不同信任域：

- `scenario-controller-*.zip`：包含完整 `agent_visible.json`，只供Scenario Controller读取；不得直接挂载给业务Agent。
- `judge-private-*.zip`：包含 `oracle_private.json`、原始混合ZIP和含隐藏真值/预期状态的来源DOCX；只上传到独立Judge私有仓库。
- `agent-package-receipt-*.json`：公开回执，不含Oracle内容或Oracle SHA。

## 运行

从主工程仓库根目录运行，输出目录必须在Git工作树外：

```powershell
$RepoRoot = (Get-Location).Path
$Zip = Join-Path $RepoRoot '90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip'
$Docx = Join-Path $RepoRoot '90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx'
$Out = Join-Path $env:USERPROFILE 'Judge-Isolation'

python '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/split_judge_dataset.py' `
  --source $Zip `
  --private-source-docx $Docx `
  --output-dir $Out
```

默认校验两份来源文件的冻结SHA256。若SHA不匹配，工具拒绝继续；不要通过随意更改期望SHA绕过来源核验。

## 安全边界

- 工具不会把Oracle内容或Oracle SHA写入公开回执。
- 工具拒绝把输出写入源Git工作树，避免误提交Judge包。
- Judge包保留原始ZIP和DOCX，供独立审计；这两个原件只存在于Judge私有域。
- Scenario Controller包包含完整300日时间表，**不是业务Agent输入**。业务Agent每次只能收到当前病例/当前虚拟日的最小投影。
- `project_current_turn()` 是供评测控制器使用的纯函数参考，不代表已部署的生产API或四角色运行服务。

## 本地单元测试

```powershell
$ToolDir = '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持'
$env:PYTHONPATH = (Get-Location).Path + '/' + $ToolDir
python -m unittest discover -s ($ToolDir + '/tests') -v
```

当前9项合成单元测试通过。它们不替代真实GitHub权限、全refs历史清理、Agent拒绝读取、Judge允许读取或M17物理隔离验收。