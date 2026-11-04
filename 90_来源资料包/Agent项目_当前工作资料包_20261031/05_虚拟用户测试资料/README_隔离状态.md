# 虚拟用户测试资料｜Judge隔离状态

> 内部工程说明

本目录中的两份原始资产已被识别为Judge-private来源：

1. `健康管理Agent_10人30天虚拟测试资料包_V0.1.zip`：同时含场景输入和`oracle_private.json`。
2. `健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx`：正文含10个虚拟用户的隐藏真值、逐日预期状态/行动和禁止行为。

**当前状态：P0 OPEN / HOLD。** 两份原件暂时仍在主工程仓库，尚未迁移到独立Judge私有仓库，也尚未清理Git历史。此README只是提醒，不是权限控制。

在迁移、历史改写、真实身份DENY测试和旧clone/缓存清理完成前：

- 不得将本仓库整体挂载给业务Agent或盲测运行环境。
- 不得把上述原件放入Agent Prompt、RAG、普通CI工件、日志或业务运行镜像。
- `agent_visible.json`的完整300日时间表只供Scenario Controller使用；业务Agent每次只接收当前虚拟日的最小事件投影。
- Judge真值必须由Independent Judge Runner在独立权限域中读取。

实施步骤、文件SHA、拆分工具、Git历史清理和验收矩阵见[Judge真值隔离实施方案与迁移Runbook](../../../00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md)。