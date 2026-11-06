# P0｜Judge 真值隔离实施方案与迁移 Runbook

- 仓库：`olala95/allgongnengyixue`
- 记录日期：2026-11-04
- 状态：`P0_HOLD / PRIVATE_SOURCE_MIGRATED / CONTROLLER_INPUT_CLASSIFIED / REPO_VISIBILITY_PRIVATE_AS_OF_2026-11-06 / CURRENT_29_BRANCH_TIPS_CLEAN / 6_OF_27_PR_REFS_DIRTY / KNOWN_PRIVATE_FINGERPRINTS_ZERO_IN_4_PR17_FILES / LOCAL_STAGE_A_PARTIAL_17_ARCHIVE_CHUNKS_REMAIN / STAGE_A2_REQUIRED / REMOTE_PUSH_NOT_RUN / ACL_NOT_VERIFIED`
- 当前仓库元数据截至2026-11-06显示为Private；此前记录曾为Public，具体可见性切换时间尚未取得审计证据。历史公开期间的暴露与缓存仍须按P0处理。
- 目标：让业务 Agent、Codex 和普通测试执行进程无法读取 Independent Judge 的隐藏真值；只有受控 Judge Runner 可以读取。
- 本文是实施规格和迁移操作手册，不是权限已经配置或隔离已经通过的证明。

- **2026-11-05集成补记：** PR #14的11个安全治理文件已快进集成到PR #17候选分支；PR #14已关闭并显示merged=true，但仅合入PR #17分支，**PR #17仍未进入main**。PR #14的历史从63个提交整理为59个，删除了5个临时修订提交并用1个汇总提交替代；最终Git Tree SHA保持不变。
- PR #14集成提交`09a9f2cc6128b666921dd9cbddba153e15f53c82`仍是PR #17当前历史的祖先；PR #17仍以main为base、保持Draft，当前HEAD为`79f7066e909d7bd7b8676ba87ac5b518e80af068`、变更文件数134、提交数172；动态值以后续GitHub PR元数据为准。
- 2026-11-06使用Judge私有manifest中的5个已知指纹，对main与PR #17当前HEAD的同4份工程审计/来源清单文件进行只读比对：main为4/4文件命中、共9处；PR #17当前HEAD为0/4文件命中。此结果只覆盖这4份当前文件，不代表全树或Git历史已清洁；所有历史Blob仍须由Stage A2核验。具体指纹值不写入本Runbook。
- PR #14合入PR #17后，GitHub不再提供`refs/pull/14/merge`；截至2026-11-06最新复核，当前refs枚举为27个PR refs，其中6个dirty、21个clean。PR #14的`refs/pull/14/head`仍指向已脱敏的集成提交。
- 2026-11-06 PR #17的CI已改为所有PR变更均触发，并加入当前树敏感载荷扫描、归档分块扫描及M16生产门禁与PR base函数体一致性检查。最新Run #227（`42178408189`，HEAD=`4bb5a0b49b7517d8bb9a34282496971467ff4cc0`）的两个Job `127762112902`与`127762113083`均为Failure、`runner_id=0`、`runner_name=""`、`steps=[]`，日志下载返回`404 BlobNotFound`，没有执行任何工作流步骤；这不是代码断言失败，也不是代码PASS。即使Runner恢复，当前未获CR批准的M16合成分支仍应被门禁拒绝。

## 1. 结论：原先只识别 ZIP 不够，必须同时隔离 DOCX

对当前 `main` 的实际文件、压缩包目录和 Word 正文进行检查后，确认有两份必须作为 Judge-private 来源处理的文件。

| 来源ID | 来源文件 | Git 路径 | 私有指纹披露 | 大小 | 风险结论 |
|---|---|---|---|---:|---|
| JUDGE-SRC-ZIP-01 | Judge-private混合来源归档 | **路径、文件名和大小仅保存在Judge私有manifest** | **不在工程仓库披露** | 不披露 | 同一来源同时包含场景输入和私有Oracle，整份必须按私有来源处理 |
| JUDGE-SRC-DOCX-01 | Judge-private隐藏真值来源文档 | **路径、文件名和大小仅保存在Judge私有manifest** | **不在工程仓库披露** | 不披露 | 正文包含隐藏真值、预期状态/行动和禁止行为，整份必须按私有来源处理 |

私有归档内部成员包含说明、场景输入、隐藏真值和manifest。精确成员名称、大小、路径及指纹只保存在Judge私有manifest；工程仓库不记录这些映射。隐藏真值包括逐日预期结果、案例级预期和P0发布断言。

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
| Oracle派生文本缓存 | **路径、文件名、大小仅保存在Judge私有manifest** | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 不披露 | 含完整隐藏真值正文 |
| DOCX提取源文本 | **路径、文件名、大小仅保存在Judge私有manifest** | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 不披露 | 含案例推演正文及预期状态/行动 |
| 完整Scenario Controller场景缓存 | **路径、文件名、大小仅保存在受限场景manifest** | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 不披露 | 非Oracle，但含完整未来场景；仅允许Scenario Controller读取，旧审阅缓存副本也需清理 |
| DOCX审阅文本缓存 | **路径、文件名、大小仅保存在Judge私有manifest** | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 不披露 | 含完整提取正文 |
| DOCX重新提取文本缓存 | **路径、文件名、大小仅保存在Judge私有manifest** | `WITHHELD_IN_JUDGE_PRIVATE_MANIFEST` | 不披露 | 含完整提取正文及来源指纹 |

这些派生副本曾出现在多个旧分支的当前树中。2026-11-06最新只读扫描显示29/29个分支tip当前树均不含已知7类受限路径，但27个GitHub PR refs中仍有6个ref可读取受限路径。历史改写必须同时处理7条受限来源路径、17个归档分块，以及曾在公开审计元数据中出现的私有指纹。具体路径和指纹不得写入工程仓库，只能从Judge私有manifest在受限本地环境中读取。不得把这些副本继续留在审阅缓存或RAG输入中。

## 2. 目标存储布局

### 2.1 Agent/工程仓库

当前仓库：`olala95/allgongnengyixue`。

迁移完成后只保留：

- Agent业务代码、模块规格、SingleSource、公开测试契约。
- `controller_input/agent_visible.json`：已明确保留为公开合成场景输入；10个案例、300个日级节点，无Oracle/隐藏真值。公开仓库可见，不属于保密数据。
- `scenario_day_manifest.json` 等控制器调度元数据。
- 不包含Judge-private隐藏真值、原始混合来源归档、含预期状态的原始来源文档。

注意：`agent_visible.json` 是公开仓库中的完整300日合成场景时间表。**公开可见不等于业务Agent获准读取**；`Scenario Controller only` 是运行时角色边界，不是GitHub访问控制。它不含Oracle或预期判分结果，但完整未来日程已经公开，因此不得把它当作保密的留出测试集。业务Agent不得直读整个文件，也不得一次性收到未来30天事件；Controller/Actor每次只能生成当前 `case_id + virtual_day` 的最小 `PatientTurn` 投影。

### 2.2 独立 Judge 私有仓库

已创建独立私有仓库：`olala95/allgongnengyixue-judge-private`（Private）。本轮已将下列资产上传到 `datasets/health-management-agent-10x30/v0.1/`：

- 私有Oracle数据：从原始Judge-private来源中独立提取的隐藏真值。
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
5. 生成Judge-private包：包含私有Oracle、原始来源文档和私有manifest；精确成员映射只保存在Judge私有域。
6. 生成不包含Oracle SHA/内容的公开回执；私有Oracle SHA只写入Judge包内部manifest。
7. 输出目录必须位于Git工作树之外；默认不覆盖已有输出。
8. 提供 `project_current_turn()` 参考函数，只返回一个病例一个虚拟日的事件，不返回完整未来日程。

