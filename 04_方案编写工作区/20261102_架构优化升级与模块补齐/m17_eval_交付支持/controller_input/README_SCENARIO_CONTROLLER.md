# Scenario Controller 输入资产

**仓库可见性：Public。** 本目录中的 `agent_visible.json` 是公开的合成场景输入，包含10个案例、300个日级节点；它不含Oracle、隐藏真值或预期判分结果。由于完整未来日程已经公开，它不是保密的留出测试集。

**运行时信任域：Scenario Controller only。** 这里的“only”是运行时角色边界，不是GitHub访问控制。任何能访问公开仓库的人都能读取该文件；业务Agent不得直接挂载、克隆、检索或读取完整文件。

Scenario Controller必须逐次按 `case_id + virtual_day` 读取并生成当前日最小 `PatientTurn` 投影。业务Agent只可收到当前病例当前虚拟日的允许披露信息，不得收到完整日程、未来事件或其他病例内容。

隐藏真值、逐日预期结果、原始混合ZIP、含隐藏真值的DOCX及其私有完整性指纹均保存在独立私有仓库 `olala95/allgongnengyixue-judge-private`。原始源SHA-256、Oracle SHA-256及受限派生文件Git Blob指纹仅存在私有 `manifest.judge.json` 和受限本地证据中；公开manifest只允许包含公开 `agent_visible.json` 自身的SHA-256。

## 当前资产

- `agent_visible.json`：公开的完整场景控制器输入（10个案例、300个日级节点）。
- `manifest.agent.json`：公开校验与使用约束；只记录公开输入自身的完整性指纹，不含私有源/Oracle指纹。
- `scenario_day_manifest.json`：公开的调度元数据，不含Oracle。

## 强制运行规则

1. 业务Agent不得读取完整 `agent_visible.json`。
2. 每次只投递当前 `case_id + virtual_day` 的最小 `PatientTurn`。
3. 不得将完整场景表复制到Agent Prompt、RAG、普通CI工件、日志或运行镜像。
4. 不得把公开场景输入当作秘密基准；盲测必须使用另行保留在私有Judge域的未公开场景。
5. 业务Agent、Codex和普通CI均不得读取私有Judge仓库；Judge Runner权限仍需独立实测。

## 当前状态

- 公开场景输入与私有Judge真值已分离（静态资产层面）。
- 主仓库当前树扫描：21/21分支tip不含已知7条受限路径；17个PR refs中仍有6个最新tree可读取受限路径、11个当前tree干净。
- 当前远端全历史对象扫描、Stage A2、远端历史清理、真实身份DENY/ALLOW和M17四角色运行隔离仍未完成。
- P0保持 `OPEN / HOLD`。
