# 功能医学健康管理 Agent 项目资料

本仓库主要保存项目方案、架构、模块工程规格、开发任务包、合成测试与验收证据、来源原件和必要审计记录。它目前不是可直接部署的完整产品代码库。

## 当前基线与状态

- 当前架构集合：ARCH-20261102-V1.4-CANDIDATE，仍为S1候选；不代表已批准、已实现或生产放行。
- **M17 Judge隔离仍为P0 OPEN / HOLD**：私有源资产已迁移，PR #13已合并，14/14分支tip当前树均不含7个受限路径；但Git历史及6个GitHub PR refs仍可读取旧文件，历史/PR引用清理、真实身份DENY/ALLOW和四角色/PG16运行验收均未完成。
- 2026-11-03新增A02动态领域能力、共享循证与M05 MCP补充规格；跨文件审查和新增任务映射已保存。
- 11号开发台账V0.2仍为32任务、Pack0—9；13号文件只是V0.3补充映射，不能当作工作簿已经更新。
- CR-032/CR-033、Owner签核、医学规则发布及生产权限仍按各文件状态执行；不得由文件整理改变审批状态。
- 真实PG16、生产MCP、完整业务Agent、CI和端到端专业审核的未运行项目仍为NOT_RUN/HOLD。

## 阅读入口

- [项目资料导航](00_先看这里.md)
- [最新架构升级、模块补齐与开发入口](04_方案编写工作区/20261102_架构优化升级与模块补齐/README_本轮修改清单与阅读顺序.md)
- [2026-11-02架构整合修订入口](04_方案编写工作区/20261102_架构整合修订/README_本轮修订与阅读顺序.md)
- [当前全量文件索引](00_文件管理/03_全量文件索引.md)
- [本轮全库整理记录](00_文件管理/05_全库整理与清理记录_20261104.md)
- [第二轮版本与目录治理审查](00_文件管理/07_第二轮版本与目录治理审查_20261104.md)
- [P0 Judge真值隔离实施方案与迁移Runbook](00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md)
- [P0 Judge隔离跟踪Issue #11](https://github.com/olala95/allgongnengyixue/issues/11)
- [删除文件逐项清单及Git Blob指纹](00_文件管理/06_清理删除清单_20261104.csv)

## 目录职责

| 目录 | 内容 |
| --- | --- |
| 00_文件管理 | 当前文件索引、历史归档记录、完整性与清理审计 |
| 01_项目总控 | 历史总控快照与版本说明；当前候选入口在04工作区 |
| 02_架构与跨模块契约 | 架构候选、CR-032/033、双侧架构和跨模块协作 |
| 03_模块方案 | M00、M01、M02、M04、M05等模块规格、任务包和模块级版本入口 |
| 04_方案编写工作区 | 当前候选规格、SingleSource、测试源码、验证报告及必要执行回执 |
| 05_新资料收件箱 | 新收到但尚未归档的项目资料 |
| 90_来源资料包 | 原始来源文件和历史参考材料；来源归档不等于当前生效 |
| 99_审阅缓存 | DEV03历史快照、Pack0工具、上传/审阅/架构整合审计manifest与核验回执；不是业务代码 |

## Judge真值隔离（P0）

原始10人30天 ZIP、含隐藏真值的推演 DOCX 和独立提取的 `oracle_private.json` 已迁入私有仓库 [allgongnengyixue-judge-private](https://github.com/olala95/allgongnengyixue-judge-private)。本分支改为只保留Scenario Controller专用的完整场景输入：`04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/controller_input/`。该输入包含10个案例、300个日级节点，**只能由Scenario Controller读取，业务Agent每次只能收到当前病例/当前日的最小投影**。

**P0仍为OPEN / HOLD。** 私有资产已迁移并通过源完整性核验；PR #13已合并，全部14个分支tip当前树均不含7个受限路径。但Git旧提交及6个GitHub PR refs仍可读取旧对象；全历史改写、GitHub Support缓存/PR引用清理、Codex/业务Agent真实身份DENY、Judge Runner只读ALLOW、M17四角色隔离和PG16独立Judge均未完成。不得把本仓库整体挂载给业务Agent，也不得将Oracle放入Prompt、RAG、普通CI工件或日志。完整步骤见[Judge隔离Runbook](00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md)。

## 仓库维护规则

1. 正式原件、候选文档、测试源码、测试结果、审批记录和关键SHA256证据不得按“文件较旧”直接删除。
2. Word/Excel渲染PNG/PDF、OCR/全文提取TXT、工作簿inspect导出等可再生成产物不进入正式Git工作树；本地生成结果由.gitignore排除。
3. 一次性构建脚本在交付完成后应从工作区清理；可复用工具应放在明确的tools目录并有README、输入输出和运行说明。
4. 更新文档后必须同步总导航和全量索引；删除文件前检查引用、唯一性和是否存在原件。
5. 所有候选、审批和运行状态以文件正文及对应台账为准；整理操作不得升级任何状态。

2026-11-04清理范围、保留规则和逐项删除指纹见[全库整理记录](00_文件管理/05_全库整理与清理记录_20261104.md)。

## 按任务快速定位

| 当前要处理的事项 | 唯一入口 |
| --- | --- |
| P0 Judge真值隔离、历史refs和权限门禁 | [Issue #11](https://github.com/olala95/allgongnengyixue/issues/11) · [Judge隔离Runbook](00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md) · [逐项处置清单](00_文件管理/10_GitHub_Issues与PullRequests逐项处置清单_V1.0_20261105.md) |
| 全局架构与GDEC-04工程规格 | [PR #9](https://github.com/olala95/allgongnengyixue/pull/9) |
| 七大方向研究、R7去重与V0.3工作簿 | [PR #3](https://github.com/olala95/allgongnengyixue/pull/3) |
| M03长期记忆与M04自主运行 | [PR #16](https://github.com/olala95/allgongnengyixue/pull/16) |
| P1-A至P1-F开发前规格（当前仍不编码） | [Issue #12](https://github.com/olala95/allgongnengyixue/issues/12) |
| Owner/CR与数据库准入 | [Issue #4](https://github.com/olala95/allgongnengyixue/issues/4) |
| 医学安全与循证专业审查 | [Issue #5](https://github.com/olala95/allgongnengyixue/issues/5) |
| M17正式评测注册 | [Issue #6](https://github.com/olala95/allgongnengyixue/issues/6) |

## 仓库整理执行顺序

1. P0 Judge历史/PR refs与真实身份权限验收；未完成前保持HOLD。
2. GDEC-04候选规格收口，合同/DDL变更独立审查。
3. M03/M04与GDEC-03、M00/M02/M08/M11/M17完成唯一Owner和任务映射。
4. 七大方向研究与V0.3台账独立收口。
5. 拆分大型PR #2，禁止整体合并。
6. 将PR #15的导航价值吸收进本README后再退役重复PR。

## P0 Judge隔离最新状态（2026-11-05）

- 当前分支tip树级扫描：19/19清洁；Git标签：0。
- GitHub PR refs：17个，其中6个仍能读取受限路径。
- 本地Stage A已处理967个提交/27个refs，7条直接路径零命中；但17个归档分块仍可达，Stage A2必须重新执行。
- 旧Stage A快照已过期，尚未远端force-push；P0继续OPEN / HOLD。
- [Stage A / Stage A2复核记录](11_Judge历史清理阶段A与A2复核记录_V1.0_20261105.md) · [P0 Issue #11](https://github.com/olala95/allgongnengyixue/issues/11)