工具的本地合成单元测试：9项通过。它们验证拆分包成员互斥、原件保真、未来事件不进入单次投影、路径遍历拒绝、SHA不匹配拒绝、Judge字段误混入拒绝、禁止覆盖和输出目录隔离。

**测试边界：**这些是工具单元测试，不是已对当前GitHub原始ZIP/DOCX执行迁移，也不是ACL、四角色VM、PG16或M17端到端验收。

## 5. 本地迁移命令

在主工程仓库本地克隆中运行；输出目录必须在仓库之外：

```powershell
$RepoRoot = (Get-Location).Path
$Zip = $env:JUDGE_PRIVATE_ARCHIVE_PATH
$Docx = $env:JUDGE_PRIVATE_DOCX_PATH
if ([string]::IsNullOrWhiteSpace($Zip) -or -not (Test-Path -LiteralPath $Zip)) { throw 'Set JUDGE_PRIVATE_ARCHIVE_PATH from the private Judge manifest; do not copy its path into this repository.' }
if ([string]::IsNullOrWhiteSpace($Docx) -or -not (Test-Path -LiteralPath $Docx)) { throw 'Set JUDGE_PRIVATE_DOCX_PATH from the private Judge manifest; do not copy its path into this repository.' }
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

不得将任何Judge-private来源归档、隐藏真值文档、Oracle数据、派生缓存或私有manifest上传回主工程仓库。

## 6. Git历史清理：必须在私有仓库验收之后执行

当前两个私有来源由同一导入提交引入；具体提交SHA仅保存在受限本地证据，不在工程仓库披露。仅从当前目录删除不能消除历史提交中的对象。

### 6.1 当前refs与执行前置条件

- 私有Judge仓库已建立，原始ZIP、DOCX、独立Oracle和私有manifest已迁移并完成源完整性核验。
- ACL仍未独立验证；必须配置Codex/业务Agent真实身份DENY与Judge Runner只读ALLOW，并保存独立身份请求回执。
- 2026-11-06最新一次实时refs扫描：29个分支、0个标签、27个GitHub PR refs。执行前必须重新冻结写入并重新抓取所有refs；此数量只是本次扫描快照，不是未来执行时的固定值。
- 当前29/29分支tip树级扫描未发现已知7类受限路径；但27个PR refs中6个仍能读取受限路径。树级清洁不能证明全历史清洁。
- 旧Stage A镜像基于14个分支、0个标签、13个PR refs的旧快照；预演期间PR #9相关refs发生漂移，之后仓库又新增/更新分支和PR refs。旧Stage A镜像已过期，禁止直接推送。
- 通知所有本地开发者：历史改写后必须废弃旧clone、Codex工作区缓存和CI缓存并重新克隆；不能只执行普通git pull。
- 开放PR关闭/重建策略必须由Owner明确决定。未经Owner确认，不自动关闭、合并或重建PR。
- GitHub Support是否受理本项目的合成评测资料需由Support判断；不能假设其必然清理所有内部引用。

### 6.2 Stage A2：基于最新refs快照的本地镜像改写（不推送）

Stage A1已于2026-11-04执行：git-filter-repo 2.47.0处理967个提交、27个refs SHA变化；7条直接受限路径在本地改写镜像中零命中。但第03卷8个、第05卷9个，共17个codex-import分块仍可达。Stage A1是PARTIAL，不是历史清理PASS。

Stage A2必须在写入冻结后重新克隆最新远端快照，并将7条受限来源/派生路径、17个归档分块、精确内容重复Blob以及公开历史中的私有指纹/路径文本一起处理。

**执行合同：** 本节早期简化命令已废止，不得复制或单独执行。唯一可执行流程为第9.2节：它会先用GitHub API与git ls-remote交叉核对全部branch/tag/PR refs，再执行路径过滤、私有指纹文本替换、按内容SHA-256/Git Blob SHA识别并剔除精确重复Blob、全对象库扫描和650成员保全验证。

Stage A2输出至少包括：GitHub API与git ls-remote原始refs快照、改写前后refs快照、git-filter-repo完整日志、changed-refs、First Changed Commit(s)、受影响PR head、全部refs tip tree比较、24条受限路径扫描、私有文本指纹与精确Blob扫描、650个非受限成员SHA-256保全结果和LFS检查。所有私有路径、私有Blob ID、replacement rules及未脱敏日志只保存在本地受限目录。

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

### 6.5 2026-11-06 GitHub最新实时refs扫描结果

| 对象 | 当前结果 |
|---|---|
| 分支tip最新文件树 | 29/29未发现已知7类受限路径 |
| Git标签 | 0 |
| GitHub PR refs | 27个 |
| 仍显示受限路径的PR refs | 6个 |
| 干净PR refs | 21个 |

6个残留ref及受限路径数：

| GitHub ref | 受限路径数 |
|---|---:|
| refs/pull/1/head | 7/7 |
| refs/pull/2/merge | 7/7 |
| refs/pull/3/merge | 2/7 |
| refs/pull/7/head | 2/7 |
| refs/pull/8/head | 7/7 |
| refs/pull/10/head | 2/7 |

其余21个PR refs的最新tree未发现上述7类受限路径。新增/更新的PR #17、#21及PR #27相关refs已补扫，当前tip树未发现已知7类受限路径。tree扫描只验证当前tip树，不代表历史对象已清除。

### 6.6 Stage A/A2复核摘要

- Stage A本地预演：git-filter-repo 2.47.0处理967个提交、27个refs SHA变化；7条直接受限路径零命中。
- Stage A残留：17个归档分块仍可达（第03卷8个、第05卷9个），因此Stage A为PARTIAL。
- 归档保全前置评估：657个成员中7个受限、650个非受限；650个非受限成员在Stage A main历史中有同路径SHA256副本（417个历史版本、233个main tip版本）。Stage A2必须在新快照重新核验。
- Stage A原快照为14个分支、0个标签、13个PR refs；2026-11-06最新refs快照已为29个分支、0个标签、27个PR refs。旧镜像已过期，禁止直接推送。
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
| Scenario Controller输入分离 | PASS（当前树） | PR #13已合并；2026-11-06的29/29分支tip树级扫描未发现已知7类受限路径 |
| 本地历史改写预演 | PARTIAL / HOLD | Stage A处理967个提交/27个refs；7条直接路径零命中，但17个归档分块仍可达 |
| Stage A2本地历史改写 | NOT_RUN / REQUIRED | 需要当前refs新快照；同时过滤7条受限路径和17个分块；复核650个非受限成员 |
| 远端分支/标签历史推送 | NOT_RUN / OWNER_APPROVAL_REQUIRED | 旧Stage A镜像过期；未经Owner批准禁止force-push |
| GitHub PR refs清理 | NOT_RUN / BLOCKED | 27个PR refs中6个仍显示受限路径；需Stage A2/Stage B后复扫并联系Support |
| Codex/Agent反向读取DENY | NOT_RUN | 必须使用真实受限身份验证 |
| Judge Runner只读ALLOW | NOT_RUN | 尚无独立Judge Runner身份和访问审计回执 |
| M17四角色物理隔离 | NOT_RUN | 仓库拆分不能替代运行时隔离 |
| 独立PG16 Judge | NOT_RUN | 未执行真实独立数据库观察和签名结果验收 |

**P0保持OPEN / HOLD。** 截至2026-11-06最新快照，29/29分支tip树级检查未发现已知受限路径，但27个PR refs中仍有6个可读取受限路径。Stage A本地预演仅部分完成，17个归档分块仍可达；Stage A2、远端历史改写、GitHub Support清理、真实身份DENY/ALLOW、旧clone/缓存清理和M17运行隔离验收均未完成。不得关闭P0，也不得把当前仓库整体挂载给业务Agent执行盲测。


## 9. Stage A2执行加固补充（2026-11-06）

本节补齐Stage A2的关键技术点：**私有路径/指纹文本清理、精确内容重复Blob剔除、Git对象库全对象扫描（含不可达对象）、全部refs一致性核对、650个非受限成员逐项保全**。本节只授权在Owner控制的Windows本地隔离目录中生成候选镜像；不授权远端push、PR refs改写、GitHub Support清理或M16修改。

### 9.1 本地输入文件合同

以下文件全部位于仓库工作树之外，例如 **%USERPROFILE%\Judge-Isolation\\**。不得提交、复制到工程仓库、上传普通CI或写入公开日志。脚本另会在本地Evidence目录生成私有Blob ID清单，该文件同样不得外传。

| 文件 | 内容合同 |
|---|---|
| **allgongnengyixue-judge-private\datasets\health-management-agent-10x30\v0.1\manifest.judge.json** | Judge私有manifest；脚本只从中提取精确40/64位十六进制指纹，不输出值 |
| **history-purge-paths.private.txt** | 24条待删除Git路径：7条受限来源路径+17个归档分块路径，每行一条 |
| **private-fingerprints.additional.txt** | Stage A1/派生副本审计发现、但未收录于当前Judge manifest的额外私有SHA-256/Git Blob SHA；无额外值时也必须建立空文件 |
| **restricted-chunk-object-manifest-v2.tsv** | 17个归档分块的路径、Git Blob SHA-1和SHA-256基线；必须17行、路径/两类指纹均唯一。只使用path/git_blob_sha1/sha256字段，不依赖旧快照的可达性列 |
| **members-preserve.private.csv** | 650条非受限归档成员保全基线，列名严格为path,bytes,sha256；来自Stage A1可信原始证据，不得从改写后的仓库反向生成 |

Stage A2预扫描另会在本地Evidence目录生成 **matched-private-blob-ids.private.txt**。该文件是从当前原始镜像对象库按私有Git Blob SHA/内容SHA-256匹配得到的派生清单，只用于本次本地`--strip-blobs-with-ids`，不得上传或复用到其他快照。

**硬停止条件：**缺少任一文件、路径清单不是24条唯一记录、成员清单不是650条唯一记录、额外指纹尚未与Stage A1审计记录核对、私有指纹覆盖范围未经Owner确认，均不得运行改写命令。不得仅凭当前manifest.judge.json的字段数量推断历史派生副本指纹已经全部覆盖。

### 9.2 PowerShell本地执行流程

要求Windows PowerShell 7.4或更高版本（本流程暂不支持Windows PowerShell 5.1的原生命令stderr/错误终止语义）、Git、Python 3、Git LFS、GitHub CLI gh（已登录且具有目标私有仓库read权限）、通过pip安装的git-filter-repo 2.47.0或更高版本。先完成仓库写入冻结；冻结不是口头假设，必须暂停所有分支push、PR更新、合并和自动化写入。

下面脚本只在用户目录创建原始备份镜像、改写镜像和本地证据目录。脚本没有任何push命令。

```powershell
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSVersion -lt [version]'7.4.0') {
    throw 'STOP: run Stage A2 in PowerShell 7.4+; Windows PowerShell 5.1 is not supported.'
}

