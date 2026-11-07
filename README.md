# 功能医学健康管理 Agent｜项目首页

> **项目现在只做一件事：把功能医学全链路方案收敛为一套可审查、可交接、可用合成数据验收的工程规格。** 目前仍处在方案与工程准入阶段，**不是已完成产品，也未批准正式产品编码或生产发布**。不要再平行扩写新的总设计、总台账和重复副本。

## 先看这里：3个入口就够了

1. **了解项目做什么**：[项目资料导航](00_先看这里.md) → [ARCH V1.4当前可见候选总控（Markdown）](01_项目总控/01_项目总控与唯一架构基线裁决清单_V1.4候选版.md)。
2. **核对机器契约**：[SingleSource使用说明](00_权威合同_SingleSource/README_契约使用与隔离运行.md)。PR #17的Draft分支已完成SingleSource根目录归位、01—09号核心Markdown规格归位、10份DOCX快照归档、7份修订前快照归档及32个一次性辅助脚本归档；所有原文件Blob内容保留，未修改main。PR #14的11文件Judge安全修订已快进集成到PR #17分支，PR #16仍堆叠在PR #17基线上。PR #17当前为114个变更文件/117个提交，尚未合入main；合入前main继续保留原路径。不得复制第二份权威源。
3. **知道下一步办什么**：[GitHub Issues/PR逐项处置清单](00_文件管理/10_GitHub_Issues与PullRequests逐项处置清单_V1.0_20261105.md) → [P0 Judge隔离Issue #11](https://github.com/olala95/allgongnengyixue/issues/11)。

**不需要从01、02、03、04、90、99目录逐份阅读几百个文件。** 先按上面入口理解目前的候选基线、未决项、仓库状态。其他文件只在需要追溯具体模块时打开。

## 当前阶段和版本，不要混用

| 对象 | 现在采用的阅读定位 | 状态 |
| --- | --- | --- |
| 全局架构 | `ARCH-20261102-V1.4-CANDIDATE` | S1候选；未批准 |
| 机器合同 | 仓库根目录`00_权威合同_SingleSource/`（PR #17候选归位），`1.4.0-candidate.2` | 唯一当前可见候选来源；非生产DDL |
| 正式留存在main的开发台账 | 11号`V0.2.xlsx`：32任务，Pack0—9 | 不等于已开发 |
| [PR #3](https://github.com/olala95/allgongnengyixue/pull/3)的工作簿 | V0.3候选：43任务、129条EV | 仅PR分支候选；非main现行台账 |
| [PR #16](https://github.com/olala95/allgongnengyixue/pull/16)的映射 | V0.4目标：47任务、141条EV | 候选映射，**不是已有V0.4工作簿** |
| CR/Owner/医学规则/正式M17 | 以对应裁决和可复核执行证据为准 | 未审批项保持HOLD/NOT_APPROVED/NOT_RUN |

**测试层级不能偷换：** 静态/Mock/合成PG16/参考模型PASS，不等于正式M17独立评测、真实业务端到端、专业审查或生产放行。开发、测试和评测阶段只用合成虚拟用户、模拟档案及隔离环境，不招募真实用户试验。

## 为什么看起来乱：5个开放PR在做不同的事（PR #14已集成到PR #17，PR #15已关闭）

| PR | 唯一职责 | 现在怎么处理 |
| --- | --- | --- |
| [#9](https://github.com/olala95/allgongnengyixue/pull/9) | 全局架构/GDEC-04、M02-R/M10/HFG/事实链工程规格 | **重点保留**；Schema/DDL独立审查 |
| [#16](https://github.com/olala95/allgongnengyixue/pull/16) | M03长期记忆/M04自主运行详细规格 | 保留，须与#9对齐Owner、状态和事件 |
| [#3](https://github.com/olala95/allgongnengyixue/pull/3) | 七大方向研究、M16差异、V0.3候选台账 | 保留；避免和#9/#16改出多套索引 |
| [#2](https://github.com/olala95/allgongnengyixue/pull/2) | 大型P0/P1综合候选资产 | **不能整体合并**；按专业模块/合同拆分 |
| [#17](https://github.com/olala95/allgongnengyixue/pull/17) | SingleSource物理归位 + PR #14的P0 Judge安全修订 | **当前集成候选**，Draft；114个文件/117个提交，静态CI两次PASS，尚未合入main |

当前5个开放PR（#2/#3/#9/#16/#17）均为Draft；PR #14已并入PR #17分支，GitHub标记merged=true，但这只代表进入PR #17候选分支，**不是进入main**。**不要靠PR编号、文件名版本号或CI绿灯判断哪一版“正式生效”**。

## 真正的执行顺序：先收口，不再扩写

1. **P0先行（Issue #11）**：按[Judge隔离Runbook](00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md)重新完成Stage A2、源文件保全与独立权限验收；远端历史改写必须另行按已审查的实际refs和变更窗口批准，不能推送过期镜像。
2. **统一架构和模块Owner**：以#9的GDEC-04为候选工程细规，对照#16的M03/M04；将对象Owner、事实流、事件、记忆、计划和审核边界冲突逐项裁决。
3. **统一任务台账**：核对#3的V0.3工作簿和#16的V0.4新增映射，确认任务ID/Pack/验收映射；保留一个权威工作簿，未批准不覆盖main的V0.2。
4. **拆分#2后才决定合入**：把P0、P1、机器契约、运行时参考和执行证据拆开审查。避免150文件的大包覆盖已经独立完善的规格。
5. **继续审查PR #17集成候选**：根目录唯一SingleSource、脚本引用和索引已完成静态检查；PR #14的P0 Judge安全修订已集成，PR #16仍堆叠于#17。PR #2/#9的旧路径合同增量须单独迁移，不能恢复旧目录。任何删除必须有可回退记录。**不按“旧”字删除原件、审批证据或历史版本。**

正式编码、生产MCP、生产数据库迁移和真实用户试验目前都**不在本轮工作范围**。

## P0安全红线（2026-11-05）

M17独立Judge原始资产已迁入[私有Judge仓库](https://github.com/olala95/allgongnengyixue-judge-private)，但**隔离尚未验收通过**：

- 21/21个分支tip当前树对已知7条受限路径检查清洁；这**不能说明Git历史安全**。
- 17个GitHub PR refs中仍有6个可读取受限路径、11个当前树干净；21个分支tip均未发现7条直接路径。17个归档分块在旧Stage A改写镜像中仍可达；本轮新扫描仅检查当前ref树，不代表已完成当前远端全历史对象扫描。
- Stage A2、远端历史清理、GitHub Support处理、Agent身份DENY/Judge ALLOW、四角色运行隔离和独立PG16 Judge验证仍未完成。
- **P0 OPEN / HOLD。** 不得把全仓作为业务Agent/RAG可读资料，也不得将Oracle、完整未来场景或独立判分答案复制入Prompt、普通CI、日志和生成文档。
- `controller_input/agent_visible.json`是公开合成输入（10案例/300日），不含Oracle；“Controller only”是运行时边界，不是GitHub ACL。完整日程已公开，不可当作保密留出测试集；业务Agent只能接收当前日投影。
- 原始ZIP/DOCX/Oracle SHA-256及受限派生Git Blob指纹属于私有完整性元数据，只保存在Judge私有manifest；公开工程材料不得展示这些指纹。
- **PR #14脱敏修订已进入PR #17当前候选树**：PR #17的11个安全审计文件已知私有SHA-256/Git Blob指纹扫描0命中；公开main仍有4个关键审计文件命中旧指纹。当前树脱敏不等于历史清理，Stage A2仍须扫描全部可达历史对象。P0完成前不得合入main，也不得把PR #17静态CI通过等同于安全验收。

证据与操作边界：[Stage A / A2复核记录](00_文件管理/11_Judge历史清理阶段A与A2复核记录_V1.0_20261105.md) · [Issue #11](https://github.com/olala95/allgongnengyixue/issues/11)。

## 自托管 Runner：安装与首轮执行

此接入是 CI 基础设施候选，尚未注册运行器、尚无真实 Job 日志，不代表 Stage A2、PG16、M16 或 M17 验收通过。

1. 使用独立的 Ubuntu 22.04/24.04 x64 测试虚拟机及专用非 root 用户。普通 Runner 不得持有 Owner 的 GitHub CLI 登录、个人 Token、Judge 私有输入或生产数据库凭据。Windows 用户可先运行[只读宿主预检](.github/runner/preflight-windows.ps1)；该脚本不安装 WSL 或修改系统设置。
2. 在测试虚拟机内，从此 PR 检出的仓库运行 `bash .github/runner/setup-linux.sh check`。检查通过或确认缺少的依赖后，运行 `bash .github/runner/setup-linux.sh install`。安装模式通过 Ubuntu 软件源安装依赖、核验官方 Runner 归档 SHA256；为测试用户增加 Docker 组权限前，会明确提示其等价于该虚拟机内 root 权限并要求本机确认。
3. 安装脚本提示时，在日常浏览器打开本仓库 Settings → Actions → Runners → New self-hosted runner，选择 Linux / x64，仅把配置命令里的短时注册令牌粘贴到本机隐藏输入。不要把令牌发到聊天、提交文件或日志；不要用 PAT 代替。脚本不登录 Owner 账号、不保存 Owner Token，也不安装 Runner 常驻服务。
4. 保持前台终端运行。Runner 标签为 `self-hosted, Linux, X64, fm-ci`。退出后可运行 `bash .github/runner/setup-linux.sh start`，仅复用本仓库的既有注册。
5. 安装分支 `ci/self-hosted-runner-20261106` 的同仓库 Owner PR 首次只运行 `runner-smoke`：记录实际执行身份，检查本地 Docker、Python、PostgreSQL 客户端，并执行一个无网络、无挂载的 PostgreSQL 16 一次性容器。只有取得 `RUNNER_SMOKE_PASS` 日志，才能记为连通验证通过。
6. 首轮通过后，给该 PR 添加 `runner:static` 标签执行原有静态检查及原有 M16 PR-base 不变性检查。**不要在 PR #33 上添加 `runner:pg16`**：PR #33 以 cleanup 为基线，不包含 PR #28 新增的 Issue #26 两个测试文件。PG16 必须在 Runner smoke PASS 后，单独把经过审查的自托管 Runner 路由补丁应用到 PR #28，并限定仅允许仓库 Owner 触发 PR #28 分支的自托管 Job，再对 PR #28 执行真实验收。普通其他 PR 保持原有托管 Runner 路由，不自动交给自托管机。

工作流尚未进入默认分支时，不能依赖 `workflow_dispatch` 按钮/API 启动新工作流。此阶段使用上述 PR 事件；手动输入 `smoke / static` 留作默认分支正式纳入后的入口；PG16 在PR #28独立验收分支执行，不在Runner安装PR上执行。复用的 PG16 工作流仅把执行机器改为自托管模式，全部原有 SQL/并发测试及原始证据输出保留。连接目标仍是工作流创建的 `fm_v14_synthetic_i26` 服务容器。

**执行边界：** Runner 安装、在线状态、最小连通、静态检查、真实 PG16 分别验收；失败保留真实日志，不降级为通过。Stage A2 的私有输入和历史改写继续按独立 Runbook 执行，不放入普通 CI；本接入不修改 SingleSource、M16 权威合同、main 或 PR 合并状态。

## 文件管理规则

- **只改现有权威Markdown与SingleSource中的对应SQL/Python/Schema**；未经明确要求，停止批量生成新DOCX、XLSX、截图JSON和重复“总方案”。
- 旧Word/Excel、审查记录、源码快照及执行证据分别按“历史原件/候选/受控证据”保存，**不因为旧就删除**；渲染缓存、可重建中间物无需进入正式Git。
- 根目录定位：`00_文件管理`索引审计，`01_项目总控`历史总控，`02_架构与跨模块契约`跨模块与CR，`03_模块方案`模块补充，`04_方案编写工作区`开发交接、测试源码与验证证据，`05_新资料收件箱`新收资料，`90_来源资料包`来源原件，`90_归档与历史`历史DOCX快照、修订前副本和一次性辅助脚本，`99_审阅缓存`历史审阅/审计资产。
- 具体文件追溯：[全量文件索引](00_文件管理/03_全量文件索引.md)；此前清理记录：[2026-11-04整理](00_文件管理/05_全库整理与清理记录_20261104.md)。

> 本页只是项目阅读与整理规则，不修改模块职责、CR审批、医学规则或任何运行/验收结论。

