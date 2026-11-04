# 功能医学健康管理 Agent 项目资料

本仓库保存项目研究、总体架构、模块工程规格、开发任务、合成测试、验收证据和必要审计记录。**当前仍处于方案完善与开发准入阶段，不是已完成部署的产品代码库。**

## 从这里开始

| 目标 | 唯一入口 |
|---|---|
| 先了解项目当前结构和阅读顺序 | [项目资料导航](00_先看这里.md) |
| 查看当前架构升级、模块补齐和开发工作区 | [架构升级与模块补齐总入口](04_方案编写工作区/20261102_架构优化升级与模块补齐/README_本轮修改清单与阅读顺序.md) |
| 查找所有文件 | [全量文件索引](00_文件管理/03_全量文件索引.md) |
| 查看本次GitHub Issues/PR逐文件处置结论 | [Issues与Pull Requests逐项处置清单](00_文件管理/10_GitHub_Issues与PullRequests逐项处置清单_V1.0_20261105.md) |
| 查看仓库整理与历史清理记录 | [全库整理记录](00_文件管理/05_全库整理与清理记录_20261104.md) · [第二轮治理审查](00_文件管理/07_第二轮版本与目录治理审查_20261104.md) |

## 当前状态与不可越过的门禁

- 当前架构集合为 `ARCH-20261102-V1.4-CANDIDATE`，属于候选方案，不代表已批准、已实现或生产放行。
- **P0 Judge真值隔离仍为 OPEN / HOLD。** 私有Judge源资产迁移和当前分支tip清理已有证据，但Git历史、GitHub PR refs、权限ACL、真实身份DENY/ALLOW及四角色独立运行验收尚未全部完成。
- 2026-11-05最新复核指出：旧Stage A快照已过期，Stage A2必须重新执行；在复核完成前，不得宣称Git历史/PR refs已彻底清理。
- CR、模块Owner签核、医学专业审核、生产权限和M17正式注册均以对应审批记录为准；文件整理不改变审批状态。
- 真实应用端到端、未执行的PG16/接口/生产事件验收继续标记为 `NOT_RUN`、`BLOCKED` 或 `HOLD`，不得用静态测试或Mock结果替代。
- 开发和验证继续使用合成虚拟用户、模拟健康档案、Mock服务和隔离数据库；不招募真实用户或真实患者试验。

## 按当前任务定位

| 当前事项 | 入口 |
|---|---|
| P0 Judge历史、PR refs与权限隔离 | [Issue #11](https://github.com/olala95/allgongnengyixue/issues/11) · [Judge隔离Runbook](00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md) |
| 全局架构与GDEC-04工程规格 | [PR #9](https://github.com/olala95/allgongnengyixue/pull/9) |
| 七大方向研究、R7去重与V0.3工作簿 | [PR #3](https://github.com/olala95/allgongnengyixue/pull/3) |
| M03长期记忆与M04自主运行 | [PR #16](https://github.com/olala95/allgongnengyixue/pull/16) |
| P1-A至P1-F开发前规格（当前不编码） | [Issue #12](https://github.com/olala95/allgongnengyixue/issues/12) |
| Owner/CR与数据库准入 | [Issue #4](https://github.com/olala95/allgongnengyixue/issues/4) |
| 医学安全与循证专业审查 | [Issue #5](https://github.com/olala95/allgongnengyixue/issues/5) |
| M17正式评测注册 | [Issue #6](https://github.com/olala95/allgongnengyixue/issues/6) |

## 目录职责

| 目录 | 内容 |
|---|---|
| `00_文件管理` | 当前文件索引、版本治理、清理审计和历史记录 |
| `01_项目总控` | 历史总控快照与版本说明；当前候选入口以04工作区为准 |
| `02_架构与跨模块契约` | 总体架构候选、跨模块接口和CR |
| `03_模块方案` | M00、M01、M02、M04、M05等模块规格和任务包 |
| `04_方案编写工作区` | 当前候选规格、SingleSource、测试源码、验证报告和执行回执 |
| `05_新资料收件箱` | 尚未归档的新资料 |
| `90_来源资料包` | 原始来源与历史参考；来源归档不等于当前生效 |
| `99_审阅缓存` | 历史审阅快照和必要审计证据；不是业务代码或Agent知识库 |

## Judge真值隔离（P0）

原始虚拟用户资料及隐藏真值已迁移至独立私有仓库 [allgongnengyixue-judge-private](https://github.com/olala95/allgongnengyixue-judge-private)。主仓库只允许保留经过审查的最小化公开验收契约和受控Scenario Controller输入。

**P0仍为 OPEN / HOLD。** 不得把本仓库整体挂载给业务Agent；不得将Oracle、隐藏真值或完整未来场景放入业务Prompt、RAG、普通CI工件或日志。历史改写、旧PR refs处理、ACL独立验证、Codex/业务Agent身份DENY、Judge Runner只读ALLOW及M17四角色/PG16隔离验收完成前，不得关闭P0。

## 仓库维护规则

1. 正式原件、候选文档、测试源码、测试结果、审批记录和关键完整性证据不得仅因文件较旧而删除。
2. 可再生成的渲染图、OCR/全文提取、工作簿inspect导出等不进入正式Git工作树；本地生成结果由忽略规则排除。
3. 一次性构建脚本完成交付后清理；可复用工具放在明确的tools目录，并提供输入、输出和运行说明。
4. 更新文件时同步维护导航和索引；删除前检查引用、唯一性、原件位置和历史影响。
5. 所有候选、审批和运行状态以对应文件正文、台账和证据为准；整理操作不得升级任何状态。
6. 不整体合并超大型混合PR；按模块、合同、测试和依赖拆分，保持单一文件权威来源。