$RepoUrl = 'https://github.com/olala95/allgongnengyixue.git'
$RepoFullName = 'olala95/allgongnengyixue'
$JudgeRoot = Join-Path $env:USERPROFILE 'Judge-Isolation'
$JudgeManifest = Join-Path $JudgeRoot 'allgongnengyixue-judge-private\datasets\health-management-agent-10x30\v0.1\manifest.judge.json'
$PathFile = Join-Path $JudgeRoot 'history-purge-paths.private.txt'
$ChunkManifest = Join-Path $JudgeRoot 'restricted-chunk-object-manifest-v2.tsv'
$ExtraFingerprintFile = Join-Path $JudgeRoot 'private-fingerprints.additional.txt'
$PreserveCsv = Join-Path $JudgeRoot 'members-preserve.private.csv'

$Work = Join-Path $env:USERPROFILE 'judge-history-purge-stage-a2'
$Backup = Join-Path $Work 'allgongnengyixue-original-backup.git'
$Mirror = Join-Path $Work 'allgongnengyixue-filtered.git'
$Evidence = Join-Path $Work 'stage-a2-evidence'
$RulesFile = Join-Path $JudgeRoot 'replacement-rules.private.txt'
$BlobIdsFile = Join-Path $Evidence 'matched-private-blob-ids.private.txt'
$Verifier = Join-Path $Work 'stage_a2_verify.py'

function Assert-GitExit {
    param([string]$Step)
    if ($LASTEXITCODE -ne 0) { throw "STOP: command failed at $Step. No remote write was attempted." }
}

function Get-RemoteRefMap {
    $rows = & git ls-remote --refs $RepoUrl
    Assert-GitExit 'remote refs snapshot'
    $map = @{}
    foreach ($row in $rows) {
        $i = $row.IndexOf([char]9)
        if ($i -lt 1) { throw 'STOP: malformed remote ref row.' }
        $map[$row.Substring($i + 1)] = $row.Substring(0, $i)
    }
    return $map
}

function Get-GitHubApiRefMap {
    $repoInfoText = (& gh api "repos/$RepoFullName" | Out-String)
    Assert-GitExit 'GitHub repository metadata'
    $repoInfo = $repoInfoText | ConvertFrom-Json
    if (-not $repoInfo.private) { throw 'STOP: repository is not Private; do not continue.' }

    $branchText = (& gh api "repos/$RepoFullName/branches?per_page=100" | Out-String)
    Assert-GitExit 'GitHub API branch enumeration'
    $branches = @($branchText | ConvertFrom-Json)
    if ($branches.Count -ge 100) { throw 'STOP: branch API page may be truncated; paginate before Stage A2.' }

    $pullText = (& gh api "repos/$RepoFullName/git/matching-refs/pull/" | Out-String)
    Assert-GitExit 'GitHub API PR-ref enumeration'
    $pullRefs = @($pullText | ConvertFrom-Json)
    if ($pullRefs.Count -ge 100) { throw 'STOP: PR-ref API page may be truncated; paginate before Stage A2.' }

    $tagText = (& gh api "repos/$RepoFullName/git/matching-refs/tags/" | Out-String)
    Assert-GitExit 'GitHub API tag-ref enumeration'
    $tagRefs = @($tagText | ConvertFrom-Json)
    if ($tagRefs.Count -ge 100) { throw 'STOP: tag-ref API page may be truncated; paginate before Stage A2.' }

    $map = @{}
    foreach ($item in $branches) { $map["refs/heads/$($item.name)"] = [string]$item.commit.sha }
    foreach ($item in $pullRefs) { $map[[string]$item.ref] = [string]$item.object.sha }
    foreach ($item in $tagRefs) { $map[[string]$item.ref] = [string]$item.object.sha }
    return $map
}

function Get-LocalRefMap {
    param([string]$RepoPath)
    $rows = & git -C $RepoPath for-each-ref --format='%(refname) %(objectname)'
    Assert-GitExit 'local refs snapshot'
    $map = @{}
    foreach ($row in $rows) {
        $parts = $row -split ' ', 2
        if ($parts.Count -ne 2) { throw 'STOP: malformed local ref row.' }
        $map[$parts[0]] = $parts[1]
    }
    return $map
}

function Assert-RefMapEqual {
    param($Expected, $Actual, [string]$Label)
    if ($Expected.Count -ne $Actual.Count) { throw "STOP: ref count mismatch at $Label." }
    foreach ($name in $Expected.Keys) {
        if (-not $Actual.ContainsKey($name)) { throw "STOP: missing ref at $Label." }
        if ($Expected[$name] -ne $Actual[$name]) { throw "STOP: ref SHA drift at $Label." }
    }
}

