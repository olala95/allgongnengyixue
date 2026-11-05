# P0｜Judge 真值隔离实施方案与迁移 Runbook

- 仓库：`olala95/allgongnengyixue`
- 记录日期：2026-11-04
- 状态：`P0_HOLD / PRIVATE_SOURCE_MIGRATED / PUBLIC_CONTROLLER_INPUT_CLASSIFIED / CURRENT_21_BRANCH_TIPS_CLEAN / 6_OF_17_PR_REFS_DIRTY / PRIVATE_FINGERPRINTS_REDACTED_FROM_PR17_TREE_MAIN_HAS_4_AUDIT_FILE_HITS / LOCAL_STAGE_A_PARTIAL_17_ARCHIVE_CHUNKS_REMAIN / STAGE_A2_REQUIRED / REMOTE_PUSH_NOT_RUN / ACL_NOT_VERIFIED`
- 目标：让业务 Agent、Codex 和普通测试执行进程无法读取 Independent Judge 的隐藏真值；只有受控 Judge Runner 可以读取。
- 本文是实施规格和迁移操作手册，不是权限已经配置或隔离已经通过的证明。

- **2026-11-05集成补记：** PR #14的11个安全治理文件已快进集成到PR #17候选分支；PR #14已关闭并显示merged=true，但仅合入PR #17分支，**PR #17仍未进入main**。PR #14的历史从63个提交整理为59个，删除了5个临时修订提交并用1个汇总提交替代；最终Git Tree SHA保持不变。
- PR #14集成提交`09a9f2cc6128b666921dd9cbddba153e15f53c82`仍是PR #17当前历史的祖先；PR #17随后追加了状态同步提交，当前相对main为117个提交、114个变更文件，仍为Draft。
- PR #17集成树的11个PR #14安全审计文件，已知私有SHA-256/Git Blob指纹扫描0命中；公开main仍有4个关键审计文件命中旧指纹。该扫描仅为当前树级检查，不代表旧历史Blob已清除。
- PR #14合入PR #17后，GitHub不再提供`refs/pull/14/merge`；最新`matching-refs/pull`枚举为17个refs，其中6个dirty、11个clean。PR #14的`refs/pull/14/head`仍指向已脱敏的集成提交。
- SingleSource静态CI在集成提交上有2次运行，均PASS；测试范围仅为目录布局、脚本语法和指定链接，不代表PG16、M17、ACL或全历史验收。

## 1. 结论：原先只识别 ZIP 不够，必须同时隔离 DOCX

对当前 `main` 的实际文件、压缩包目录和 Word 正文进行检查后，确认有两份必须作为 Judge-private 来源处理的文件。

| 来源ID | 来源文件 | Git 路径 | 私有指纹披露 | 大小 | 风险结论 |
|---|---|---|---|---:|---|
| JUDGE-SRC-ZIP-01 | 10人30天测试混合 ZIP | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip` | **不公开；仅Judge私有manifest保存** | 21,367 B | 同一 ZIP 同时包含公开场景输入和私有Oracle，整份必须按私有来源处理 |
| JUDGE-SRC-DOCX-01 | 10用户30天推演 DOCX | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx` | **不公开；仅Judge私有manifest保存** | 57,928 B | 正文包含隐藏真值、逐日预期状态/行动和禁止行为，整份必须按私有来源处理 |

ZIP 内部目录已核对为4个成员：`README.md`、`agent_visible.json`（55,612 B）、`oracle_private.json`（164,142 B）、`manifest.json`。其中 `oracle_private.json` 含10个隐藏真值、300条逐日预期结果、10个案例级预期和7条P0发布断言。

DOCX 并非只有公开业务介绍。其正文明确含有隐藏真值和预期状态/行动，且逐案例描述10个虚拟用户30天轨迹。因此，只移动 ZIP、却把 DOCX 留在主仓库，仍然不能通过 P0。

### 1.1 其他 M17 资产的分类

| 文件/资产 | 内容检查 | 处理 |
|---|---|---|
| `m17_eval_交付支持/scenario_day_manifest.json` | 300个日级节点；未发现隐藏真值/预期结果字段 | 可保留为评测控制器输入，但只能由控制器读取，不能挂载给业务 Agent |
| `m17_eval_交付支持/eval_design_registry.json` | 10个Pack、32个任务、25条断言及公开验收契约 | 保留为开发/验收规格；不得当成私有Oracle，也不得挂载给业务Agent运行时 |
| `m17_eval_验证结果.json` | 记录设计计数和NOT_RUN/HOLD状态 | 保留为状态证据，不是Oracle |
| `m17_eval_交付支持/source_inventory.json` | 记录来源标识、分类、大小、迁移状态和refs审计；私有SHA/Blob指纹已从公开版本撤下 | 可保留为最小化来源追溯元数据；不得包含私有指纹 |
| M17工程规格 | 描述四角色隔离和断言设计 | 保留为公开工程规格；规格说明不等于隔离运行已完成 |

