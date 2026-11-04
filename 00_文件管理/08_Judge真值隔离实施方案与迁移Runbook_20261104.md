# P0｜Judge 真值隔离实施方案与迁移 Runbook

- 仓库：`olala95/allgongnengyixue`
- 记录日期：2026-11-04
- 状态：`P0_HOLD / PRIVATE_SOURCE_MIGRATED / CURRENT_19_BRANCH_TIPS_CLEAN / 6_OF_17_PR_REFS_DIRTY / LOCAL_STAGE_A_PARTIAL_17_ARCHIVE_CHUNKS_REMAIN / STAGE_A2_REQUIRED / REMOTE_PUSH_NOT_RUN / ACL_NOT_VERIFIED`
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

截至2026-11-04 Stage A快照，仓库为14个分支、0个标签和13个PR refs；全部14个分支tip的7个受限路径均已清除。2026-11-05实时复核已扩展为19个分支、0个标签和17个PR refs。提交祖先、归档分块及GitHub管理的PR refs仍需处理；Stage A旧快照不得直接推送。GitHub管理的 `refs/pull/*` 是只读引用，普通推送不能直接更新；历史改写后需要按官方流程联系GitHub Support申请清理缓存视图和PR引用。

### 6.1 执行前置条件

- 新Judge私有仓库已经建立；原始ZIP、DOCX、独立Oracle和私有manifest已上传；源SHA256、ZIP CRC/成员清单、DOCX结构和数据结构核验通过。
- Judge仓库长期访问控制尚未独立验证；必须配置Codex/业务Agent DENY与Judge Runner只读ALLOW，并保存独立身份请求回执。
- 冻结主仓库写入，重新记录全部当前分支、标签、PR refs和当前main SHA；2026-11-05最近一次扫描为19个分支、0个标签、17个PR refs，但执行时必须再次抓取，不得沿用本文旧SHA作为唯一依据。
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

# 3. 固定本轮写入冻结后的refs快照；执行时重新核对数量和SHA
git for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags refs/pull |
  Tee-Object -FilePath (Join-Path $Work 'refs-before-stage-a2.tsv')
git ls-remote origin 'refs/heads/*' 'refs/tags/*' 'refs/pull/*' |
  Set-Content -Encoding UTF8 (Join-Path $Work 'refs-remote-before-stage-a2.tsv')
# 与GitHub API枚举结果交叉核对；数量或SHA有变化即停止

# 4. 生成Stage A2清理路径清单：7条受限路径 + 17个归档分块
$PurgePaths = @(
  '90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip',
  '90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx',
  '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt',
  '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt',
  '04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt',
  '99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt',
  '99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt',
  'codex-import-03-000.bin','codex-import-03-001.bin','codex-import-03-002.bin','codex-import-03-003.bin',
  'codex-import-03-004.bin','codex-import-03-005.bin','codex-import-03-006.bin','codex-import-03-007.bin',
  'codex-import-05-000.bin','codex-import-05-001.bin','codex-import-05-002.bin','codex-import-05-003.bin',
  'codex-import-05-004.bin','codex-import-05-005.bin','codex-import-05-006.bin','codex-import-05-007.bin',
  'codex-import-05-008.bin'
)
$PathFile = Join-Path $Work 'judge-history-purge-paths.txt'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllLines($PathFile, $PurgePaths, $Utf8NoBom)

# 5. 记录完整输出；只在新建的Stage A2改写镜像中执行，不推送
$Transcript = Join-Path $Work 'git-filter-repo-stage-a2-transcript.txt'
Start-Transcript -Path $Transcript -Force
git filter-repo --sensitive-data-removal --force --no-fetch --invert-paths --paths-from-file $PathFile
Stop-Transcript

# 6. 检查7条受限路径和17个分块路径在所有refs历史/可达对象中均无命中
foreach ($Path in $PurgePaths) { git log --all --full-history -- $Path }
git rev-list --objects --all | Select-String -SimpleMatch -Pattern $PurgePaths

# 7. 使用本地受限完整成员清单复核650个非受限成员的相同路径、大小和SHA256；
#    清单不提交到普通工程仓库。任一项不匹配立即停止。
```

**阶段A停止点：** 把 `git-filter-repo-transcript.txt`、`changed-refs`、First Changed Commit(s)、受影响PR head清单、LFS提示和7路径验证结果交给Owner复核。此时远端尚未改写；不要继续执行阶段B，直到Owner明确批准。

#### 阶段B：Owner批准后的远端推送

```powershell
# 仅在阶段A结果复核通过、开放PR关闭/重建策略确定、维护窗口批准后执行
$RepoUrl = 'https://github.com/olala95/allgongnengyixue.git'
if (-not (git remote | Where-Object { $_ -eq 'origin' }
