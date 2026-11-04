# 虚拟用户测试资料｜Judge隔离状态

> 内部工程说明

本目录中的两份原始资产已被识别为Judge-private来源：

1. `健康管理Agent_10人30天虚拟测试资料包_V0.1.zip`：同时含场景输入和`oracle_private.json`。
2. `健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx`：正文含10个虚拟用户的隐藏真值、逐日预期状态/行动和禁止行为。

**当前状态：SOURCE ASSETS MIGRATED / DERIVED CACHE COPIES FOUND / P0 OPEN / HOLD。** 原始ZIP、原始DOCX和独立Oracle已复制到 `olala95/allgongnengyixue-judge-private`，源SHA256和结构校验通过。本PR从当前分支树移除两份混合原件，并仅保留Scenario Controller输入。主分支尚未合并此PR。对12个分支复核又发现4份历史提取副本（其中一份是完整Oracle JSON文本，另有一份是完整300日场景调度副本（仅Scenario Controller可读）），这些派生文件也已列入全refs历史清理清单；README不是权限控制证明。

在PR合并、全refs历史改写、Codex/业务Agent真实身份DENY、Judge Runner ALLOW和旧clone/缓存清理完成前：

- 不得将本仓库整体挂载给业务Agent或盲测运行环境。
- 不得把上述原件放入Agent Prompt、RAG、普通CI工件、日志或业务运行镜像。
- `agent_visible.json`的完整300日时间表只供Scenario Controller使用；业务Agent每次只接收当前虚拟日的最小事件投影。
- Judge真值必须由Independent Judge Runner在独立权限域中读取。

实施步骤、文件SHA、拆分工具、Git历史清理和验收矩阵见[Judge真值隔离实施方案与迁移Runbook](../../../00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md)。