### 1.2 复核所有旧分支后发现的派生真值缓存

只扫描原始ZIP/DOCX还不够。对历史分支树和审阅缓存复核后，另发现5份历史提取副本：

| 派生文件 | Git路径 | 私有指纹披露 | 大小 | 内容风险 |
|---|---|---|---:|---|
| Oracle JSON提取文本 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt` | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 168,121 B | 含完整隐藏真值JSON正文 |
| DOCX提取源文本 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt` | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 34,554 B | 含10案例推演正文及预期状态/行动 |
| 完整Scenario Controller场景缓存 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt` | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 57,760 B | 非Oracle，但含完整未来300日场景；仅允许Scenario Controller读取，旧审阅缓存副本也需清理 |
| DOCX审阅文本缓存 | `99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt` | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 36,307 B | 含完整提取正文 |
| DOCX重新提取文本缓存 | `99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt` | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 36,400 B | 含完整提取正文及来源SHA |

这5份派生副本曾出现在多个旧分支的当前树中。2026-11-05最新只读扫描显示21/21个分支tip当前树均不含7个受限路径，但17个GitHub PR refs中仍有6个ref可读取受限路径，历史对象和归档分块仍需处理。历史改写必须同时处理7个受限路径、17个归档分块，以及曾在公开审计元数据中出现的私有SHA-256/Git Blob指纹。不得把这些文本副本继续留在审阅缓存或RAG输入中。

## 2. 目标存储布局

### 2.1 Agent/工程仓库

当前仓库：`olala95/allgongnengyixue`。

迁移完成后只保留：

- Agent业务代码、模块规格、SingleSource、公开测试契约。
- `controller_input/agent_visible.json`：已明确保留为公开合成场景输入；10个案例、300个日级节点，无Oracle/隐藏真值。公开仓库可见，不属于保密数据。
- `scenario_day_manifest.json` 等控制器调度元数据。
- 不包含 `oracle_private.json`、混合原始ZIP、含隐藏真值/预期状态的原始DOCX。

注意：`agent_visible.json` 是公开仓库中的完整300日合成场景时间表。**公开可见不等于业务Agent获准读取**；`Scenario Controller only` 是运行时角色边界，不是GitHub访问控制。它不含Oracle或预期判分结果，但完整未来日程已经公开，因此不得把它当作保密的留出测试集。业务Agent不得直读整个文件，也不得一次性收到未来30天事件；Controller/Actor每次只能生成当前 `case_id + virtual_day` 的最小 `PatientTurn` 投影。

### 2.2 独立 Judge 私有仓库

已创建独立私有仓库：`olala95/allgongnengyixue-judge-private`（Private）。本轮已将下列资产上传到 `datasets/health-management-agent-10x30/v0.1/`：

- `oracle_private.json`：从原始ZIP独立提取的隐藏真值。
- `source_bundle_original.zip`：原始混合ZIP，完整保留。
- `source_hidden_truth_design.docx`：含隐藏真值/逐日预期行动的原始DOCX，完整保留。
- `manifest.judge.json`：私有完整性记录；Oracle SHA仅在此私有文件中。
- `README_JUDGE_PRIVATE.md`：访问边界和使用限制。

**迁移核验：PASS（私有域内）。** 原始ZIP、DOCX和Oracle的精确SHA-256及原Git Blob指纹仅保存在私有仓库 `manifest.judge.json`；公开工程仓库、Issue、PR和公开回执不得复制这些私有指纹。ZIP成员/CRC、DOCX包结构、10案例/300日节点、10隐藏真值/300条预期结果已在私有域内核验。主仓库只保留公开的 `controller_input/agent_visible.json`；其公开输入SHA可用于该公开文件完整性校验，但不能代替Oracle完整性证明。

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

当前两个私有来源文件都由同一个导入提交 22dfe30ce4af588769d91be89533b90c95d2311a 引入。仅从当前目录删除不能消除历史提交中的对象。

### 6.1 当前refs与执行前置条件

- 私有Judge仓库已建立，原始ZIP、DOCX、独立Oracle和私有manifest已迁移并完成源完整性核验。
- ACL仍未独立验证；必须配置Codex/业务Agent真实身份DENY与Judge Runner只读ALLOW，并保存独立身份请求回执。
- 2026-11-05最近一次实时refs扫描：21个分支、0个标签、17个GitHub PR refs。执行前必须重新冻结写入并重新抓取所有refs；此数量只是最近一次扫描，不是未来执行时的固定值。
- 当前21/21分支tip树级扫描未发现7条受限路径；但17个PR refs中6个仍能读取受限路径。树级清洁不能证明全历史清洁。
- 旧Stage A镜像基于14个分支、0个标签、13个PR refs的旧快照；预演期间PR #9相关refs发生漂移，之后仓库又新增/更新分支和PR refs。旧Stage A镜像已过期，禁止直接推送。
- 通知所有本地开发者：历史改写后必须废弃旧clone、Codex工作区缓存和CI缓存并重新克隆；不能只执行普通git pull。
- 开放PR关闭/重建策略必须由Owner明确决定。未经Owner确认，不自动关闭、合并或重建PR。
- GitHub Support是否受理本项目的合成评测资料需由Support判断；不能假设其必然清理所有内部引用。

### 6.2 Stage A2：基于最新refs快照的本地镜像改写（不推送）

Stage A1已于2026-11-04执行：git-filter-repo 2.47.0处理967个提交、27个refs SHA变化；7条直接受限路径在本地改写镜像中零命中。但第03卷8个、第05卷9个，共17个codex-import分块仍可达。Stage A1是PARTIAL，不是历史清理PASS。

Stage A2必须在写入冻结后重新克隆最新远端快照，并将7条受限路径和17个归档分块一起过滤：

```powershell
$RepoUrl = 'https://github.com/olala95/allgongnengyixue.git'
$Work = Join-Path $env:USERPROFILE 'judge-history-purge-stage-a2'
$Mirror = Join-Path $Work 'allgongnengyixue-filtered.git'
$Backup = Join-Path $Work 'allgongnengyixue-original-backup.git'
New-Item -ItemType Directory -Force $Work | Out-Null

