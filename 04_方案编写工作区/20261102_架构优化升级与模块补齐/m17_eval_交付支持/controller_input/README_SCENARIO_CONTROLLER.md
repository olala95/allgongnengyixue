# Scenario Controller 输入资产

**信任域：Scenario Controller only。** 本目录的 `agent_visible.json` 是完整的10案例、300日场景调度输入，不是业务Agent、Codex Prompt或RAG输入。

Scenario Controller必须逐次按 `case_id + virtual_day` 读取并生成当前日最小 `PatientTurn` 投影。业务Agent只可收到当前病例当前虚拟日的允许披露信息，不得收到完整日程、未来事件或其他病例内容。

隐藏真值、逐日预期结果和含隐藏真值的原始DOCX已迁入独立私有仓库 `olala95/allgongnengyixue-judge-private`。本目录不包含Oracle正文或Oracle SHA。

## 当前资产
- `agent_visible.json`：完整场景控制器输入（10个案例、300个日级节点）。
- `manifest.agent.json`：公开校验与使用约束；不包含Oracle SHA。

## 当前状态
- 源ZIP和DOCX的私有副本已上传并通过源哈希/结构校验。
- 本目录仅保存控制器输入；业务Agent直读权限必须由运行时隔离保证。
- 主仓库全部分支历史尚未清理；本PR只清理当前分支树，P0仍为OPEN / HOLD。
