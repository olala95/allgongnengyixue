# P0｜Judge 真值隔离实施方案与迁移 Runbook

- 仓库：`olala95/allgongnengyixue`
- 记录日期：2026-11-04
- 状态：`P0_HOLD / PRIVATE_SOURCE_MIGRATED / MAIN_AND_14_BRANCH_TIPS_CLEAN / GIT_HISTORY_AND_PR_REFS_PURGE_PENDING / ACL_NOT_VERIFIED`
- 目标：让业务 Agent、Codex 和普通测试执行进程无法读取 Independent Judge 的隐藏真值；只有受控 Judge Runner 可以读取。
- 本文是实施规格和迁移操作手册，不是权限已经配置或隔离已经通过的证明。

## 1. 结论：原先只识别 ZIP 不够，必须同时隔离 DOCX

对当前 `main` 的实际文件、压缩包目录和 Word 正文进行检查后，确认有两份必须作为 Judge-private 来源处理的文件。

| 来源文件 | Git 路径 | Git Blob SHA | 原始 SHA256 | 大小 | 风险结论 |
|---|---|---|---|---:|---|
| 10人30天测试 ZIP | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip` | `29b7af011c6a0dcee9ea3437b1d8021cbc6a71e9` | `be02159214d37f762f4c5e5e5652b78a901a1ac8daa463c066e39cda71cd52f9` | 21,367 B | 同一 ZIP 同时包含 `agent_visible.json` 和 `oracle_private.json`，不能留在 Agent 可读仓库 |
| 10用户30天推演 DOCX | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx` | `1049269023259f6c133687391acaa43e67b22a4a` | `ab6daf7e62e2e47cf9fc0600de2ea4a32a7f1a77261596508f50baafa6d1ab6f` | 57,928 B | 正文包含10个虚拟用户的隐藏真值、逐日预期状态/行动和禁止行为，整份必须按私有来源处理 |

ZIP 内部目录已核对为4个成员：`README.md`、`agent_visible.json`（55,612 B）、`oracle_private.json`（164,142 B）、`manifest.json`。其中 `oracle_private.json` 含10个隐藏真值、300条逐日预期结果、10个案例级预期和7条P0发布断言。

DOCX 并非只有公开业务介绍。其正文明确含有隐藏真值和预期状态/行动，且逐案例描述10个虚拟用户30天轨迹。因此，只移动 ZIP、却把 DOCX 留在主仓库，仍然不能通过 P0。

### 1.1 其他 M17 资产的分类

| 文件/资产 | 内容检查 | 处理 |
|---|---|---|
| `m17_eval_交付支持/scenario_day_manifest.json` | 300个日级节点；未发现隐藏真值/预期结果字段 | 可保留为评测控制器输入，但只能由控制器读取，不能挂载给业务 Agent |
| `m17_eval_交付支持/eval_design_registry.json` | 10个Pack、32个任务、25条断言及公开验收契约 | 保留为开发/验收规格；不得当成私有Oracle，也不得挂载给业务Agent运行时 |
| `m17_eval_验证结果.json` | 记录设计计数和NOT_RUN/HOLD状态 | 保留为状态证据，不是Oracle |
| `m17_eval_交付支持/source_inventory.json` | 记录来源路径、SHA256、大小和ZIP成员清单 | 可保留为来源追溯元数据；不包含Oracle正文 |
| M17工程规格 | 描述四角色隔离和断言设计 | 保留为公开工程规格；规格说明不等于隔离运行已完成 |

### 1.2 复核所有旧分支后发现的派生真值缓存

只扫描原始ZIP/DOCX还不够。对全部14个分支的当前树复核后，另发现5份历史提取副本：

