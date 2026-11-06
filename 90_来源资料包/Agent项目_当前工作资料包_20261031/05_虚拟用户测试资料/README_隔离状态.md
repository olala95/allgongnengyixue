# 虚拟用户测试资料｜Judge隔离状态

> 内部工程说明

本目录曾关联两份Judge-private原始来源资产。精确文件名、路径、归档成员清单和SHA256指纹只保存在Judge私有manifest，不在工程仓库披露。

1. JUDGE_PRIVATE_SOURCE_01：混合来源归档，包含场景输入与私有Oracle载荷。
2. JUDGE_PRIVATE_SOURCE_02：隐藏真值、逐日预期状态/行动和禁止行为的来源文档。

**当前状态：SOURCE ASSETS MIGRATED / DERIVED CACHE COPIES FOUND / P0 OPEN / HOLD。** 原始来源已迁移至独立Judge私有域；源SHA与结构校验在Judge私有域完成。本PR从当前分支树移除原始来源，只保留Scenario Controller输入。历史分支中曾发现派生缓存副本，已纳入全refs历史清理清单；本README不是权限控制证明。

在PR合并、全refs历史改写、Codex/业务Agent真实身份DENY、Judge Runner ALLOW和旧clone/缓存清理完成前：

- 不得将本仓库整体挂载给业务Agent或盲测运行环境。
- 不得把私有原件放入Agent Prompt、RAG、普通CI工件、日志或业务运行镜像。
- agent_visible.json的完整300日时间表只供Scenario Controller使用；业务Agent每次只接收当前虚拟日的最小事件投影。
- Judge真值必须由Independent Judge Runner在独立权限域中读取。

实施步骤、私有路径与指纹清单、拆分工具和验收矩阵见[Judge真值隔离实施方案与迁移Runbook](../../../00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md)。