function Write-PrivateLines {
    param([string]$FilePath, [string[]]$Lines)
    [System.IO.File]::WriteAllLines(
        $FilePath, $Lines, (New-Object System.Text.UTF8Encoding($false))
    )
}

# A. Environment and private-input checks. No private values are printed.
if (-not (Test-Path -LiteralPath $JudgeManifest)) { throw 'STOP: Judge private manifest missing.' }
if (-not (Test-Path -LiteralPath $PathFile)) { throw 'STOP: private purge-path file missing.' }
if (-not (Test-Path -LiteralPath $ChunkManifest)) { throw 'STOP: 17-chunk private fingerprint manifest missing.' }
if (-not (Test-Path -LiteralPath $ExtraFingerprintFile)) { throw 'STOP: additional fingerprint coverage file missing.' }
if (-not (Test-Path -LiteralPath $PreserveCsv)) { throw 'STOP: 650-member preservation baseline missing.' }
if (Test-Path -LiteralPath $Work) { throw 'STOP: Stage A2 work directory already exists; do not reuse a stale mirror.' }

# git filter-repo --version normally prints a script SHA, not a semantic version.
# Use pip's installed-package metadata for a verifiable minimum version gate.
& git --version *> $null
Assert-GitExit 'Git availability'
& git lfs version *> $null
Assert-GitExit 'Git LFS availability'
& gh auth status --hostname github.com *> $null
Assert-GitExit 'GitHub CLI authentication'
& python --version *> $null
Assert-GitExit 'Python availability'

# git filter-repo --version normally prints a script SHA, not a semantic version.
# Use pip's installed-package metadata for a verifiable minimum version gate.
$filterVersionText = (& python -c "from importlib.metadata import version; print(version('git-filter-repo'))" | Out-String).Trim()
Assert-GitExit 'git-filter-repo package version lookup'
$versionMatch = [regex]::Match($filterVersionText, '^(\d+\.\d+\.\d+)(?:[.+-].*)?$')
if (-not $versionMatch.Success) { throw 'STOP: cannot parse installed git-filter-repo package version.' }
if ([version]$versionMatch.Groups[1].Value -lt [version]'2.47.0') { throw 'STOP: git-filter-repo 2.47.0 or newer is required.' }
& git filter-repo -h *> $null
Assert-GitExit 'git-filter-repo command availability'