# 1. 新建两份独立镜像；原始备份镜像不做任何改写
git clone --mirror $RepoUrl $Backup
git clone --mirror $RepoUrl $Mirror
Set-Location $Mirror

# 2. 固定本次写入冻结后的全部refs快照；数量或SHA与GitHub API不一致即停止
git for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags refs/pull |
  Tee-Object -FilePath (Join-Path $Work 'refs-before-stage-a2.tsv')
git ls-remote origin 'refs/heads/*' 'refs/tags/*' 'refs/pull/*' |
  Set-Content -Encoding UTF8 (Join-Path $Work 'refs-remote-before-stage-a2.tsv')

# 3. 生成清理路径文件：7条受限路径 + 第03卷8个分块 + 第05卷9个分块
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

# 4. 仅在新建的改写镜像中执行；不推送远端
$Transcript = Join-Path $Work 'git-filter-repo-stage-a2-transcript.txt'
Start-Transcript -Path $Transcript -Force
git filter-repo --sensitive-data-removal --force --no-fetch --invert-paths --paths-from-file $PathFile
Stop-Transcript

# 5. 检查所有受限路径与17个分块在全部refs历史/可达对象中均无命中
foreach ($Path in $PurgePaths) { git log --all --full-history -- $Path }
git rev-list --objects --all | Select-String -SimpleMatch -Pattern $PurgePaths