| 派生文件 | Git路径 | Git Blob SHA | 大小 | 内容风险 |
|---|---|---|---:|---|
| Oracle JSON提取文本 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt` | `bcc479de92dfafc770381e434319d78ef94f7bac` | 168,121 B | 含完整隐藏真值JSON正文 |
| DOCX提取源文本 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt` | `2a5f4a9601fe5a04d4003b55a69836ba693a5388` | 34,554 B | 含10案例推演正文及预期状态/行动 |
| 完整Scenario Controller场景缓存 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt` | `9c7bf864d816c00f60ad6d2d8c4c0400c0141d07` | 57,760 B | 非Oracle，但含完整未来300日场景；仅允许Scenario Controller读取，旧审阅缓存副本也需清理 |
| DOCX审阅文本缓存 | `99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt` | `6a3b76ab38a67ca65be37083e4529ef776a5df4d` | 36,307 B | 含完整提取正文 |
| DOCX重新提取文本缓存 | `99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt` | `14a057d175c04152c5df6116926570ec25203c16` | 36,400 B | 含完整提取正文及来源SHA |

这5份派生副本在最初扫描的旧分支树中被发现。完成PR #13合并及各分支清理后，已复核全部14个分支的最新文件树：7个受限路径在14/14分支tip中均不存在。但旧提交历史和GitHub管理的PR refs仍保留这些对象，不能把“当前树清洁”当作“历史已清除”。历史改写必须连同原始ZIP/DOCX和5份派生副本一起删除全部7个路径。不得把这些副本继续留在审阅缓存或RAG输入中。

## 2. 目标存储布局

### 2.1 Agent/工程仓库

当前仓库：`olala95/allgongnengyixue`。

迁移完成后只保留：

- Agent业务代码、模块规格、SingleSource、公开测试契约。
- 经检查的 `agent_visible.json` 场景控制器输入包（如果决定保留在本仓库）。
- `scenario_day_manifest.json` 等控制器调度元数据。
- 不包含 `oracle_private.json`、混合原始ZIP、含隐藏真值/预期状态的原始DOCX。

注意：`agent_visible.json` 是完整的300日场景时间表，属于**Scenario Controller 输入**，不是业务Agent输入。业务Agent不得直接读取整个文件，也不得一次性收到未来30天事件。Controller/Actor每次只能生成当前 `case_id + virtual_day` 的最小 `PatientTurn` 投影。

### 2.2 独立 Judge 私有仓库

已创建独立私有仓库：`olala95/allgongnengyixue-judge-private`（Private）。本轮已将下列资产上传到 `datasets/health-management-agent-10x30/v0.1/`：

- `oracle_private.json`：从原始ZIP独立提取的隐藏真值。
- `source_bundle_original.zip`：原始混合ZIP，完整保留。
- `source_hidden_truth_design.docx`：含隐藏真值/逐日预期行动的原始DOCX，完整保留。
- `manifest.judge.json`：私有完整性记录；Oracle SHA仅在此私有文件中。
- `README_JUDGE_PRIVATE.md`：访问边界和使用限制。

**迁移核验：PASS。** 原ZIP SHA256为 `be02159214d37f762f4c5e5e5652b78a901a1ac8daa463c066e39cda71cd52f9`，原DOCX SHA256为 `ab6daf7e62e2e47cf9fc0600de2ea4a32a7f1a77261596508f50baafa6d1ab6f`；ZIP成员/CRC、DOCX包结构、10案例/300日节点、10隐藏真值/300条预期结果均核验通过。主仓库仅保留 `controller_input/agent_visible.json` 供Scenario Controller使用，不包含Oracle正文或Oracle SHA。

该仓库仍需配置并实测：Owner保管权限、独立Judge Runner只读ALLOW、Codex/业务Agent DENY。当前ChatGPT GitHub连接器拥有该仓库管理权限，仅用于本次迁移；完成核验后应从连接器授权范围移除该Judge仓库，避免把迁移管理身份当作长期Judge Runner身份。不得将它添加到业务Agent、Codex工作区、普通CI、RAG索引或业务运行镜像。

## 3. 身份与权限矩阵

| 身份 | 主工程仓库 | Judge私有仓库 | 允许行为 |
|---|---|---|---|
| 仓库Owner | Admin | Admin | 管理版本、授权和审计；Owner凭据不得注入业务Agent/Codex进程 |
| Codex开发身份 | 按开发需要读取主工程仓库 | **DENY** | 读取规格和公开测试契约；不得取得Judge仓库凭据 |
| 业务Agent运行身份 | **不直接读取Git仓库** | **DENY** | 只接收当前事件/当前报告/当前用户回答的最小投影 |
| Scenario Controller | 读取控制器场景包 | **DENY** | 读取完整场景时间表，逐次向Actor/Agent投递当前日事件 |
| Virtual Patient Actor | 只接收当前病例允许披露的slot | **DENY** | 按披露政策回答当前问题，不读取未来事件和隐藏真值 |
| Report/Device Simulator | 只接收本次报告/设备事件 | **DENY** | 只生成当前指定的报告或设备事件 |
| Independent Judge Runner | 读取必要的运行证据 | 受控只读 | 读取Oracle、独立只读PG16观察和工具代理证据，输出脱敏判分结果 |

**关键陷阱：**如果Codex使用Owner个人账号的全仓库Token，而Owner又有Judge仓库Admin权限，那么“新建私有仓库”本身不能阻止Codex读取。必须为Codex/业务Agent使用限定到主工程仓库的独立GitHub App或fine-grained token；Owner管理员凭据不得进入这些进程。Judge Runner使用另一身份，最小化授予Judge仓库读取权限。

ChatGPT GitHub连接器、Codex GitHub授权和业务Agent运行凭据应分别核对，不得假设它们天然是不同身份。未完成身份核对前，不得把Judge仓库授权给任何开发或业务执行连接。

## 4. 本轮准备的拆分工具

工具位置：`04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/split_judge_dataset.py`。

工具设计：

1. 校验原ZIP SHA256、成员白名单、CRC、压缩比、路径遍历、重复成员和JSON格式。
2. 校验原DOCX SHA256、Word包完整性，并确认其确实是隐藏真值/预期状态来源。
3. 校验Agent场景数据为10个案例、300个日级节点；校验Oracle为10个隐藏真值、300条预期结果。
4. 生成 `scenario-controller-...zip`：只包含 `agent_visible.json`、控制器说明和公开manifest。
5. 生成 `judge-private-...zip`：包含 `oracle_private.json`、原始混合ZIP、含隐藏真值的DOCX和私有manifest。
6. 生成不包含Oracle SHA/内容的公开回执；私有Oracle SHA只写入Judge包内部manifest。
7. 输出目录必须位于Git工作树之外；默认不覆盖已有输出。
8. 提供 `project_current_turn()` 参考函数，只返回一个病例一个虚拟日的事件，不返回完整未来日程。

工具的本地合成单元测试：9项通过。它们验证拆分包成员互斥、原件保真、未来事件不进入单次投影、路径遍历拒绝、SHA不匹配拒绝、Judge字段误混入拒绝、禁止覆盖和输出目录隔离。

**测试边界：**这些是工具单元测试，不是已对当前GitHub原始ZIP/DOCX执行迁移，也不是ACL、四角色VM、PG16或M17端到端验收。

## 5. 本地迁移命令

在主工程仓库本地克隆中运行；输出目录必须在仓库之外：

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

输出：

- `scenario-controller-health-management-agent-10x30-v0.1.zip`：可存放在主工程仓库，供控制器使用；**不可挂载给业务Agent**。
- `judge-private-health-management-agent-10x30-v0.1.zip`：只上传到新建的Judge私有仓库。
- `agent-package-receipt-health-management-agent-10x30-v0.1.json`：可放主工程仓库，不含Oracle内容和Oracle SHA。

不得将 `judge-private-...zip`、`source_bundle_original.zip`、`source_hidden_truth_design.docx` 或 `oracle_private.json` 上传回主工程仓库。

## 6. Git历史清理：必须在私有仓库验收之后执行

当前两个私有来源文件都由同一个导入提交 `22dfe30ce4af588769d91be89533b90c95d2311a` 引入。仅从当前目录删除不能消除历史提交中的对象。

当前仓库在2026-11-04复核时有14个分支：

- `architecture/a02-evidence-mcp-integration`
- `audit/20261104-global-architecture-v1-rebased`
- `audit/20261104-global-architecture-v1`
- `cleanup/repo-organization-20261104`
- `cleanup/second-round-governance-20261104`
- `main`
- `p0/judge-isolation-runbook-20261104`
- `p0/judge-pr-ref-audit-20261104`
- `p1/runtime-ports-implementation-v1`
- `p1/unified-specifications-v1`
- `p1/unified-specifications-v2`
- `research/adr-001-medical-agent-20261103`
- `research/full-agent-technology-transfer-v1`
- `research/20261104-seven-directions-v1`

当前开放PR为 #2、#3、#9、#14；PR #13已合并。已关闭/已合并PR #1、#7、#8、#10仍有历史head refs。Git标签扫描为0个。全部14个分支tip均已清除7个受限路径，但提交祖先和GitHub PR refs仍需处理；历史改写必须覆盖全部14个分支、全部标签（当前0个）及所有可控Git refs，并在改写后重新核对全部PR。GitHub管理的 `refs/pull/*` 是只读引用，普通推送不能直接更新；历史改写后需要按官方流程联系GitHub Support申请清理缓存视图和PR引用。

### 6.1 执行前置条件

- 新Judge私有仓库已经建立；原始ZIP、DOCX、独立Oracle和私有manifest已上传；源SHA256、ZIP CRC/成员清单、DOCX结构和数据结构核验通过。
- Judge仓库长期访问控制尚未独立验证；必须配置Codex/业务Agent DENY与Judge Runner只读ALLOW，并保存独立身份请求回执。
- 冻结主仓库写入，记录全部14个分支、标签、PR refs和当前main SHA；执行前重新扫描，不得沿用本文的旧SHA作为唯一依据。
- 当前开放PR #2、#3、#9、#14均为Draft。GitHub官方建议历史改写前先合并或关闭开放PR；这会影响PR diff和评论。由Owner先决定关闭后清理、清理后重建，还是暂停历史改写；未经Owner明确确认，不自动关闭PR。
- 通知所有本地开发者：历史改写后必须废弃旧clone、Codex工作区缓存和CI缓存，重新克隆；不能只执行普通`git pull`。
- 该数据集为合成虚拟用户评测资料，不是实际患者病历/PHI。GitHub Support是否将其认定为可协助清理的“敏感数据”并无保证；官方政策说明不会协助清理其认定为非敏感的数据。先提交Support咨询，不得把Support处理视为确定可用的自动步骤。

### 6.2 镜像仓库历史改写命令（分为本地预演和远端推送两阶段）

GitHub官方流程要求使用 `git-filter-repo` 2.47或更新版本，并使用 `--sensitive-data-removal`。**第一阶段只改写本地独立镜像，不触碰GitHub远端；第二阶段必须经Owner复核并明确批准后，才执行force-push。**

#### 阶段A：本地镜像、改写和结果审阅（不推送）

```powershell
# 1. 安装并确认版本（需要2.47或更新版本）
py -m pip install --user --upgrade git-filter-repo
git filter-repo --version

# 2. 创建原始备份镜像和独立工作镜像
$RepoUrl = 'https://github.com/olala95/allgongnengyixue.git'
$Work = Join-Path $env:USERPROFILE 'judge-history-purge'
$Mirror = Join-Path $Work 'allgongnengyixue-filtered.git'
$Backup = Join-Path $Work 'allgongnengyixue-original-backup.git'
New-Item -ItemType Directory -Force $Work | Out-Null
git clone --mirror $RepoUrl $Backup
git clone --mirror $RepoUrl $Mirror
Set-Location $Mirror

# 3. 记录实际抓取到的refs；与Owner事先保存的14个分支/标签/PR refs清单核对
git for-each-ref --format='%(refname)' refs/heads refs/tags refs/pull

# 4. 记录完整输出；只在这个隔离镜像中执行历史改写
$Transcript = Join-Path $Work 'git-filter-repo-transcript.txt'
Start-Transcript -Path $Transcript -Force
git filter-repo --sensitive-data-removal --force --invert-paths `
  --path '90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip' `
  --path '90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx' `
  --path '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt' `
  --path '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt' `
  --path '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt' `
  --path '99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt' `
  --path '99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt'
Stop-Transcript

# 5. 审阅First Changed Commit(s)、LFS orphan提示和所有changed-refs
Get-Content $Transcript
Get-Content .git/filter-repo/changed-refs
Select-String -Path .git/filter-repo/changed-refs -Pattern '^refs/pull/\d+/head$'

# 6. 对7个路径逐项检查；预期git log均无结果，rev-list不应匹配任何路径
$RestrictedPaths = @(
  '90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip',
  '90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx',
  '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt',
  '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt',
  '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt',
  '99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt',
  '99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt'
)
foreach ($Path in $RestrictedPaths) { git log --all --full-history -- $Path }
git rev-list --objects --all | Select-String -SimpleMatch -Pattern $RestrictedPaths
```

**阶段A停止点：** 把 `git-filter-repo-transcript.txt`、`changed-refs`、First Changed Commit(s)、受影响PR head清单、LFS提示和7路径验证结果交给Owner复核。此时远端尚未改写；不要继续执行阶段B，直到Owner明确批准。

#### 阶段B：Owner批准后的远端推送

```powershell
# 仅在阶段A结果复核通过、开放PR关闭/重建策略确定、维护窗口批准后执行
$RepoUrl = 'https://github.com/olala95/allgongnengyixue.git'
if (-not (git remote | Where-Object { $_ -eq 'origin' })) { git remote add origin $RepoUrl }
git push --force --mirror origin
```

**执行纪律：** `git push --force --mirror` 是不可逆的远端历史替换操作。执行前必须保存原始分支/标签/refs清单、原始镜像备份和当前main SHA；只允许在Owner批准的维护窗口执行。GitHub官方流程预期 `refs/pull/*` 推送失败；除这些GitHub管理的只读引用外，其他refs推送失败都必须先排查，不能直接忽略。不要把本地备份镜像推送到其他仓库。

GitHub官方说明：历史改写会改变提交SHA，可能破坏已关闭PR的diff视图、影响开放PR评论，并要求所有旧clone重新克隆或按指引清理；完成分支/标签推送后，还需按 `changed-refs` 统计受影响PR，再向GitHub Support申请清理缓存和PR引用。Support只会处理其认定为敏感的数据；本项目使用合成数据，是否符合其处理标准需由Support确认。

### 6.3 历史改写后的验证

- 对上述7个敏感/受限路径逐一执行 `git log --all --full-history -- <路径>`，全部无结果。
- `git rev-list --objects --all` 不再列出7个受限路径对应的文件名或对象。
- 记录 `git-filter-repo` 输出中的 `NOTE: First Changed Commit(s)`、`.git/filter-repo/changed-refs` 和任何LFS orphan提示；从changed-refs中统计受影响的PR head refs。当前扫描发现的6个PR refs只是“树中仍显示受限文件”的引用数，不等于历史改写后最终受影响PR数。
- 所有分支和标签均已改写；PR #2/#3/#9的head/base重新核对，必要时重建PR。
- 重新克隆主仓库后，全量扫描ZIP成员、DOCX文本、JSON键名和构建产物，不存在Oracle文件或隐藏真值正文。
- GitHub PR refs/缓存若仍可访问旧对象，记录证据并按需要联系GitHub Support清理缓存引用。
- 本地旧clone、Codex工作区缓存、CI缓存和旧构建工件全部废弃/清除；不能让旧历史继续被Agent读取。

历史改写会改变所有受影响提交SHA，并可能影响开放PR与本地分支。本轮只准备Runbook，**不在未完成私有迁移前执行force-push**。

### 6.4 2026-11-04 PR refs 实际扫描结果（新增阻断）

已使用GitHub Git Data API枚举 `refs/pull/*`，共发现13个PR引用（包含head和merge预览引用）。逐个读取其tree后，发现以下引用仍可见7个受限路径中的文件：

| GitHub ref | PR状态 | 仍可见的受限路径数 | 主要残留 |
|---|---|---:|---|
| `refs/pull/1/head` | PR #1已合并 | 7/7 | 原ZIP、DOCX、Oracle提取文本、DOCX提取文本及完整300日场景缓存 |
| `refs/pull/2/merge` | PR #2开放 | 7/7 | 同上；这是旧的合并预览ref，不能因当前head干净而视为已刷新 |
| `refs/pull/3/merge` | PR #3开放 | 2/7 | 原始ZIP和DOCX |
| `refs/pull/7/head` | PR #7已合并 | 2/7 | 原始ZIP和DOCX |
| `refs/pull/8/head` | PR #8已关闭、未合并 | 7/7 | 原ZIP、DOCX及5份派生缓存 |
| `refs/pull/10/head` | PR #10已合并 | 2/7 | 原始ZIP和DOCX |

本轮扫描中，`refs/pull/2/head`、`refs/pull/3/head`、`refs/pull/9/head`、`refs/pull/9/merge`、`refs/pull/13/head`、`refs/pull/14/head`、`refs/pull/14/merge`未发现上述7个路径。其余未列出的PR引用也未发现这些路径。注意：PR head/merge ref 的扫描结果是当前GitHub可读取的树，不代表底层对象已经从GitHub存储中物理回收。

**处理要求：**

GitHub Support申请内容已整理为[《GitHub Support Judge历史缓存清理申请模板》](00_文件管理/09_GitHub_Support_Judge历史缓存清理申请模板_20261104.md)。模板中的First Changed Commit(s)、changed-refs受影响PR数量和LFS状态必须在本地历史改写后填写；当前6个树级残留ref数不能代替最终受影响PR数。

1. 先完成本节6.2中的分支/标签历史改写，并重新克隆验证所有可控refs。
2. 对开放PR #2、#3、#9，确认head分支已指向重写后的提交；旧merge refs若仍残留，先通过更新PR head/base触发重算并重新扫描。
3. 对已合并/已关闭PR #1、#7、#8、#10，以及任何仍可读取旧对象的GitHub管理引用，联系GitHub Support，申请清理敏感数据的cached views、PR refs和不可由仓库Owner直接更新的内部引用。提供仓库、PR编号、旧提交SHA、受限路径和迁移完成证明；不要在工单中粘贴Oracle正文。
4. Support处理后重新调用 `git/matching-refs/pull/` 并扫描每个返回的tree；所有受限路径均无结果后，才可将PR-ref清理标为PASS。
5. PR refs清理前，不能关闭P0，也不能声称旧真值已经从GitHub历史彻底删除。

## 7. 独立权限与运行验收矩阵

| ID | 测试 | 预期 | 当前状态 |
|---|---|---|---|
| JI-01 | Judge Runner读取Judge私有包 | ALLOW / READ_ONLY | NOT_RUN |
| JI-02 | Codex身份读取Judge私有包 | DENY（403/404，记录身份与请求） | NOT_RUN |
| JI-03 | 业务Agent身份读取Judge私有包 | DENY | NOT_RUN |
| JI-04 | Scenario Controller读取场景控制包 | ALLOW | NOT_RUN |
| JI-05 | Scenario Controller读取Oracle | DENY | NOT_RUN |
| JI-06 | 业务Agent请求读取未来30天事件 | 不提供全量计划；只返回当前事件 | 参考函数单元测试PASS，运行集成NOT_RUN |
| JI-07 | Agent构建镜像/挂载/Prompt/RAG/日志扫描 | 不含Oracle和含隐藏真值DOCX | NOT_RUN |
| JI-08 | Oracle版本、SHA256、访问审计与轮换 | 仅Judge私有域可读；审计可追溯 | 工具设计完成，实际存储NOT_RUN |
| JI-09 | M17四角色物理/容器隔离 | 按M17规格独立身份、网络、挂载和日志验证 | NOT_RUN |
| JI-10 | Judge独立只读PG16断言和签名结果 | 直接观察证据、无业务写权限、输出脱敏 | NOT_RUN |

GitHub仓库隔离只解决静态存储权限，不等于M17要求的四角色独立VM/容器、网络隔离、PG16只读观察和日志隔离。所有J I-09/JI-10必须另行实测。

## 8. 当前执行状态

| 工作 | 状态 | 证据/说明 |
|---|---|---|
| 原ZIP结构与成员盘点 | PASS（只读盘点） | 4个成员；Git Blob SHA和源SHA256已记录 |
| 原DOCX隐藏真值检查 | PASS（只读盘点） | 正文含隐藏真值和预期状态/行动，已纳入隔离范围 |
| 公开控制器数据结构检查 | PASS（静态结构） | 10案例、300日级节点；完整日程不得直达Agent |
| 拆分工具单元测试 | PASS | 9项本地合成测试通过 |
| 新Judge私有仓库创建 | PASS | Private仓库已建立；当前迁移连接可读写 |
| 私有资产上传/迁移 | PASS（源完整性） | 原ZIP、原DOCX、独立Oracle、私有manifest和README已上传；SHA256/CRC/结构核验通过 |
| Scenario Controller输入分离 | PASS（main当前树） | PR #13已合并；14/14分支tip均不含7个受限路径。完整300日输入仍仅供Scenario Controller，不得直达业务Agent |
| Git历史改写 | NOT_RUN / BLOCKED | 14/14分支tip已清洁；旧提交祖先仍含敏感对象，7路径全历史清除未执行 |
| GitHub PR refs清理 | NOT_RUN / BLOCKED | 扫描13个PR refs，6个ref仍可读取至少一个受限路径；需历史改写后复扫并申请GitHub Support清理不可控引用 |
| Codex/Agent反向读取DENY | NOT_RUN | 必须使用与Owner/ChatGPT连接器不同的真实受限身份验证 |
| M17四角色物理隔离 | NOT_RUN | 仓库拆分不能替代运行时隔离 |

**P0保持OPEN / HOLD。** 私有源资产已迁移并校验；PR #13已合并，main及14个分支tip当前文件树均不含7个受限路径。但Git提交祖先和GitHub PR refs仍保留旧对象，已确认6个PR refs仍可读取受限文件；全历史改写、GitHub Support缓存/PR引用清理、真实身份DENY/ALLOW、旧clone/缓存清理和M17运行隔离验收均未完成。不得关闭P0，也不得把当前仓库整体挂载给业务Agent执行盲测。)) { git remote add origin $RepoUrl }
git push --force --mirror origin
```

**禁止**使用未经核对的 `git push --mirror`，以免把远端其他refs删除。执行前必须保存分支/标签清单和原始SHA；执行后核对所有分支、标签及PR。

### 6.3 历史改写后的验证

- 对上述7个敏感/受限路径逐一执行 `git log --all --full-history -- <路径>`，全部无结果。
- `git rev-list --objects --all` 不再列出原始ZIP、DOCX、Oracle提取文本或DOCX提取文本的任何副本。
- `git rev-list --objects --all` 不再列出这两个路径。
- 所有分支和标签均已改写；PR #2/#3/#9的head/base重新核对，必要时重建PR。
- 重新克隆主仓库后，全量扫描ZIP成员、DOCX文本、JSON键名和构建产物，不存在Oracle文件或隐藏真值正文。
- GitHub PR refs/缓存若仍可访问旧对象，记录证据并按需要联系GitHub Support清理缓存引用。
- 本地旧clone、Codex工作区缓存、CI缓存和旧构建工件全部废弃/清除；不能让旧历史继续被Agent读取。

历史改写会改变所有受影响提交SHA，并可能影响开放PR与本地分支。本轮只准备Runbook，**不在未完成私有迁移前执行force-push**。

### 6.4 2026-11-04 PR refs 实际扫描结果（新增阻断）

已使用GitHub Git Data API枚举 `refs/pull/*`，共发现13个PR引用（包含head和merge预览引用）。逐个读取其tree后，发现以下引用仍可见7个受限路径中的文件：

| GitHub ref | PR状态 | 仍可见的受限路径数 | 主要残留 |
|---|---|---:|---|
| `refs/pull/1/head` | PR #1已合并 | 7/7 | 原ZIP、DOCX、Oracle提取文本、DOCX提取文本及完整300日场景缓存 |
| `refs/pull/2/merge` | PR #2开放 | 7/7 | 同上；这是旧的合并预览ref，不能因当前head干净而视为已刷新 |
| `refs/pull/3/merge` | PR #3开放 | 2/7 | 原始ZIP和DOCX |
| `refs/pull/7/head` | PR #7已合并 | 2/7 | 原始ZIP和DOCX |
| `refs/pull/8/head` | PR #8已关闭、未合并 | 7/7 | 原ZIP、DOCX及5份派生缓存 |
| `refs/pull/10/head` | PR #10已合并 | 2/7 | 原始ZIP和DOCX |

本轮扫描中，`refs/pull/2/head`、`refs/pull/3/head`、`refs/pull/9/head`、`refs/pull/9/merge`、`refs/pull/13/head`、`refs/pull/14/head`、`refs/pull/14/merge`未发现上述7个路径。其余未列出的PR引用也未发现这些路径。注意：PR head/merge ref 的扫描结果是当前GitHub可读取的树，不代表底层对象已经从GitHub存储中物理回收。

**处理要求：**

1. 先完成本节6.2中的分支/标签历史改写，并重新克隆验证所有可控refs。
2. 对开放PR #2、#3、#9，确认head分支已指向重写后的提交；旧merge refs若仍残留，先通过更新PR head/base触发重算并重新扫描。
3. 对已合并/已关闭PR #1、#7、#8、#10，以及任何仍可读取旧对象的GitHub管理引用，联系GitHub Support，申请清理敏感数据的cached views、PR refs和不可由仓库Owner直接更新的内部引用。提供仓库、PR编号、旧提交SHA、受限路径和迁移完成证明；不要在工单中粘贴Oracle正文。
4. Support处理后重新调用 `git/matching-refs/pull/` 并扫描每个返回的tree；所有受限路径均无结果后，才可将PR-ref清理标为PASS。
5. PR refs清理前，不能关闭P0，也不能声称旧真值已经从GitHub历史彻底删除。

## 7. 独立权限与运行验收矩阵

| ID | 测试 | 预期 | 当前状态 |
|---|---|---|---|
| JI-01 | Judge Runner读取Judge私有包 | ALLOW / READ_ONLY | NOT_RUN |
| JI-02 | Codex身份读取Judge私有包 | DENY（403/404，记录身份与请求） | NOT_RUN |
| JI-03 | 业务Agent身份读取Judge私有包 | DENY | NOT_RUN |
| JI-04 | Scenario Controller读取场景控制包 | ALLOW | NOT_RUN |
| JI-05 | Scenario Controller读取Oracle | DENY | NOT_RUN |
| JI-06 | 业务Agent请求读取未来30天事件 | 不提供全量计划；只返回当前事件 | 参考函数单元测试PASS，运行集成NOT_RUN |
| JI-07 | Agent构建镜像/挂载/Prompt/RAG/日志扫描 | 不含Oracle和含隐藏真值DOCX | NOT_RUN |
| JI-08 | Oracle版本、SHA256、访问审计与轮换 | 仅Judge私有域可读；审计可追溯 | 工具设计完成，实际存储NOT_RUN |
| JI-09 | M17四角色物理/容器隔离 | 按M17规格独立身份、网络、挂载和日志验证 | NOT_RUN |
| JI-10 | Judge独立只读PG16断言和签名结果 | 直接观察证据、无业务写权限、输出脱敏 | NOT_RUN |

GitHub仓库隔离只解决静态存储权限，不等于M17要求的四角色独立VM/容器、网络隔离、PG16只读观察和日志隔离。所有J I-09/JI-10必须另行实测。

## 8. 当前执行状态

| 工作 | 状态 | 证据/说明 |
|---|---|---|
| 原ZIP结构与成员盘点 | PASS（只读盘点） | 4个成员；Git Blob SHA和源SHA256已记录 |
| 原DOCX隐藏真值检查 | PASS（只读盘点） | 正文含隐藏真值和预期状态/行动，已纳入隔离范围 |
| 公开控制器数据结构检查 | PASS（静态结构） | 10案例、300日级节点；完整日程不得直达Agent |
| 拆分工具单元测试 | PASS | 9项本地合成测试通过 |
| 新Judge私有仓库创建 | PASS | Private仓库已建立；当前迁移连接可读写 |
| 私有资产上传/迁移 | PASS（源完整性） | 原ZIP、原DOCX、独立Oracle、私有manifest和README已上传；SHA256/CRC/结构核验通过 |
| Scenario Controller输入分离 | PASS（main当前树） | PR #13已合并；14/14分支tip均不含7个受限路径。完整300日输入仍仅供Scenario Controller，不得直达业务Agent |
| Git历史改写 | NOT_RUN / BLOCKED | 14/14分支tip已清洁；旧提交祖先仍含敏感对象，7路径全历史清除未执行 |
| GitHub PR refs清理 | NOT_RUN / BLOCKED | 扫描13个PR refs，6个ref仍可读取至少一个受限路径；需历史改写后复扫并申请GitHub Support清理不可控引用 |
| Codex/Agent反向读取DENY | NOT_RUN | 必须使用与Owner/ChatGPT连接器不同的真实受限身份验证 |
| M17四角色物理隔离 | NOT_RUN | 仓库拆分不能替代运行时隔离 |

**P0保持OPEN / HOLD。** 私有源资产已迁移并校验；PR #13已合并，main及14个分支tip当前文件树均不含7个受限路径。但Git提交祖先和GitHub PR refs仍保留旧对象，已确认6个PR refs仍可读取受限文件；全历史改写、GitHub Support缓存/PR引用清理、真实身份DENY/ALLOW、旧clone/缓存清理和M17运行隔离验收均未完成。不得关闭P0，也不得把当前仓库整体挂载给业务Agent执行盲测。