$purgePaths = @(
    Get-Content -LiteralPath $PathFile -Encoding UTF8 |
    ForEach-Object { $_.Trim() } |
    Where-Object { $_ -ne '' -and -not $_.StartsWith('#') }
)
if ($purgePaths.Count -ne 24 -or @($purgePaths | Sort-Object -Unique).Count -ne 24) {
    throw 'STOP: private purge list must contain exactly 24 unique paths.'
}
foreach ($p in $purgePaths) {
    if ($p.StartsWith('/') -or $p -match '^[A-Za-z]:' -or $p -match '(^|/)\.\.(/|$)' -or $p.Contains('\')) {
        throw 'STOP: purge list contains an absolute, traversal, or non-POSIX path.'
    }
}

$chunkRows = @(Import-Csv -LiteralPath $ChunkManifest -Delimiter ([char]9))
if ($chunkRows.Count -ne 17) { throw 'STOP: archive chunk fingerprint manifest must contain exactly 17 rows.' }
$chunkPaths = @($chunkRows | ForEach-Object { [string]$_.path })
$chunkBlobIds = @($chunkRows | ForEach-Object { [string]$_.git_blob_sha1 })
$chunkSha256 = @($chunkRows | ForEach-Object { [string]$_.sha256 })
if (@($chunkPaths | Sort-Object -Unique).Count -ne 17) { throw 'STOP: archive chunk paths are not unique.' }
if (@($chunkBlobIds | Sort-Object -Unique).Count -ne 17) { throw 'STOP: archive chunk Git Blob SHA-1 values are not unique.' }
if (@($chunkSha256 | Sort-Object -Unique).Count -ne 17) { throw 'STOP: archive chunk SHA-256 values are not unique.' }
foreach ($row in $chunkRows) {
    if ([string]$row.git_blob_sha1 -notmatch '(?i)^[0-9a-f]{40}$' -or
        [string]$row.sha256 -notmatch '(?i)^[0-9a-f]{64}$' -or
        [string]::IsNullOrWhiteSpace($row.path)) {
        throw 'STOP: malformed archive chunk fingerprint row.'
    }
}
if (@($chunkPaths | Where-Object { $purgePaths -notcontains $_ }).Count -ne 0) {
    throw 'STOP: the 17 chunk paths are not all included in the 24-path purge manifest.'
}
if (($purgePaths.Count - $chunkPaths.Count) -ne 7) {
    throw 'STOP: expected exactly seven additional restricted source/derived paths beside the 17 archive chunks.'
}

$members = @(Import-Csv -LiteralPath $PreserveCsv)
if ($members.Count -ne 650) { throw 'STOP: preservation CSV must contain exactly 650 rows.' }
$memberPaths = @($members | ForEach-Object { [string]$_.path })
if (@($memberPaths | Sort-Object -Unique).Count -ne 650) { throw 'STOP: preservation CSV has duplicate paths.' }
foreach ($m in $members) {
    if ([string]::IsNullOrWhiteSpace($m.path) -or $m.path.StartsWith('/') -or
        $m.path -match '^[A-Za-z]:' -or $m.path -match '(^|/)\.\.(/|$)' -or $m.path.Contains('\')) {
        throw 'STOP: invalid path in preservation CSV.'
    }
    if ([string]$m.bytes -notmatch '^\d+$' -or [string]$m.sha256 -notmatch '(?i)^[0-9a-f]{64}$') {
        throw 'STOP: invalid byte count or SHA256 in preservation CSV.'
    }
}

# Extract exact SHA-1/Git-Blob and SHA-256 values from the private manifest.
# Merge additional values found in the Stage A1/derived-copy audit.
$manifestRaw = Get-Content -LiteralPath $JudgeManifest -Raw -Encoding UTF8
$manifestObject = $manifestRaw | ConvertFrom-Json
$manifestFingerprints = @(
    [string]$manifestObject.source_archive.sha256,
    [string]$manifestObject.source_archive.git_blob_sha,
    [string]$manifestObject.source_hidden_truth_docx.sha256,
    [string]$manifestObject.source_hidden_truth_docx.git_blob_sha,
    [string]$manifestObject.oracle_private_json.sha256
)
if (@($manifestFingerprints | Where-Object { $_ -ne '' }).Count -ne 5) {
    throw 'STOP: expected five explicit Judge-private source fingerprints; reconcile the private manifest schema.'
}
$fingerprints = @(
    $manifestFingerprints
    $chunkBlobIds
    $chunkSha256
) | ForEach-Object { $_.ToLowerInvariant() }
foreach ($fp in $fingerprints) {
    if ($fp -notmatch '^(?:[0-9a-f]{40}|[0-9a-f]{64})$') {
        throw 'STOP: malformed fingerprint in Judge-private manifest.'
    }
}
$extraFingerprints = @(
    Get-Content -LiteralPath $ExtraFingerprintFile -Encoding UTF8 |
    ForEach-Object { $_.Trim().ToLowerInvariant() } |
    Where-Object { $_ -ne '' -and -not $_.StartsWith('#') }
)
foreach ($fp in $extraFingerprints) {
    if ($fp -notmatch '^(?:[0-9a-f]{40}|[0-9a-f]{64})$') {
        throw 'STOP: malformed value in additional private fingerprint file.'
    }
}
$fingerprints = @($fingerprints + $extraFingerprints | Sort-Object -Unique)
if ($fingerprints.Count -lt 5) { throw 'STOP: fewer than five private fingerprints found; reconcile the private manifest.' }

$rules = @(
    foreach ($fp in $fingerprints) { "regex:(?i)$fp==>WITHHELD_IN_JUDGE_PRIVATE_MANIFEST" }
    foreach ($privatePath in $purgePaths) { "literal:$privatePath==>WITHHELD_IN_JUDGE_PRIVATE_MANIFEST" }
) | Sort-Object -Unique
Write-PrivateLines -FilePath $RulesFile -Lines $rules

$freeze = Read-Host 'Confirm all remote writes/merges are frozen. Type REFS_FROZEN'
if ($freeze -cne 'REFS_FROZEN') { throw 'STOP: write freeze not confirmed.' }
$coverage = Read-Host 'Confirm additional fingerprints cover Stage A1 and all known derived private copies. Type COVERAGE_CONFIRMED'
if ($coverage -cne 'COVERAGE_CONFIRMED') { throw 'STOP: private fingerprint coverage not confirmed.' }

New-Item -ItemType Directory -Force $Work, $Evidence | Out-Null

# B. Freeze-consistent mirror creation. Any ref drift invalidates both mirrors.
$remoteBefore = Get-RemoteRefMap
$apiBefore = Get-GitHubApiRefMap
Assert-RefMapEqual $apiBefore $remoteBefore 'GitHub-API-vs-git-ls-remote'
$tagRefs = @($remoteBefore.Keys | Where-Object { $_.StartsWith('refs/tags/') })
$unknownRefs = @($remoteBefore.Keys | Where-Object {
    -not $_.StartsWith('refs/heads/') -and -not $_.StartsWith('refs/pull/')
})
if ($tagRefs.Count -gt 0 -or $unknownRefs.Count -gt 0) {
    throw 'STOP: tags or unreviewed ref namespaces exist; reconcile and obtain separate approval.'
}
Write-PrivateLines (Join-Path $Evidence 'remote-refs-before.tsv') @(
    $remoteBefore.Keys | Sort-Object | ForEach-Object { "$($_)" + [char]9 + "$($remoteBefore[$_])" }
)

& git clone --mirror $RepoUrl $Backup 2>&1 | Out-File (Join-Path $Evidence 'clone-backup.log') -Encoding UTF8
Assert-GitExit 'original backup mirror clone'
& git clone --mirror $RepoUrl $Mirror 2>&1 | Out-File (Join-Path $Evidence 'clone-working.log') -Encoding UTF8
Assert-GitExit 'working mirror clone'

$remoteAfterClone = Get-RemoteRefMap
Assert-RefMapEqual $remoteBefore $remoteAfterClone 'remote-after-clone'
Assert-RefMapEqual $remoteBefore (Get-LocalRefMap $Backup) 'backup-mirror'
Assert-RefMapEqual $remoteBefore (Get-LocalRefMap $Mirror) 'working-mirror'
Assert-RefMapEqual $remoteBefore (Get-GitHubApiRefMap) 'GitHub-API-after-clone'
$objectFormat = (& git -C $Backup rev-parse --show-object-format | Out-String).Trim()
Assert-GitExit 'Git object format check'
if ($objectFormat -ne 'sha1') { throw 'STOP: this Stage A2 strip-blob-ID procedure requires a SHA-1 Git object database.' }

# Disable accidental push in both local mirrors. Stage A2 never pushes.
& git -C $Backup remote set-url --push origin 'NO_PUSH_STAGE_A2'
Assert-GitExit 'disable backup push'
& git -C $Mirror remote set-url --push origin 'NO_PUSH_STAGE_A2'
Assert-GitExit 'disable working mirror push'

$refNames = @($remoteBefore.Keys | Sort-Object)
Write-PrivateLines (Join-Path $Evidence 'refs-before-stage-a2.tsv') @(
    $refNames | ForEach-Object { "$_" + [char]9 + "$($remoteBefore[$_])" }
)

# C. Preserve and verify LFS before rewriting. Logs remain local.
$LfsBefore = & git -C $Mirror lfs ls-files --all --long 2>&1
Assert-GitExit 'LFS inventory before rewrite'
Write-PrivateLines (Join-Path $Evidence 'lfs-before.txt') @($LfsBefore)

if (@($LfsBefore).Count -gt 0) {
    foreach ($repoPath in @($Backup, $Mirror)) {
        $lfsFetch = & git -C $repoPath lfs fetch --all origin 2>&1
        if ($LASTEXITCODE -ne 0) { throw 'STOP: could not fetch all LFS objects into both local mirrors.' }
        foreach ($ref in $refNames) {
            $lfsCheck = & git -C $repoPath lfs fsck --objects --pointers $ref 2>&1
            if ($LASTEXITCODE -ne 0) { throw 'STOP: pre-rewrite LFS verification failed.' }
        }
    }
}

# D. Create a local-only verifier. It never prints hashes, paths, or object IDs.
$verifierSource = @'
import argparse, csv, hashlib, json, re, subprocess, sys
from pathlib import Path

MARKER = b"WITHHELD_IN_JUDGE_PRIVATE_MANIFEST"

def git(repo, *args):
    p = subprocess.run(["git", "-C", str(repo), *args],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError("git operation failed")
    return p.stdout

def read_rules(path):
    rules = []
    for raw in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        if "==>" not in line:
            raise RuntimeError("invalid replacement rule")
        expression = line.split("==>", 1)[0]
        if expression.startswith("regex:(?i)"):
            value = expression[len("regex:(?i)"):]
            if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", value, re.I):
                raise RuntimeError("invalid private fingerprint rule")
            rules.append(("regex_i", value.lower().encode("ascii")))
        elif expression.startswith("literal:"):
            value = expression[len("literal:"):]
            if not value:
                raise RuntimeError("empty private path rule")
            rules.append(("literal", value.encode("utf-8")))
        else:
            raise RuntimeError("replacement rule must be regex:(?i) or literal:")
    unique = []
    seen = set()
    for kind, value in rules:
        key = (kind, value)
        if key not in seen:
            unique.append((kind, value))
            seen.add(key)
    fingerprints = {value for kind, value in unique if kind == "regex_i"}
    if len(fingerprints) < 5:
        raise RuntimeError("insufficient private fingerprints")
    if not any(kind == "literal" for kind, _ in unique):
        raise RuntimeError("private path rules are missing")
    return unique

def contains_private_text(data, rules):
    lowered = data.lower()
    for kind, needle in rules:
        if kind == "regex_i":
            if needle in lowered:
                return True
        elif needle in data:
            return True
    return False

def replace_private_text(data, rules):
    result = data
    for kind, needle in rules:
        if kind == "regex_i":
            result = re.sub(re.escape(needle), MARKER, result, flags=re.I)
        else:
            result = result.replace(needle, MARKER)
    return result

def read_blob_ids(path):
    ids = set()
    for raw in Path(path).read_text(encoding="ascii").splitlines():
        value = raw.strip().lower()
        if not value:
            continue
        if not re.fullmatch(r"[0-9a-f]{40}", value):
            raise RuntimeError("invalid matched private blob ID")
        ids.add(value)
    if not ids:
        raise RuntimeError("no exact private content blobs were identified")
    return ids

def purge_blob_ids(repo, path_file):
    result = set()
    for path in Path(path_file).read_text(encoding="utf-8-sig").splitlines():
        if not path.strip() or path.lstrip().startswith("#"):
            continue
        spec = ":(literal)" + path.strip()
        commits = git(repo, "log", "--all", "--full-history", "--format=%H", "--", spec)
        for commit in commits.decode("ascii").splitlines():
            listing = git(repo, "ls-tree", "-r", "-z", commit, "--", spec)
            for record in listing.split(b"\0"):
                if record:
                    meta, _ = record.split(b"\t", 1)
                    _, kind, oid = meta.split(b" ", 2)
                    if kind == b"blob":
                        result.add(oid.decode("ascii"))
    return result

def scan_all_objects(repo, rules, blob_ids_out=None, known_blob_ids=()):
    known_blob_ids = set(known_blob_ids)
    p = subprocess.Popen(
        ["git", "-C", str(repo), "cat-file", "--batch-all-objects", "--batch"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    counts, hit_objects, text_hit_objects = {}, 0, 0
    matched_blob_ids = set()
    sha1_fingerprints = {
        value.decode("ascii") for kind, value in rules
        if kind == "regex_i" and len(value) == 40
    }
    sha256_fingerprints = {
        value.decode("ascii") for kind, value in rules
        if kind == "regex_i" and len(value) == 64
    }
    max_len = max(len(value) for _, value in rules)
    while True:
        header = p.stdout.readline()
        if not header:
            break
        parts = header.rstrip(b"\n").split(b" ")
        if len(parts) != 3:
            p.kill()
            raise RuntimeError("invalid cat-file batch header")
        oid = parts[0].decode("ascii").lower()
        obj_type = parts[1].decode("ascii")
        remaining = int(parts[2])
        tail, text_hit = b"", False
        digest = hashlib.sha256() if obj_type == "blob" else None
        while remaining:
            chunk = p.stdout.read(min(1024 * 1024, remaining))
            if not chunk:
                p.kill()
                raise RuntimeError("truncated cat-file object")
            if digest is not None:
                digest.update(chunk)
            if not text_hit:
                combined = tail + chunk
                if contains_private_text(combined, rules):
                    text_hit = True
                tail = combined[-(max_len - 1):] if max_len > 1 else b""
            remaining -= len(chunk)
        if p.stdout.read(1) != b"\n":
            p.kill()
            raise RuntimeError("invalid cat-file object terminator")
        counts[obj_type] = counts.get(obj_type, 0) + 1
        content_hash_hit = False
        if digest is not None:
            if (oid in known_blob_ids or oid in sha1_fingerprints or
                    digest.hexdigest() in sha256_fingerprints):
                matched_blob_ids.add(oid)
                content_hash_hit = True
        if text_hit:
            text_hit_objects += 1
        if text_hit or content_hash_hit:
            hit_objects += 1
    p.stderr.read()
    rc = p.wait()
    if rc:
        raise RuntimeError("cat-file scan failed")
    if blob_ids_out:
        Path(blob_ids_out).write_text(
            "".join(value + "\n" for value in sorted(matched_blob_ids)),
            encoding="ascii"
        )
    return {
        "objects": sum(counts.values()),
        "blobs": counts.get("blob", 0),
        "commits": counts.get("commit", 0),
        "trees": counts.get("tree", 0),
        "tags": counts.get("tag", 0),
        "hit_objects": hit_objects,
        "text_hit_objects": text_hit_objects,
        "matched_private_blobs": len(matched_blob_ids)
    }

def ref_map(repo):
    raw = git(repo, "for-each-ref", "--format=%(refname) %(objectname)")
    result = {}
    for line in raw.decode("utf-8").splitlines():
        name, oid = line.split(" ", 1)
        result[name] = oid
    return result

def tree_map(repo, ref):
    raw = git(repo, "ls-tree", "-r", "-z", "--full-tree", ref)
    result = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        meta, path = record.split(b"\t", 1)
        mode, obj_type, oid = meta.split(b" ", 2)
        result[path] = (mode, obj_type, oid.decode("ascii").lower())
    return result

def blob(repo, oid):
    return git(repo, "cat-file", "blob", oid)

def compare_trees(before, after, rules, purge_file, blob_ids_file):
    purge = {
        x.strip().encode("utf-8")
        for x in Path(purge_file).read_text(encoding="utf-8-sig").splitlines()
        if x.strip() and not x.lstrip().startswith("#")
    }
    private_blob_ids = read_blob_ids(blob_ids_file)
    old_refs, new_refs = ref_map(before), ref_map(after)
    if set(old_refs) != set(new_refs):
        raise RuntimeError("ref names changed")
    removed = redacted = removed_private_blob_alias_entries = unexpected = 0
    old_cache, new_cache = {}, {}
    for ref in sorted(old_refs):
        old_tree, new_tree = tree_map(before, ref), tree_map(after, ref)
        old_paths, new_paths = set(old_tree), set(new_tree)
        for path in old_paths - new_paths:
            removed += 1
            _, old_type, old_oid = old_tree[path]
            if path in purge:
                continue
            if old_type == b"blob" and old_oid in private_blob_ids:
                removed_private_blob_alias_entries += 1
                continue
            unexpected += 1
        unexpected += len(new_paths - old_paths)
        for path in old_paths & new_paths:
            old_mode, old_type, old_oid = old_tree[path]
            new_mode, new_type, new_oid = new_tree[path]
            if (old_mode, old_type, old_oid) == (new_mode, new_type, new_oid):
                continue
            if old_mode != new_mode or old_type != b"blob" or new_type != b"blob":
                unexpected += 1
                continue
            if old_oid not in old_cache:
                old_cache[old_oid] = blob(before, old_oid)
            if new_oid not in new_cache:
                new_cache[new_oid] = blob(after, new_oid)
            old_data, new_data = old_cache[old_oid], new_cache[new_oid]
            old_hit = contains_private_text(old_data, rules)
            new_hit = contains_private_text(new_data, rules)
            expected_data = replace_private_text(old_data, rules)
            if old_hit and not new_hit and expected_data == new_data:
                redacted += 1
            else:
                unexpected += 1
    return {
        "refs_compared": len(old_refs),
        "removed_entries": removed,
        "removed_private_blob_alias_entries": removed_private_blob_alias_entries,
        "redacted_file_entries": redacted,
        "unexpected_tree_changes": unexpected
    }

def preserve_members(repo, csv_path):
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 650:
        raise RuntimeError("preservation manifest row count mismatch")
    seen, cache, matched = set(), {}, 0
    for row in rows:
        path = row["path"]
        if path in seen:
            raise RuntimeError("duplicate preservation path")
        seen.add(path)
        if path.startswith("/") or "\\" in path or ".." in Path(path).parts:
            raise RuntimeError("unsafe preservation path")
        expected_size = int(row["bytes"])
        expected_sha = row["sha256"].lower()
        if not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
            raise RuntimeError("invalid preservation digest")
        pathspec = ":(literal)" + path
        commits = git(repo, "log", "--all", "--full-history", "--format=%H", "--", pathspec)
        oids = set()
        for commit in commits.decode("ascii").splitlines():
            listing = git(repo, "ls-tree", "-r", "--full-tree", commit, "--", pathspec)
            for line in listing.splitlines():
                match = re.match(rb"^\d+\s+blob\s+([0-9a-f]{40,64})\t", line)
                if match:
                    oids.add(match.group(1).decode("ascii").lower())
        ok = False
        for oid in oids:
            if oid not in cache:
                data = blob(repo, oid)
                cache[oid] = (len(data), hashlib.sha256(data).hexdigest())
            size, digest = cache[oid]
            if size == expected_size and digest == expected_sha:
                ok = True
                break
        if not ok:
            raise RuntimeError("a preserved member is missing or changed")
        matched += 1
    return {"expected": 650, "matched": matched, "mismatch": 0}

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--repo", required=True)
    s.add_argument("--rules", required=True)
    s.add_argument("--blob-ids-out")
    s.add_argument("--paths")
    s.add_argument("--known-blob-ids")
    c = sub.add_parser("compare")
    c.add_argument("--before", required=True)
    c.add_argument("--after", required=True)
    c.add_argument("--rules", required=True)
    c.add_argument("--paths", required=True)
    c.add_argument("--blob-ids", required=True)
    v = sub.add_parser("preserve")
    v.add_argument("--repo", required=True)
    v.add_argument("--csv", required=True)
    a = ap.parse_args()
    try:
        if a.mode == "scan":
            known = read_blob_ids(a.known_blob_ids) if a.known_blob_ids else set()
            if a.paths:
                known.update(purge_blob_ids(a.repo, a.paths))
            result = scan_all_objects(a.repo, read_rules(a.rules), a.blob_ids_out, known)
        elif a.mode == "compare":
            result = compare_trees(
                a.before, a.after, read_rules(a.rules), a.paths, a.blob_ids
            )
        else:
            result = preserve_members(a.repo, a.csv)
        print(json.dumps({"mode": a.mode, **result}, ensure_ascii=False))
        if a.mode == "compare" and result["unexpected_tree_changes"] != 0:
            return 2
        return 0
    except Exception:
        print(json.dumps({"mode": a.mode, "verification": "FAILED"}, ensure_ascii=False))
        return 2

if __name__ == "__main__":
    sys.exit(main())
'@
[System.IO.File]::WriteAllText($Verifier, $verifierSource, (New-Object System.Text.UTF8Encoding($false)))

# Pre-scan the original backup. A zero-hit result means fingerprint coverage must be reconciled.
$preScan = & python $Verifier scan --repo $Backup --rules $RulesFile --paths $PathFile --blob-ids-out $BlobIdsFile
Assert-GitExit 'pre-rewrite full-object fingerprint and exact-blob scan'
$preScan | Out-File (Join-Path $Evidence 'object-scan-before.json') -Encoding UTF8
$preResult = $preScan | ConvertFrom-Json
if ($preResult.hit_objects -lt 1) { throw 'STOP: pre-scan found no known private path/fingerprint; reconcile coverage before rewriting.' }
if ($preResult.matched_private_blobs -lt 17) { throw 'STOP: fewer than 17 exact archive/private-content Blobs were identified; reconcile private fingerprints and source coverage.' }
$matchedBlobIds = @(Get-Content -LiteralPath $BlobIdsFile -Encoding ASCII)
$missingChunkBlobIds = @($chunkBlobIds | Where-Object { $matchedBlobIds -notcontains $_ })
if ($missingChunkBlobIds.Count -ne 0) { throw 'STOP: one or more of the 17 expected archive chunk Blobs are absent from the current mirror object scan.' }
# Check the independent preservation baseline before rewriting, too.
& python $Verifier preserve --repo $Backup --csv $PreserveCsv |
    Out-File (Join-Path $Evidence 'members-preservation-before.json') -Encoding UTF8
Assert-GitExit '650-member baseline before rewrite'

# E. One local rewrite: remove 24 paths and replace private fingerprints in blobs and commit/tag messages.
$filterArgs = @(
    '--sensitive-data-removal', '--force', '--no-fetch',
    '--invert-paths', '--paths-from-file', $PathFile,
    '--strip-blobs-with-ids', $BlobIdsFile,
    '--replace-text', $RulesFile,
    '--replace-message', $RulesFile
)
$filterOutput = & git -C $Mirror filter-repo @filterArgs 2>&1
$filterExit = $LASTEXITCODE
Write-PrivateLines (Join-Path $Evidence 'git-filter-repo-stage-a2.log') @($filterOutput)
if ($filterExit -ne 0) { throw 'STOP: git-filter-repo failed. Keep both mirrors; do not push.' }

# Scan all objects immediately after filter-repo, before explicit reflog expiry/GC.
# This captures any old/unreachable objects still present at this point.
$preGcScan = & python $Verifier scan --repo $Mirror --rules $RulesFile --known-blob-ids $BlobIdsFile
Assert-GitExit 'post-filter pre-GC full-object fingerprint scan'
$preGcScan | Out-File (Join-Path $Evidence 'object-scan-before-gc.json') -Encoding UTF8

# Prune reflogs and unreachable objects only in the disposable filtered mirror.
& git -C $Mirror reflog expire --expire=now --all
Assert-GitExit 'expire filtered-mirror reflogs'
& git -C $Mirror gc --prune=now
Assert-GitExit 'prune filtered-mirror unreachable objects'

# F. Preserve git-filter-repo audit files locally.
$filterDirText = (& git -C $Mirror rev-parse --git-path filter-repo | Out-String).Trim()
$filterDir = if ([System.IO.Path]::IsPathRooted($filterDirText)) { $filterDirText } else { Join-Path $Mirror $filterDirText }
foreach ($name in @('changed-refs','ref-map','commit-map','first-changed-commits','original_lfs_objects','orphaned_lfs_objects')) {
    $source = Join-Path $filterDir $name
    if (Test-Path -LiteralPath $source) { Copy-Item -LiteralPath $source -Destination (Join-Path $Evidence $name) -Force }
}

$refsAfter = Get-LocalRefMap $Mirror
if ($refsAfter.Count -ne $remoteBefore.Count) { throw 'STOP: ref count changed unexpectedly after rewrite.' }
foreach ($name in $remoteBefore.Keys) {
    if (-not $refsAfter.ContainsKey($name)) { throw 'STOP: a ref disappeared during rewrite.' }
}
Write-PrivateLines (Join-Path $Evidence 'refs-after-stage-a2.tsv') @(
    $refsAfter.Keys | Sort-Object | ForEach-Object { "$_" + [char]9 + "$($refsAfter[$_])" }
)

# G. Verify all 24 paths are absent from all remaining ref histories.
$remainingPaths = 0
foreach ($p in $purgePaths) {
    $hits = & git -C $Mirror log --all --full-history --format=%H -- ":(literal)$p"
    Assert-GitExit 'restricted-path history scan'
    if (@($hits).Count -gt 0) { $remainingPaths++ }
}
if ($remainingPaths -ne 0) { throw 'STOP: one or more restricted paths remain in ref history.' }

# H. Compare every ref tip tree, scan every object, and verify all 650 safe members.
$treeResultText = & python $Verifier compare --before $Backup --after $Mirror --rules $RulesFile --paths $PathFile --blob-ids $BlobIdsFile
if ($LASTEXITCODE -ne 0) { throw 'STOP: ref-tip tree comparison failed.' }
$treeResultText | Out-File (Join-Path $Evidence 'ref-tip-tree-comparison.json') -Encoding UTF8
$treeResult = $treeResultText | ConvertFrom-Json

$preserveResultText = & python $Verifier preserve --repo $Mirror --csv $PreserveCsv
if ($LASTEXITCODE -ne 0) { throw 'STOP: 650-member preservation verification failed.' }
$preserveResultText | Out-File (Join-Path $Evidence 'members-preservation.json') -Encoding UTF8
$preserveResult = $preserveResultText | ConvertFrom-Json

& git -C $Mirror fsck --full --no-reflogs --unreachable 2>&1 |
    Out-File (Join-Path $Evidence 'git-fsck-unreachable.txt') -Encoding UTF8
Assert-GitExit 'full fsck after pruning'
$fsckText = Get-Content (Join-Path $Evidence 'git-fsck-unreachable.txt') -Raw
if ($fsckText -match '(?i)\b(unreachable|dangling)\b') {
    throw 'STOP: unreachable or dangling Git objects remain after pruning.'
}

$postScan = & python $Verifier scan --repo $Mirror --rules $RulesFile --known-blob-ids $BlobIdsFile
Assert-GitExit 'post-rewrite full-object fingerprint scan'
$postScan | Out-File (Join-Path $Evidence 'object-scan-after.json') -Encoding UTF8
$postResult = $postScan | ConvertFrom-Json
if ($postResult.hit_objects -ne 0 -or $postResult.matched_private_blobs -ne 0) { throw 'STOP: private paths, fingerprints, or exact-content blobs remain in the complete Git object database.' }

# I. LFS after-check. Keep orphaned LFS IDs as local evidence; do not delete or upload them.
$LfsAfter = & git -C $Mirror lfs ls-files --all --long 2>&1
Assert-GitExit 'LFS inventory after rewrite'
Write-PrivateLines (Join-Path $Evidence 'lfs-after.txt') @($LfsAfter)
if (@($LfsAfter).Count -gt 0) {
    foreach ($ref in $refsAfter.Keys) {
        $lfsCheck = & git -C $Mirror lfs fsck --objects --pointers $ref 2>&1
        if ($LASTEXITCODE -ne 0) { throw 'STOP: post-rewrite LFS verification failed.' }
    }
}
& git -C $Mirror count-objects -vH 2>&1 |
    Out-File (Join-Path $Evidence 'git-object-store-after.txt') -Encoding UTF8
Assert-GitExit 'object-store statistics'

$orphanFile = Join-Path $filterDir 'orphaned_lfs_objects'
$orphanCount = if (Test-Path -LiteralPath $orphanFile) {
    @(Get-Content -LiteralPath $orphanFile | Where-Object { $_.Trim() -ne '' }).Count
} else { 0 }

# Confirm the remote did not drift while the local rewrite was running.
Assert-RefMapEqual $remoteBefore (Get-RemoteRefMap) 'remote-after-local-rewrite'
Assert-RefMapEqual $remoteBefore (Get-GitHubApiRefMap) 'GitHub-API-after-local-rewrite'

@"
stage_a2_local_rewrite=COMPLETED
remote_push=NOT_RUN
restricted_paths_expected=24
restricted_paths_remaining=$remainingPaths
private_fingerprint_count=$($fingerprints.Count)
private_fingerprint_and_path_hits_after=$($postResult.hit_objects)
private_exact_blob_hits_after=$($postResult.matched_private_blobs)
private_blob_alias_tree_entries_removed=$($treeResult.removed_private_blob_alias_entries)
preservation_members_expected=650
preservation_members_matched=$($preserveResult.matched)
tree_comparison_unexpected=$($treeResult.unexpected_tree_changes)
lfs_orphan_count=$orphanCount
stage_b=OWNER_APPROVAL_REQUIRED
"@ | Set-Content -LiteralPath (Join-Path $Evidence 'stage-a2-local-summary.txt') -Encoding UTF8

Write-Host 'Stage A2 local verification completed. No remote push was performed.'
Write-Host "Evidence directory: $Evidence"
Write-Host 'Do not upload private rules, purge paths, preservation CSV, raw LFS lists, or unredacted logs to the engineering repository.'
```

### 9.3 本地验证器说明

上面PowerShell会在Work目录生成一个仅本地使用的Python标准库验证器。它执行三项检查：

1. 使用git cat-file --batch-all-objects --batch逐对象读取对象数据库中的blob、commit、tree、tag内容；扫描所有私有路径/指纹文本，并对每个Blob计算SHA-256、同时核对Git Blob SHA及24条受限路径的所有历史Blob。按匹配结果生成仅本地使用的私有Blob ID清单，供git-filter-repo的--strip-blobs-with-ids精确剔除重复内容；同时保留17个分块指纹基线逐项命中与缺失即停止的门禁；路径历史Blob识别不能代替该私有基线。改写后继续用原始私有Blob清单复扫，不能从清理后的路径重建基线。该范围不局限于git rev-list --objects --all可达对象；输出只含对象总数、命中数和匹配Blob数量，不输出指纹值、路径或对象ID。
2. 对每个原始/改写ref tip执行git ls-tree -r -z比较，连同文件模式核验。允许的差异只有24条指定路径删除、经确认的私有重复Blob别名删除，以及旧Blob中的私有路径/指纹文本被精确替换。新增文件、模式变化、非预期内容变化、ref名变化均失败。
3. 在改写前后均对650条独立保全清单逐项查找历史提交中的同路径blob，并核对字节数与SHA-256；任一成员缺失或不一致即失败。若受限Blob别名剔除影响保全成员，后验检查必须阻断。

2026-11-06合成验证：在临时Git仓库中用git-filter-repo 2.47.0实际执行候选改写，12项检查通过，覆盖24路径删除、压缩二进制SHA-256匹配、仅对象ID匹配、无独立指纹的路径Blob别名剔除、不可达对象扫描、3个refs保留、650成员前后保全及模式/摘要变化拒绝。只使用合成数据；这不是目标仓库Stage A2验收。PowerShell 7.4外层流程仍未实际执行；云端真实执行还需要登录、私有manifest、覆盖确认和可核验冻结快照。

### 9.4 Stage A2通过标准与停止条件

只有以下条件全部满足，才可将Stage A2标记为本地PASS：

- 改写前refs快照与冻结窗口内GitHub API和git ls-remote完全对应；仓库必须为Private，标签为0，所有PR refs均已抓取。
- 7条受限来源/派生路径和17个归档分块路径在所有refs历史中均无记录；17个分块的Git Blob SHA-1与SHA-256均在原始镜像逐项命中、在改写后全对象库中逐项零命中；24条路径文本在改写后全部Git对象（含commit/tag/tree/blob）中零命中。
- 650个非受限成员全部同路径、同字节数、同SHA-256。
- 所有refs tip Tree比较无非预期变化；仅允许24条受限路径删除、精确私有Blob别名删除和私有路径/指纹文本替换；文件模式必须保持一致。
- git fsck --full --no-reflogs --unreachable无unreachable/dangling对象。
- git cat-file --batch-all-objects --batch全对象扫描的私有路径/指纹文本命中数为0，且按SHA-256/Git Blob SHA识别的精确私有内容Blob命中数为0。
- Git LFS全历史清单、各ref的git lfs fsck --objects --pointers和orphaned_lfs_objects均已检查；若存在LFS orphan，保留本地清单并列为GitHub Support处理项，不得自行推断服务器端已删除。
- changed-refs、ref-map、commit-map、first-changed-commits、原始/改写refs快照、树比较摘要、650成员摘要、对象扫描摘要和LFS证据均已保存在本地受限目录。

任一项失败，立即丢弃改写镜像并从最新冻结快照重新开始；不得在失败镜像上继续补丁式改写，更不得推送。原始备份镜像保持不动。

### 9.5 Stage A2与Stage B边界

Stage A2通过只代表本地候选历史已满足验证条件，不授权远端改写。Stage B仍需Owner单独批准最新refs快照、所有changed-refs、First Changed Commit(s)、受影响PR数量、650成员保全证据、LFS orphan清单、回滚镜像、维护窗口和旧clone处置。GitHub管理的refs/pull/*不能作为普通分支强推；需要按GitHub官方敏感数据清理流程向Support提交受影响PR和First Changed Commit(s)信息。

注意：本地镜像的全对象扫描只覆盖实际克隆到本地对象数据库的对象；GitHub服务器端未公开的缓存、隐藏对象、PR缓存和其他clone不在本地扫描范围内，必须在Stage B后由GitHub Support及旧clone清理流程处理。

参考：
- [GitHub：Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
- [git-filter-repo官方文档](https://github.com/newren/git-filter-repo/blob/main/Documentation/git-filter-repo.txt)
- [Git LFS fsck文档](https://github.com/git-lfs/git-lfs/blob/main/docs/man/git-lfs-fsck.adoc)

**本补充不改变当前状态：Stage A2仍为NOT_RUN，Stage B仍为OWNER_APPROVAL_REQUIRED，Issue #11继续OPEN / P0 HOLD。上述脚本尚未在Owner本地隔离环境执行，不得标记为验收PASS。**