# 6. 使用受限本地成员清单复核650个非受限成员的相同路径、大小和SHA256
# 清单不得提交到普通工程仓库；任一成员不匹配立即停止
```

Stage A2输出至少包括：原始refs快照、改写后refs快照、git-filter-repo完整日志、changed-refs、First Changed Commit(s)、受影响PR head、27/全部当前refs tip tree比较、7条受限路径扫描、17个分块对象扫描、650个非受限成员SHA256保全结果和LFS检查。

### 6.3 Stage A2后的验证与停止条件

- 7条受限路径逐一执行git log --all --full-history，全部无结果。
- 17个codex-import分块路径和对应对象在全部refs可达对象清单中均无命中。
- 650个非受限成员逐项验证同路径、大小、SHA256；任何缺失或不匹配均停止。
- 记录First Changed Commit(s)、changed-refs、受影响PR head、LFS orphan提示和所有refs tree比较结果。
- 重新扫描所有分支、标签、PR refs、嵌套归档、DOCX提取文本、JSON派生物、Prompt、RAG、日志和构建产物。
- Stage A2仍只在本地镜像中执行；不得在Stage A2通过前推送远端。

### 6.4 Stage B：Owner批准后的远端推送

Stage B不是自动步骤。Owner必须审阅并明确批准：最新refs快照、changed-refs、First Changed Commit(s)、受影响PR、650成员保全结果、回滚镜像、维护窗口、旧clone处置和GitHub Support方案。

只允许对Owner批准的可控分支逐ref推送，并使用该ref的预期旧SHA进行force-with-lease。以下仅为main示例，实际旧SHA必须从批准快照填写：

```powershell
$ExpectedOldMain = '填入Owner批准快照中的main旧SHA'
git push "--force-with-lease=refs/heads/main:$ExpectedOldMain" origin refs/heads/main:refs/heads/main
```

不得使用未经核对的git push --mirror，也不得把refs/pull/*当作普通分支推送。标签目前扫描为0；若执行窗口出现标签，必须单独核对和审批。GitHub管理的PR refs需要按GitHub流程更新/重算可控PR；已合并/已关闭PR仍残留时联系GitHub Support申请清理缓存视图和PR引用。

### 6.5 2026-11-05 GitHub实时refs扫描结果

| 对象 | 当前结果 |
|---|---|
| 分支tip最新文件树 | 21/21未发现7条受限路径，也未发现17个分块路径 |
| Git标签 | 0 |
| GitHub PR refs | 17个 |
| 仍显示受限路径的PR refs | 6个 |
| 干净PR refs | 11个 |

6个残留ref及受限路径数：

| GitHub ref | 受限路径数 |
|---|---:|
| refs/pull/1/head | 7/7 |
| refs/pull/2/merge | 7/7 |
| refs/pull/3/merge | 2/7 |
| refs/pull/7/head | 2/7 |
| refs/pull/8/head | 7/7 |
| refs/pull/10/head | 2/7 |

其余11个PR refs的最新tree未发现上述7条路径。tree扫描只验证当前tip树，不代表历史对象已清除。

### 6.6 Stage A/A2复核摘要

- Stage A本地预演：git-filter-repo 2.47.0处理967个提交、27个refs SHA变化；7条直接受限路径零命中。
- Stage A残留：17个归档分块仍可达（第03卷8个、第05卷9个），因此Stage A为PARTIAL。
- 归档保全前置评估：657个成员中7个受限、650个非受限；650个非受限成员在Stage A main历史中有同路径SHA256副本（417个历史版本、233个main tip版本）。Stage A2必须在新快照重新核验。
- Stage A原快照为14个分支、0个标签、13个PR refs；当前已为21个分支、0个标签、17个PR refs。旧镜像已过期，禁止直接推送。
- 详细证据见《Judge历史清理阶段A与A2复核记录 V1.0》。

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

GitHub仓库隔离只解决静态存储权限，不等于M17要求的四角色独立VM/容器、网络隔离、PG16只读观察和日志隔离。JI-09/JI-10必须另行实测。

## 8. 当前执行状态

| 工作 | 状态 | 证据/说明 |
|---|---|---|
| 原ZIP结构与成员盘点 | PASS（只读盘点） | 4个成员；精确SHA-256与Git Blob指纹仅保存在Judge私有manifest，本公开记录不展示 |
| 原DOCX隐藏真值检查 | PASS（只读盘点） | 正文含隐藏真值和预期状态/行动，已纳入隔离范围 |
| 公开控制器数据结构检查 | PASS（静态结构） | 10案例、300日级节点；完整日程不得直达Agent |
| 拆分工具单元测试 | PASS | 9项本地合成测试通过 |
| 新Judge私有仓库创建 | PASS | Private仓库已建立；当前迁移连接可读写 |
| 私有资产上传/迁移 | PASS（私有域完整性） | 原ZIP、原DOCX、独立Oracle、私有manifest和README已上传；私有域内SHA256/CRC/结构核验通过，公开材料不含私有指纹 |
| Scenario Controller输入分离 | PASS（当前树） | PR #13已合并；21/21分支tip树级扫描未发现7个受限路径 |
| 本地历史改写预演 | PARTIAL / HOLD | Stage A处理967个提交/27个refs；7条直接路径零命中，但17个归档分块仍可达 |
| Stage A2本地历史改写 | NOT_RUN / REQUIRED | 需要当前refs新快照；同时过滤7条受限路径和17个分块；复核650个非受限成员 |
| 远端分支/标签历史推送 | NOT_RUN / OWNER_APPROVAL_REQUIRED | 旧Stage A镜像过期；未经Owner批准禁止force-push |
| GitHub PR refs清理 | NOT_RUN / BLOCKED | 17个PR refs中6个仍显示受限路径；需Stage A2/Stage B后复扫并联系Support |
| Codex/Agent反向读取DENY | NOT_RUN | 必须使用真实受限身份验证 |
| Judge Runner只读ALLOW | NOT_RUN | 尚无独立Judge Runner身份和访问审计回执 |
| M17四角色物理隔离 | NOT_RUN | 仓库拆分不能替代运行时隔离 |
| 独立PG16 Judge | NOT_RUN | 未执行真实独立数据库观察和签名结果验收 |

**P0保持OPEN / HOLD。** 当前21/21分支tip树级清洁，但17个PR refs中仍有6个可读取受限路径。Stage A本地预演仅部分完成，17个归档分块仍可达；Stage A2、远端历史改写、GitHub Support清理、真实身份DENY/ALLOW、旧clone/缓存清理和M17运行隔离验收均未完成。不得关闭P0，也不得把当前仓库整体挂载给业务Agent执行盲测。
