# GitHub Issues 与 Pull Requests 逐项处置清单 V1.0

> **2026-11-05实时状态补记（优先于下方早期交叉表）：** 当前开放PR为#2/#3/#9/#16/#17，共337条文件变更记录、321个唯一路径；PR #14已并入PR #17分支（GitHub显示merged=true，但未进入main），PR #15已关闭未合并。PR #16仍堆叠于#17。PR #17现包含SingleSource物理归位及PR #14的11文件安全修订，共114个变更文件/117个提交；Static CI两次运行均成功。当前仓库21个分支、0个标签、17个PR refs；PR #14合入PR #17后其临时merge ref已不存在；21/21分支tip树级无7条受限路径，17个PR ref树中6个仍能看到受限路径、11个干净。旧Stage A镜像的17个归档分块对象仍曾可达；本次只读树扫描不验证当前远端历史对象可达性，Stage A2仍NOT_RUN，P0保持OPEN/HOLD。下方交叉表中的PR #14/#15及旧路径记录应按本补记理解；PR #2/#9的SingleSource增量必须迁移到根目录唯一目标，不得恢复旧目录。

- 仓库：`olala95/allgongnengyixue`
- 审查日期：2026-11-05
- 审查范围：5个开放Issue、5个开放PR、PR #8历史重复、相关PR refs与关键交付证据
- 性质：只读审查形成的治理建议；不代表Owner批准、CR批准、医学审核或开发放行

> **执行边界更新：** 初始审查阶段只创建治理清单分支，未修改main。2026-11-05用户确认后，已整理PR #14的临时提交并快进集成到PR #17分支；main未修改，未删除文件，未执行公开仓库全历史改写/force-push，未改变Issue #11状态。此处“保留”仍指候选或审计资产，不代表批准进入产品或生产。

## 1. 执行摘要

- 当前开放PR：5个（#2、#3、#9、#16、#17），全部Draft；PR #14已并入PR #17分支、PR #15已关闭未合并；当前5个开放PR均无正式Review提交。
- 当前开放Issue：5个（#4、#5、#6、#11、#12）。
- 五个开放PR合计337条文件变更记录，涉及321个不同路径；跨PR仍存在重复修改。
- PR #2是150文件/585提交的大型综合候选；PR #3是32文件/91提交研究与V0.3候选；PR #9是38文件/143提交全局审查与GDEC-04；PR #14是11文件/59提交P0治理（已并入#17分支，未进入main）；PR #16是3文件/16提交M03/M04专项（仍堆叠在#17上）；PR #17现为114文件/117提交，包含SingleSource归位与PR #14安全修订。
- PR #8已关闭未合并，其4个变更路径全部包含在PR #9中，应视为被PR #9替代的历史PR，不重开。
- P0 Judge隔离仍是最高阻断：最新只读扫描21/21分支tip树级清洁；17个PR refs中仍有6个可读取受限路径。旧Stage A镜像曾发现17个归档分块对象可达；本轮未完成当前远端全历史对象复扫，Stage A2和远端推送未完成；私有仓库迁移已核验，ACL未独立验证。
- 不允许把静态测试、合成参考模型或候选PG16测试写成产品E2E、官方M17 PASS、临床有效性或生产放行。

## 2. 当前开放PR总表

| PR | 标题 | 文件数 | 提交数 | 状态 | 分支 | 比较状态 |
|---|---|---:|---:|---|---|---|
| [#2](https://github.com/olala95/allgongnengyixue/pull/2) | 功能医学健康管理Agent全架构升级与P0/P1候选整改 | 150 | 585 | Draft | `research/full-agent-technology-transfer-v1` | diverged / behind main 4; mergeable=false |
| [#3](https://github.com/olala95/allgongnengyixue/pull/3) | 七大方向国际研究对标与架构升级补充规格 V1.0 | 32 | 91 | Draft | `research/20261104-seven-directions-v1` | diverged / behind main 4; mergeable=false |
| [#9](https://github.com/olala95/allgongnengyixue/pull/9) | 全局架构总审查与P0决议执行矩阵 | 38 | 143 | Draft | `audit/20261104-global-architecture-v1-rebased` | diverged / behind main 2; mergeable=true but Draft |
| [#16](https://github.com/olala95/allgongnengyixue/pull/16) | M03/M04长期记忆与自主运行统一整改 | 3 | 16 | Draft | `research/m03-m04-memory-runtime-v1` | stacked on #17; ahead 16 / behind 0 |
| [#17](https://github.com/olala95/allgongnengyixue/pull/17) | SingleSource归位 + PR #14 Judge安全修订集成 | 114 | 117 | Draft | `cleanup/20261105-singlesource-physical-consolidation` | ahead 117 / behind 0; static CI PASS (latest current-head run success) |

### 2.1 统一处理原则

1. 全部PR继续保持Draft，直至P0历史/refs清理、目标分支同步、文件权威关系和Owner/CR门禁满足。
2. 不按“PR显示mergeable=true”直接合并；PR #9虽显示mergeable，但仍是Draft且相对main落后2个提交。
3. PR #2/#3分别落后main 4个提交且compare为diverged；不能直接合并。
4. PR #16仍堆叠在PR #17分支上；PR #14已快进集成到PR #17分支（GitHub显示merged=true），但两者都未进入main。PR #17相对main无behind提交，静态CI两次运行成功，但仍受P0历史/refs治理和正式审核门禁约束。
5. 五个开放PR当前均无正式Review提交；不得把作者自审、CI成功或AI审查写成Owner批准。

## 3. Issues逐项处置

| Issue | 标题 | 当前状态 | 处置建议 |
|---|---|---|---|
| [#4](https://github.com/olala95/allgongnengyixue/issues/4) | P0/P1-F开发准入阻断项：Owner签核、正式CR与既有数据库只读基线 | OPEN | 保留；人工审批总入口，Owner/CR和只读基线未完成前不关闭。 |
| [#5](https://github.com/olala95/allgongnengyixue/issues/5) | 医学安全与循证专业审查：功能医学健康管理Agent V1.0 | OPEN | 保留；必须由合格临床、营养、药学、循证、安全和隐私人员审查，AI/自动化不能代签。 |
| [#6](https://github.com/olala95/allgongnengyixue/issues/6) | P1-F 24个个人健康上下文检索场景接入M17正式评测注册 | OPEN | 保留；M17 Owner批准Pack 9注册和23条断言映射后才可改官方Registry；依赖#11和#4。 |
| [#11](https://github.com/olala95/allgongnengyixue/issues/11) | P0：隔离M17虚拟用户Judge真值并清理所有Git历史引用 | OPEN | P0最高优先级；私有仓库迁移和当前树清洁已完成，但Git历史/PR refs清理、ACL和真实身份DENY/ALLOW仍未完成。 |
| [#12](https://github.com/olala95/allgongnengyixue/issues/12) | P1-A至P1-F：统一架构方案、接口合同、实验预注册与开发准入规格 | OPEN | 保留；修正分支关系，说明其以PR #2 HEAD为父基线，不是对main的独立小分支。 |

### 3.1 Issue #11必须纠正的状态

根据PR #14中的Runbook与source_inventory：
- 独立私有Judge仓库已存在，原始ZIP/DOCX迁移并完成源SHA256/包结构核验；“创建私有仓库”不应继续作为未完成项。
- 截至2026-11-04，14/14分支tip的7个受限路径不存在；2026-11-05实时复核扩大到21/21分支tip，仍未发现7条受限路径。
- 仍未完成：Git历史改写、GitHub管理的旧PR refs清理、ACL独立验证、Judge Runner只读ALLOW、Codex/业务Agent真实身份DENY、四角色物理隔离和M17独立PG16运行。
- 因此Issue #11必须保持OPEN / P0 HOLD；不得因迁移完成或当前树清洁而关闭。

### 3.2 Issue #12分支关系纠正

Issue #12当前描述容易让人误认为`p1/unified-specifications-v2`相对main只包含少量P1文件。实际比较结果：

| 比较基线 | Ahead | Behind | 变更文件 |
|---|---:|---:|---:|
| main → p1/unified-specifications-v2 | 621 commits | 4 commits | 160 paths |
| PR #2 HEAD → p1/unified-specifications-v2 | 36 commits | 0 commits | 19 paths（10 modified、9 added） |

正确解释：P1分支以PR #2候选HEAD为父基线，新增/修改19个P1相关路径；它不是一个可直接对main合并的独立小PR。后续若要独立交付，应从经批准的干净基线重新组织，或明确以PR #2作为父PR的堆叠关系。Issue正文中“15份文件”的说法需要按实际19个变更路径校正。

## 4. 跨PR重复文件与唯一权威入口

- PR #2 × PR #3：8个重复路径
  - `00_先看这里.md`
  - `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt`
  - `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt`
  - `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt`
  - `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx`
  - `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip`
  - `99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt`
  - `99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt`
- PR #2 × PR #9：3个重复路径
  - `00_权威合同_SingleSource/core_contracts.sql`
  - `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx`
  - `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip`
- PR #2 × PR #14：2个重复路径
  - `00_先看这里.md`
  - `README.md`
- PR #2 × PR #15：1个重复路径
  - `README.md`
- PR #3 × PR #9：3个重复路径
  - `00_文件管理/01_文件索引.md`
  - `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx`
  - `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip`
- PR #3 × PR #14：1个重复路径
  - `00_先看这里.md`
- PR #3 × PR #16：1个重复路径
  - `04_方案编写工作区/20261102_架构优化升级与模块补齐/README_本轮修改清单与阅读顺序.md`
- PR #14 × PR #15：1个重复路径
  - `README.md`

### 4.1 唯一入口裁决

| 文件 | 涉及PR | 推荐权威处理 |
|---|---|---|
| `README.md` | #2、#14、#15 | 以PR #14最新P0安全状态为基础，吸收PR #15导航优化；PR #2首页变更仅作参考。 |
| `00_先看这里.md` | #2、#3、#14 | 以PR #14的P0警告为安全基准，合并PR #3研究入口。 |
| `00_文件管理/01_文件索引.md` | #3、#9 | 合并研究资料和GDEC-04资料索引，只维护一个索引版本。 |
| `00_文件管理/03_全量文件索引.md` | #14 | 以PR #14全量索引为基础，后续文件变更同步更新。 |
| `04_方案编写工作区/20261102_架构优化升级与模块补齐/README_本轮修改清单与阅读顺序.md` | #3、#16 | 合并七方向研究、V0.3工作簿、M03/M04专项入口，保持一个工作区阅读入口。 |
| `00_权威合同_SingleSource/core_contracts.sql` | #2、#9 | 拆出独立合同变更审查；不能随文档PR一起合并。 |

## 5. P0 Judge真值隔离：不可越过的合并门禁

PR #14的Runbook/source_inventory显示：
- 原始10人30天DOCX与ZIP已迁入独立私有仓库，源完整性核验通过。
- 7个受限路径在21/21分支tip当前树中不存在。
- 原始DOCX/ZIP仍在以下GitHub PR refs中可见：`refs/pull/1/head`、`refs/pull/2/merge`、`refs/pull/3/merge`、`refs/pull/7/head`、`refs/pull/8/head`、`refs/pull/10/head`。
- Oracle派生文本旧refs子集为PR #1、#2、#8。
- 上述6个refs不是“6个当前开放PR”：#1/#7/#10已合并，#8已关闭未合并，#2/#3仍开放。

**P0仍为OPEN / HOLD。** Stage A本地预演处理967个提交/27个refs，7条直接路径零命中，但17个归档分块仍可达；650个非受限成员的同路径副本已通过前置保全评估，仍需在新快照Stage A2复核。当前21/21分支tip树级清洁，但17个PR refs中仍有6个可读取受限路径。旧Stage A快照已过期，禁止直接推送。Stage A2、Owner批准后的远端历史改写、GitHub Support处理、旧clone/缓存处置、身份DENY/ALLOW和M17隔离验收完成前，不合并会传播旧历史的PR。不得恢复DOCX、ZIP或任何Oracle/完整未来场景派生缓存。
### 5.1 公开场景输入与私有Judge指纹边界

- `controller_input/agent_visible.json`是公开合成场景输入：10个案例、300个日级节点，不含Oracle、隐藏真值或预期判分结果；公开manifest可以保留该公开文件自身的SHA-256。
- “Scenario Controller only”是运行时角色边界，不是GitHub ACL。完整未来场景表已公开可读，因此不是保密留出测试集；业务Agent不得直读完整文件，每次只接收当前`case_id + virtual_day`的最小`PatientTurn`投影。
- 原始混合ZIP、隐藏真值DOCX、Oracle及受限派生文件的SHA-256/Git Blob指纹均属于私有完整性元数据，只能保存在Judge私有仓库`manifest.judge.json`和受限本地证据；不得进入公开Issue/PR、主仓库文件、普通CI日志、Prompt或RAG。
- PR #14安全修订已集成到PR #17候选树；对PR #17当前11个审计文件扫描，已知私有SHA-256/Git Blob指纹为0命中。对照扫描发现公开main仍有4个关键审计文件命中旧指纹；该结果只代表当前树，不能证明旧提交Blob已清除；Stage A2仍须扫描全部可达历史版本。



### 5.2 PR #14元数据审查提醒

`source_inventory.json`不包含Oracle正文；PR #14的脱敏修订已集成到PR #17候选树，原始ZIP/DOCX/Oracle SHA-256及受限派生文件Git Blob指纹已从公开版本撤下，只保留来源分类、路径、大小、迁移状态和refs审计信息。精确私有指纹仅保存在Judge私有仓库`manifest.judge.json`及受限本地证据。公开当前树的脱敏不清除旧提交历史；Stage A2仍须从私有manifest读取指纹清单，在本地扫描公开历史和审计文件旧版本，公开日志只记录命中数/文件路径，不输出指纹值。

## 6. 各PR最终处置建议

### PR #2｜全架构升级与P0/P1候选整改

**建议：不整体合并，拆包。**

- 保留：研究成果转化总设计、模块差距审查、P0详细规格、P1-A至P1-F候选规格、SingleSource候选合同、验证器和合成测试。
- 拆分建议：
  1. P0-A SingleSource/Owner/CR与只读数据库基线；
  2. P0-B M05 Receipt合同；
  3. P0-C M00事件目录、幂等和消费者；
  4. P0-D M17四角色隔离与Independent Judge；
  5. P1-A至P1-E规格与合成参考测试；
  6. P1-F个人健康上下文检索规格；
  7. SingleSource Schema/DDL和M04 runtime_candidate独立合同审查。
- 保持删除：DOCX、ZIP和5份派生缓存；不得从历史PR/缓存恢复。
- 风险：150文件、585提交、+59,989/-11,340；分支落后main 4个提交、compare为diverged、GitHub显示mergeable=false。
- 额外问题：PR描述记录的“当前HEAD”与GitHub API当前head SHA不一致，重新审查前刷新HEAD、CI和证据链接。
- 结论：保留为综合候选来源，不能作为一个PR整体合并。

### PR #3｜七大方向研究与V0.3台账

**建议：保留，独立收口。**

- 保留：七大方向国际研究对标、R7任务去重、M16 DOCX/Markdown差异裁决、V0.3逐表审计、Owner/RACI和审计脚本。
- PR #3当前为32个文件、91个提交；V0.3工作簿候选为43项任务、129条EV、79条用例映射、37条独立断言。
- 37 PASS / 1 NOT_RUN / 0 FAIL；唯一NOT_RUN是正式候选工作簿的WPS重算、另存、关闭后重读验证。WPS COM身份和只读打开已验证；原件模块开发包的WPS ListObjects.Count为0，诊断副本创建T_1_DIAG并保存成功，但尚未修复正式候选文件。Microsoft Excel不是本项目验收要求。
- 合并前完成P0历史refs清理、与PR #14/#9/#16索引冲突整合、V0.3桌面验证和Owner/CR审查。
- 结论：保留为研究与台账候选PR，不与PR #2合并成大包。

### PR #9｜全局架构总审查与GDEC-04

**建议：重点保留，合同变更拆出。**

- 保留：全局架构图、P0决议矩阵、GDEC-03边界提案、GDEC-04六项工程规格、JSON Schema、合成Fixture、PG16脚本和执行证据。
- 最新Run #145证据：59项静态合同测试PASS、40项合成参考测试PASS、16项既有M02/M01 PG16断言PASS、40项GDEC-04候选PG16断言PASS。
- 216字段映射中145项有物理列映射，71项仍是明确CR/Owner缺口；FACT03仍RESERVED。
- 76项端到端矩阵仍全部NOT_RUN；真实M02-R/M10应用接口、生产事件注册、Publisher/Inbox/DLQ全链路、Independent Judge、专业审核和生产韧性测试未执行。
- Owner/CR未批准，Release仍HOLD。
- `core_contracts.sql`从PR #9拆出独立审查；核对M02事实表约束与M00 Outbox边界。
- 结论：GDEC-04是当前最值得保留的工程规格交付，但不能据此放行产品编码或生产。

### PR #14｜Judge历史引用审查与P0 Runbook

**建议：保留为P0治理交付。**

- 保留：Judge隔离Runbook、GitHub Support申请模板、source_inventory、M17验证状态、README/索引/P0警告。
- Runbook作为P0操作依据；Support模板只能在历史改写完成并取得changed-refs等证据后使用。
- source_inventory做敏感元数据最小化审查。
- 结论：P0文档交付可保留，P0问题本身仍未关闭。

### PR #15｜项目首页导航（已关闭，未合并）

**处置：已由PR #14吸收导航价值后关闭。**

- 唯一文件为`README.md`；PR #15关闭但不删除分支或历史。
- 根README已保留其“从这里开始/按任务找文件”导航，并以PR #14的P0状态为安全基准。

### PR #16｜M03/M04长期记忆与自主运行

**建议：独立保留，已堆叠在PR #17上。**

- 保留M03/M04统一架构规格和新增开发任务/Owner/CR/11号台账V0.4映射；PR #16已堆叠在PR #17分支上，当前PR差异仅3个文件。
- 与PR #9的GDEC-03做字段、Owner、MemoryView、Profile Projection、DecisionContext、Checkpoint和事件边界交叉映射。
- PR #16不是替代PR #9的GDEC-03；PR #9定义架构权属提案，PR #16提供M03/M04详细工程规格。
- PR #16映射已修正：保留P06-05的EV-127—129，四项M03/M04增量使用EV-130—141；V0.4目标47任务/141 EV。当前不生成新XLSX，须用户明确授权后才制作唯一V0.4。
- 维持PROPOSED_NOT_APPROVED / NOT_FOR_CODEX / NO_DDL / NO_PRODUCTION_EVENT。

### PR #17｜SingleSource唯一契约目录物理归位

**建议：作为PR #16等后续变更的目录前置，继续独立审查；PR #14安全修订已集成。**

- 26个SingleSource文件从04工作区物理移动到仓库根目录`00_权威合同_SingleSource/`，旧目录在PR #17候选树已清空。
- 25/26个Git Blob保持原样；唯一变化为README运行路径/链接说明。
- 修复工作区Python引用、测试脚本、M02 psql `\\ir`入口、模块README和索引。
- 静态CI通过：根目录唯一性、旧路径回归、Python语法、DDL包装目标和指定相对链接检查。
- 该CI不等于PG16、M17、产品E2E或生产审批；PR #17仍Draft，P0历史清理完成前不合并。

## 7. 已关闭PR的历史处置

| PR | 标题 | 状态 | 合并时间 | 处置 |
|---|---|---|---|---|
| #1 | A02动态领域能力、共享循证与M05 MCP接入 | 已合并 | 2026-11-03 | 已合并，但source_inventory仍列出旧PR ref，纳入P0历史清理。 |
| #7 | 全库整理与导航索引更新 | 已合并 | 2026-11-04 | 已合并，但source_inventory仍列出旧PR ref，纳入P0历史清理。 |
| #8 | 全局架构总图与20个逻辑实现单元完整性审查 | 已关闭、未合并 | — | 4个变更路径全部包含在PR #9；作为历史PR归档，不重开。 |
| #10 | 第二轮仓库治理：补齐版本入口与Judge隔离风险 | 已合并 | 2026-11-04 | 已合并，但source_inventory仍列出旧PR ref，纳入P0历史清理。 |
| #14 | Judge历史引用审查与P0 Runbook | 已并入PR #17分支（GitHub merged=true；未进入main） | 2026-11-05 | 11个安全治理文件已进入PR #17组合树；PR #14分支历史仍须纳入全refs/历史清理审查。 |
| #15 | 项目首页导航简化 | 已关闭、未合并 | — | 导航价值已吸收到PR #14根README；保留原分支和历史，不再重开。 |

## 8. 推荐执行顺序

1. **先完成P0 #11**：用当前21分支/18 PR refs新快照执行Stage A2（7条受限路径+17个归档分块），复核650个非受限成员保全；Owner批准后才做远端推送，再处理GitHub Support、ACL、旧clone/缓存和真实身份DENY/ALLOW。
2. **同步PR #14安全治理文档**：按最新快照核对21/21分支tip、17个PR refs（其中6个仍有受限路径）、公开审计文件当前树与历史版本的私有指纹；P0仍HOLD。
3. **收口PR #9**：GDEC-04文件保持一个候选交付包；将core_contracts.sql独立审查；补充71个Owner/CR物理映射缺口计划。
4. **收口PR #16**：完成M03/M04与GDEC-03、M00/M02/M08/M11/M17的唯一Owner和任务映射。
5. **收口PR #3**：研究文件、V0.3工作簿、M16权威源裁决和审计脚本作为独立交付。
6. **拆分PR #2**：不整体合并，按P0/P1/SingleSource/运行时参考资产拆成小PR。
7. **PR #14已集成至PR #17分支，PR #15已退役**；PR #17现为114文件/117提交。继续执行Stage A2和Owner/CR审查，P0未解除前不得合入main。
8. **统一Issue #4/#5/#6/#12**：依赖和状态同步，Owner/专业审核缺失的项目保持HOLD。

## 9. 合并前统一检查清单

- [ ] P0历史/refs清理和身份权限验收有可复核证据。
- [ ] PR目标分支已同步到当前main，重新执行CI。
- [ ] 每个路径只有一个权威版本，重复文件已合并。
- [ ] 每个Schema/DDL变更有模块Owner、CR/ADR和回滚策略。
- [ ] 所有PASS标明测试层级、commit SHA、数据库版本和合成数据范围。
- [ ] NOT_RUN、BLOCKED、NOT_APPROVED、HOLD没有被改写成PASS。
- [ ] M17正式Registry只有经Owner批准的场景；Independent Judge与业务Agent物理/身份隔离。
- [ ] 医学安全、营养、药学、循证和隐私审查由合格人员完成，不以AI自审替代。
- [ ] 不使用真实用户/真实患者试验；继续使用合成虚拟用户、隔离PG16和独立Judge。
- [ ] 用户确认后再执行合并、关闭、重定向或删除操作。

## 10. 审查边界

本清单基于GitHub PR/Issue元数据、文件路径、分支比较和选定关键文件/测试证据形成。它不是对全部230条变更的逐行代码安全审计，也不替代模块Owner、CR、医学专业人员或安全负责人的正式批准。若后续文件内容与路径级推断不一致，应以文件内容审查为准并更新版本。

## 11. PR逐文件处置矩阵

> **2026-11-05更新：** 下方PR #2/#9中的`04_方案编写工作区/.../00_统一代码契约_SingleSource/`是其分支上的历史源路径；在抽取任何有效合同增量时，目标路径必须改为仓库根目录`00_权威合同_SingleSource/`。不得将旧目录重新引入。

| 决策码 | 含义 |
|---|---|
| P0-保持删除 | 不恢复受限文件；必须完成Git历史和PR refs清理 |
| NAV-* | 合并到唯一README/导航/索引，不允许多个PR分别维护 |
| SPLIT-* / HOLD-* | 拆出合同/DDL独立审查，Owner/CR前不合并或执行 |
| KEEP-* | 保留为候选规格/研究/测试资产，状态不可自动升级 |
| SEC-* | 保留前做最小化与敏感元数据审查 |

### PR #2｜功能医学健康管理Agent全架构升级与P0/P1候选整改

| PR | 文件路径 | 处置建议 | 处置理由/后续动作 |
|---|---|---|---|
| #2 | `.github/workflows/p0-synthetic-pg16.yml` | KEEP-CI候选 | 保留自动化检查；标清静态/合成/隔离PG16范围，不得冒充产品端到端或生产放行。 |
| #2 | `.github/workflows/p0d-role-isolation.yml` | KEEP-CI候选 | 保留自动化检查；标清静态/合成/隔离PG16范围，不得冒充产品端到端或生产放行。 |
| #2 | `.github/workflows/p1-runtime-candidate.yml` | KEEP-CI候选 | 保留自动化检查；标清静态/合成/隔离PG16范围，不得冒充产品端到端或生产放行。 |
| #2 | `.github/workflows/singlesource-crosswalk-validator.yml` | KEEP-CI候选 | 保留自动化检查；标清静态/合成/隔离PG16范围，不得冒充产品端到端或生产放行。 |
| #2 | `00_先看这里.md` | NAV-唯一入口 | 合并PR #2/#3/#14导航；PR #14最新Judge警告作为安全状态基准。 |
| #2 | `03_模块方案/M00_工程底座/DEV05_异步任务/M00-DEV05与M04-CR-06跨边界持久化裁决补充规格_V1.0.md` | KEEP-模块补充 | 保留在模块目录；与SingleSource和Owner/CR状态交叉引用，不自动变成正式规则。 |
| #2 | `03_模块方案/M01_身份与授权/AUTH03_同意策略与授权/M01-AUTH03-Consent兼容CR前置HOLD裁决补充_V1.0.md` | KEEP-模块补充 | 保留在模块目录；与SingleSource和Owner/CR状态交叉引用，不自动变成正式规则。 |
| #2 | `03_模块方案/M04_动态决策与领域能力/04_A02动态领域能力与共享循证能力架构补充规格_V0.2.md` | KEEP-模块补充 | 保留在模块目录；与SingleSource和Owner/CR状态交叉引用，不自动变成正式规则。 |
| #2 | `00_权威合同_SingleSource/M16-RETRIEVAL-ADR-01_唯一检索扩展入口裁决提案_V1.0.md` | KEEP-候选合同 | 该路径是PR #17归位后的目标路径；PR #2分支仍使用旧路径，抽取时必须迁移，不得恢复旧目录。 |
| #2 | `00_权威合同_SingleSource/README_契约使用与隔离运行.md` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/consent_compatibility_decision.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/contract_manifest.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/core_contracts.sql` | SPLIT-合同变更 | 从文档PR拆出独立合同审查；核对M02事实约束与M00 Outbox边界，取得Owner/CR后才可合并。 |
| #2 | `00_权威合同_SingleSource/cr032_object_ownership_decision.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/cr033_reconciliation.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/domain_capability_composition_decision.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/domain_capability_contract.schema.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/identity_field_crosswalk.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/m00_dev05_worker_decision.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/m00_dev05_worker_extensions.sql` | HOLD-候选DDL | 保留候选SQL但不执行；拆出审查，取得Owner/CR和既有库只读基线。 |
| #2 | `00_权威合同_SingleSource/m04_cr06_decision.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/m04_runtime_extensions.sql` | HOLD-候选DDL | 保留候选SQL但不执行；拆出审查，取得Owner/CR和既有库只读基线。 |
| #2 | `00_权威合同_SingleSource/m16_legacy_object_lifecycle_decision.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/m16_retrieval_owner_decision.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/ownership_registry.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/p0a_change_impact_map.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/p0a_global_contract_crosswalk.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/partition_ownership_inheritance.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/projection_writer_decision.json` | KEEP-候选合同 | 保留JSON Schema/决议/权属映射；统一SingleSource版本和状态，待Owner/CR批准。 |
| #2 | `00_权威合同_SingleSource/retrieval_extensions.sql` | HOLD-候选DDL | 保留候选SQL但不执行；拆出审查，取得Owner/CR和既有库只读基线。 |
| #2 | `00_权威合同_SingleSource/runtime_candidate/README.md` | KEEP-参考运行时 | 保留隔离参考实现与Mock测试；不是正式产品代码，Owner Port/CR批准前不得接生产。 |
| #2 | `00_权威合同_SingleSource/runtime_candidate/__init__.py` | KEEP-参考运行时 | 保留隔离参考实现与Mock测试；不是正式产品代码，Owner Port/CR批准前不得接生产。 |
| #2 | `00_权威合同_SingleSource/runtime_candidate/m04_dependency_manager.py` | KEEP-参考运行时 | 保留隔离参考实现与Mock测试；不是正式产品代码，Owner Port/CR批准前不得接生产。 |
| #2 | `00_权威合同_SingleSource/runtime_candidate/owner_port_bindings.candidate.json` | KEEP-参考运行时 | 保留隔离参考实现与Mock测试；不是正式产品代码，Owner Port/CR批准前不得接生产。 |
| #2 | `00_权威合同_SingleSource/runtime_candidate/owner_ports.py` | KEEP-参考运行时 | 保留隔离参考实现与Mock测试；不是正式产品代码，Owner Port/CR批准前不得接生产。 |
| #2 | `00_权威合同_SingleSource/runtime_candidate/postgres_m04.py` | KEEP-参考运行时 | 保留隔离参考实现与Mock测试；不是正式产品代码，Owner Port/CR批准前不得接生产。 |
| #2 | `00_权威合同_SingleSource/runtime_candidate/tests/test_runtime_candidate.py` | KEEP-参考运行时 | 保留隔离参考实现与Mock测试；不是正式产品代码，Owner Port/CR批准前不得接生产。 |
| #2 | `00_权威合同_SingleSource/validate_contract_crosswalk.py` | KEEP-合同验证 | 保留静态验证器和测试；绑定当前合同版本并持续回归。 |
| #2 | `00_权威合同_SingleSource/validate_p0a_global_crosswalk_inventory.py` | KEEP-合同验证 | 保留静态验证器和测试；绑定当前合同版本并持续回归。 |
| #2 | `00_权威合同_SingleSource/validate_p0a_python_schema_alignment.py` | KEEP-合同验证 | 保留静态验证器和测试；绑定当前合同版本并持续回归。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.2候选版.md` | KEEP-候选文件 | 保留候选版本；在主入口标注状态、Owner、CR、证据与依赖后再决定合并。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/05_M16受控循证知识库与六大功能医学通路图谱工程规格_V1.0候选版.md` | KEEP-候选文件 | 保留候选版本；在主入口标注状态、Owner、CR、证据与依赖后再决定合并。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/08_M11正式健康计划版本与M17专业审核双侧闭环工程规格_V1.0候选版.md` | KEEP-候选文件 | 保留候选版本；在主入口标注状态、Owner、CR、证据与依赖后再决定合并。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/eval_design_registry.json` | HOLD-M17 Registry | 不得把候选场景自动写成正式注册；须由M17 Owner批准新Registry版本。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/p1ae_candidate_validator.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/p1b_dependency_invalidation_reference.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/p1c_capability_router_reference.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/p1d_90day_synthetic_simulation.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/p1e_analysis_reference.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/p1f_contract_validator.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/p1f_mock_runtime.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_contract_crosswalk.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p0_bcd_eval_crosswalk.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p0a_python_schema_alignment.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p1ae_candidate_validation.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p1b_dependency_invalidation_reference.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p1c_capability_router_reference.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p1d_90day_synthetic_simulation.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p1e_analysis_reference.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p1f_contract_validation.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_p1f_mock_runtime.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/tests/test_release_gate_static.py` | KEEP-测试合同 | 保留候选测试合同与证据；区分Reference PASS和真实应用E2E NOT_RUN。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/01_功能医学健康管理Agent_研究成果转化与全架构升级总设计_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/02_现有架构逐模块深度审查与差距裁决_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/03_V1.0总设计未完成事项总台账_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/04_Nature个人健康Agent研究成果与功能医学Agent架构差距补充审查_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/05_个人健康RAG与Patient-Context Retrieval架构深度研究及现有方案差距裁决_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/06_P1-F_个人健康上下文检索工程规格与合成验收_V0.1候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/12_七项收口工作最终执行回执_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/13_功能医学医学安全与循证专业审查包_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/14_M16真实检索扩展PG16验收矩阵_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/15_开发先行阶段与AI三角色协作工作规程_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/16_首轮开发基线与跨PR分支一致性审查_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/00_P0执行总控与跨项依赖关系_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/01_P0-A_SingleSource与Owner契约一致性审查规格_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/02_P0-B_M05工具执行回执与M04调用账本闭环规格_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/03_P0-C_跨模块依赖失效与安全挂起联动规格_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/04_P0-D_M17统一合成场景映射与独立验收规格_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/05_P0-A_main分支深度审查与差距裁决报告_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/06_P0-A逐项决议与文件修改清单_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/07_P0-A01至A09技术裁决总表与文件修改记录_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/08_P0-A全量Owner与CR签核包_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/09_P0-A数据库验收与既有库只读基线运行手册_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/10_P0-A未完成CR与ADR草案包_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/11_P0-A全量整改批次最终交付回执_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/12_P0-B_P0-C到M17独立断言完整映射表_V1.0候选版.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/13_P0-B_C_D全量Owner与CR签核及放行包_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/14_P0-B_M05Receipt候选Schema与待决字段说明_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/15_P0-C业务事件候选目录与CR拆分表_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/16_P0A24_Python与JSONSchema字段对齐审计报告_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/17_P0-D_SyntheticActivationAdapter合成激活适配器设计与测试契约_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/18_P0-D四角色物理隔离与医学Oracle安全设计_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/19_P0-D_Judge只读RLS与不可变结果存储设计_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/20_P0-B_C_D与PG16执行补齐批次记录_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/21_P0-B_M05Receipt正式合同决议提案与Owner签核表_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/22_P0-C_15业务事件Owner与消费者签核总表_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/23_七项收口执行报告与开发准入清单_V1.0.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0_pg16_evidence_export.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0_release_gate_synthetic_harness.sql` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0a_legacy_consent_readonly_baseline.sql` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0a_owner_cr_signoff_register.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0b_m05_receipt_owner_signoff_register.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0b_m05_tool_execution_receipt.schema.candidate.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0b_m05_tool_reconciliation_receipt.schema.candidate.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0c_business_event_candidates.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0c_event_owner_consumer_signoff_register.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_four_role_isolation.contract.candidate.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_independent_judge.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_isolation_evidence_export.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_judge_rls_result_store.contract.candidate.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_network_probe.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_role_isolation.compose.yml` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_synthetic_activation_adapter.contract.candidate.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_synthetic_activation_adapter.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_verify_container_mounts.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p0d_virtual_user_simulation.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p1f_combined_reference_coverage.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/p1f_pg16_reference_evidence.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/pg16_synthetic_harness.sql` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/release_readiness_gate.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/test_p0_release_gate_pg16.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/test_p0c_candidate_event_runtime.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/test_p0d_synthetic_activation_adapter.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/test_p0d_virtual_user_simulation.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/test_p1f_pg16_acceptance.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/test_pg16_synthetic_acceptance.py` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/00_P1-F_现有Owner与ReadPort只读盘点及冲突裁决_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/01_P1-F_跨模块接口与字段交叉映射_V0.1.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/02_P1-F_合成场景注册候选_V0.1.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/03_P1-F_M17正式评测注册提案与23条断言交叉映射_V1.0.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/03_P1-F_Owner决议与CR提交包_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/04_P1-F_执行计划与PG16验收任务书_V0.1.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/00_P1-A至P1-E增量能力与长期评测总控_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/01_P1-A_Action覆盖与NextBestAction净收益验证规格_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/02_P1-B_竞争假设依赖失效与计划重审规格_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/03_P1-C_A02动态领域协作消融与停止规格_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/04_P1-D_90天长期任务合成仿真与架构消融规格_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/05_P1-E_通用个人健康数据分析能力覆盖规格_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/06_P1-AE_Owner决议与CR边界清单_V1.0候选版.md` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/07_P1_AE_场景与断言注册候选_V1.0.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/08_P1-A_Action覆盖映射候选_V1.0.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/09_P1-D_90天扩展事件Fixture_V1.0.json` | KEEP-分包候选 | 保留有效P0/P1规格，但按P0-A/B/C/D、P1-A/E/F和M17测试分包，不把150文件综合PR整体合并。 |
| #2 | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #2 | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #2 | `99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #2 | `99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #2 | `README.md` | NAV-唯一入口 | 整合到一个根README；采用PR #14最新P0状态并吸收PR #15导航优化。 |

### PR #3｜七大方向国际研究对标与架构升级补充规格 V1.0

| PR | 文件路径 | 处置建议 | 处置理由/后续动作 |
|---|---|---|---|
| #3 | `.github/workflows/v03-workbook-audit.yml` | KEEP-CI候选 | 保留自动化检查；标清静态/合成/隔离PG16范围，不得冒充产品端到端或生产放行。 |
| #3 | `00_先看这里.md` | NAV-唯一入口 | 合并PR #2/#3/#14导航；PR #14最新Judge警告作为安全状态基准。 |
| #3 | `00_文件管理/01_文件索引.md` | NAV-索引整合 | 合并相关PR的索引修改，只维护一个模块索引/全量索引权威版本。 |
| #3 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/13_A02_M05新增开发任务与11号台账V0.3映射_V0.1.md` | KEEP-候选文件 | 保留候选版本；在主入口标注状态、Owner、CR、证据与依赖后再决定合并。 |
| #3 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/README_本轮修改清单与阅读顺序.md` | NAV-工作区入口 | 合并PR #3研究台账与PR #16 M03/M04入口，保持一个工作区阅读入口。 |
| #3 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #3 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #3 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/01_七大方向国际研究对标与架构升级补充规格_V1.0候选版.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/02_R7候选任务去重审查与开发台账纳入建议_V0.1.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/03_M16原始DOCX与Markdown候选规格一致性审查及P06-05_Benchmark增补_V0.1.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/04_R7候选任务去重审查与开发台账纳入建议_V0.2.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/05_11号V0.3工作簿逐表核验报告_V0.1.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/06_M16权威规格裁决单与Owner_CR签核清单_V0.1.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/07_11号V0.3开发台账逐项核验与修订清单_V0.1.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/08_V0.3唯一Owner候选RACI映射与签核表_V0.1.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/09_V0.3逐行机器可读导出与一致性校验规格_V0.1.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/10_V0.3最终工程准入审查报告_V1.0.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/11_Codex开发包路线图与验收台账_V0.3候选版.xlsx` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/11_Codex开发包路线图与验收台账_V0.3候选版.xlsx.audit-report.md` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/11_Codex开发包路线图与验收台账_V0.3候选版.xlsx.inspect.json` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/11_Codex开发包路线图与验收台账_V0.3候选版.xlsx.inspect.ndjson` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/11_Codex开发包路线图与验收台账_V0.3候选版.xlsx.inspect.sha256` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `04_方案编写工作区/20261104_七大方向国际研究对标/11_Codex开发包路线图与验收台账_V0.3候选版.xlsx.sha256` | KEEP-研究候选 | 保留研究、R7去重、M16裁决与V0.3审查材料；候选状态不等于正式开发基线。 |
| #3 | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #3 | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #3 | `99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #3 | `99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #3 | `scripts/audit_v03_workbook.py` | KEEP-台账候选 | 保留工作簿和审计脚本/侧车；WPS正式候选工作簿roundtrip仍NOT_RUN；WPS身份/诊断副本已验证，T_1兼容性差异待修复。 |
| #3 | `scripts/materialize_v03_raci_columns.py` | KEEP-台账候选 | 保留工作簿和审计脚本/侧车；WPS正式候选工作簿roundtrip仍NOT_RUN；WPS身份/诊断副本已验证，T_1兼容性差异待修复。 |
| #3 | `scripts/verify_v03_excel_desktop.ps1` | KEEP-台账候选 | 保留工作簿和审计脚本/侧车；WPS正式候选工作簿roundtrip仍NOT_RUN；WPS身份/诊断副本已验证，T_1兼容性差异待修复。 |

### PR #9｜全局架构总审查与P0决议执行矩阵

| PR | 文件路径 | 处置建议 | 处置理由/后续动作 |
|---|---|---|---|
| #9 | `.github/workflows/gdec04-static-contracts.yml` | KEEP-CI候选 | 保留自动化检查；标清静态/合成/隔离PG16范围，不得冒充产品端到端或生产放行。 |
| #9 | `00_文件管理/01_文件索引.md` | NAV-索引整合 | 合并相关PR的索引修改，只维护一个模块索引/全量索引权威版本。 |
| #9 | `00_权威合同_SingleSource/core_contracts.sql` | SPLIT-合同变更 | 从文档PR拆出独立合同审查；核对M02事实约束与M00 Outbox边界，取得Owner/CR后才可合并。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/01_功能医学健康管理Agent_全局架构总图_20个逻辑实现单元职责矩阵与完整性差距总审查_V1.0候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/02_P0架构决议逐项处理方案与CR执行矩阵_V1.0候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/03_M03长期记忆与个人状态投影双子域边界及CR-032修订提案_V0.1候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/04_GDEC-04_M02-R_M10_HFG_M02统一健康事实写入链与缺口规格_V0.1候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/00_README_GDEC04工程规格与验收包导航.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/01_M02-R_报告接收与抽取子系统完整工程规格_V1.0候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/02_M10_日常健康记录与设备数据采集完整工程规格_V1.0候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/03_HFG_统一写入提案决定回执与对账合同_V1.0候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/04_M02_FACT01-05对象字段与读写权威映射矩阵_V1.0候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/05_M00_DEV04_GDEC04业务事件幂等与对账集成补充规格_V1.0候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/06_GDEC04_端到端验收与PG16独立测试实施规格_V1.0候选版.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/batch-receipt.schema.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/daily-record.schema.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/decision-receipt.schema.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/extracted-field.schema.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/gdec04-event-map.candidate.yaml` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/health-fact-write-proposal.schema.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/proposal-batch.schema.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/reconciliation-receipt.schema.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/contracts/report-artifact.schema.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/run_gdec04_pg16_acceptance.ps1` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/40_synthetic_acceptance_matrix.csv` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/execution-results/latest_successful_run.yaml` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/fact01_05_field_crosswalk.csv` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/fact01_05_physical_mapping_gaps.csv` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/gdec04_acceptance_matrix.csv` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/gdec04_candidate_schema.sql` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/gdec04_synthetic_fixtures.json` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/pg16_gdec04_regression.sql` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/test-manifest.yaml` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/test_gdec04_40_synthetic.py` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests/test_gdec04_contracts.py` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `04_方案编写工作区/20261104_全局架构总审查/README_阅读顺序.md` | KEEP-GDEC候选 | 保留为全局架构/GDEC-04候选交付；不代表Owner/CR批准或产品E2E完成。 |
| #9 | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |
| #9 | `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip` | P0-保持删除 | 受限原件/派生缓存；不得恢复。当前树删除不等于历史清理，必须纳入P0全refs历史改写。 |

### PR #14｜Judge历史引用审查与P0 Runbook（已集成至PR #17分支）

**状态：** PR #14的11个文件已进入PR #17分支；GitHub显示PR #14 `merged=true`，但这只表示合入PR #17候选分支，**不表示进入main**。PR #14临时修订提交已整理，PR #14与PR #17当前head相同。

| PR | 文件路径 | 处置建议 | 处置理由/后续动作 |
|---|---|---|---|
| #14 | `00_先看这里.md` | NAV-唯一入口 | 合并PR #2/#3/#14导航；保留当前P0安全警告与候选状态边界。 |
| #14 | `00_文件管理/03_全量文件索引.md` | NAV-索引整合 | 记录PR #17目录归位与PR #14治理文件；索引只描述当前候选树，不代表main已更新。 |
| #14 | `00_文件管理/08_Judge真值隔离实施方案与迁移Runbook_20261104.md` | KEEP-P0主Runbook | 保留为P0操作依据；公开场景输入/私有Judge指纹分层明确，历史/PR refs清理与ACL验证仍未完成。 |
| #14 | `00_文件管理/09_GitHub_Support_Judge历史缓存清理申请模板_20261104.md` | KEEP-P0模板 | 仓库可见性已纠正为Public；只有历史改写、changed-refs及Owner批准证据齐全后才提交Support。 |
| #14 | `00_文件管理/10_GitHub_Issues与PullRequests逐项处置清单_V1.0_20261105.md` | KEEP-GOVERNANCE-MATRIX | 本文件同步PR真实文件数/提交数、唯一变更路径总量、P0状态和11个PR #14变更文件清单；后续每次PR变化须重新核对。 |
| #14 | `00_文件管理/11_Judge历史清理阶段A与A2复核记录_V1.0_20261105.md` | KEEP-P0-STAGE-A2 | 保留Stage A部分通过、17个归档分块残留、Stage A2未执行和私有指纹历史扫描要求；不授权远端推送。 |
| #14 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/controller_input/README_SCENARIO_CONTROLLER.md` | KEEP-PUBLIC-BOUNDARY | 明确10案例/300日输入公开可读、不是保密盲测集；Controller-only是运行时边界，业务Agent只接收当前日投影。 |
| #14 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/controller_input/manifest.agent.json` | KEEP-PUBLIC-MANIFEST | 仅保留公开`agent_visible.json`自身SHA-256；不得写入原始ZIP/DOCX/Oracle或私有派生文件指纹。 |
| #14 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/source_inventory.json` | SEC-METADATA-MINIMIZATION | 当前版本已撤下私有源SHA与受限派生Blob指纹；保留来源分类/路径/大小/refs状态，精确指纹只在私有manifest。 |
| #14 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_验证结果.json` | KEEP-STATUS-EVIDENCE | 私有源哈希/派生Blob指纹已撤下；保留21/21分支、17个PR refs、6个残留refs及真实NOT_RUN/HOLD状态。 |
| #14 | `README.md` | NAV-唯一入口 | 整合根README导航、公开场景输入边界、私有指纹规则和P0不得提前合并的警告。 |

**集成后当前树复核：** PR #17包含的11个PR #14安全修订文件，已知私有SHA-256/Git Blob指纹扫描为0命中；公开main仍有4个关键审计文件命中旧指纹。该检查仅覆盖当前文件树，不代表旧提交Blob已清除。


### PR #15｜项目首页导航简化（已关闭、未合并）

| PR | 文件路径 | 处置建议 | 处置理由/后续动作 |
|---|---|---|---|
| #15 | `README.md` | RETIRED-NAV | 有价值导航已吸收到PR #14根README；保留关闭PR及分支历史，不再合并。 |

### PR #16｜M03/M04长期记忆与自主运行统一整改（已堆叠在PR #17）

| PR | 文件路径 | 处置建议 | 处置理由/后续动作 |
|---|---|---|---|
| #16 | `04_方案编写工作区/20261102_架构优化升级与模块补齐/README_本轮修改清单与阅读顺序.md` | NAV-工作区入口 | 合并PR #3研究台账与PR #16 M03/M04入口，保持一个工作区阅读入口。 |
| #16 | `04_方案编写工作区/20261104_M03M04长期记忆与自主运行统一整改/01_M03长期记忆与M04自主运行统一架构整改规格_V1.0候选版.md` | KEEP-M03M04候选 | PR #16独立保留；与GDEC-03交叉映射，不重复定义Owner；PROPOSED_NOT_APPROVED/NOT_FOR_CODEX/NO_DDL。 |
| #16 | `04_方案编写工作区/20261104_M03M04长期记忆与自主运行统一整改/02_M03M04新增开发任务_Owner决议_CR与11号台账V0.4映射_V0.1.md` | KEEP-M03M04候选 | 保留47任务/141 EV候选映射；P06-05独占EV-127—129，PR #16四项使用EV-130—141；不生成新XLSX，PROPOSED_NOT_APPROVED/NOT_FOR_CODEX/NO_DDL。 |



### PR #17｜SingleSource物理归位与PR #14安全修订集成

**当前状态：** PR #17为Draft，较main ahead 117 / behind 0，共114个变更文件。已包含PR #14的11文件Judge安全修订；静态CI的两次运行均PASS。PR #14集成提交`09a9f2cc6128b666921dd9cbddba153e15f53c82`仍是PR #17当前历史的祖先；PR #17随后追加了状态同步提交。该集成没有修改main，也没有完成P0历史清理。

| PR | 文件路径 | 处置建议 | 处置理由/后续动作 |
|---|---|---|---|
| #17 | `00_权威合同_SingleSource/`（26个文件） | KEEP-唯一候选合同源 | 物理归位已通过静态CI；不修改Schema/DDL语义，不代表Owner/CR批准。 |
| #17 | `.github/workflows/singlesource-layout-check.yml` | KEEP-静态CI | 仅检查目录唯一性、路径、语法和链接；不冒充PG16/E2E/M17验收。 |

## 5.2 2026-11-05 Stage A与实时refs复核

本次新增[Judge历史清理Stage A/A2复核记录](11_Judge历史清理阶段A与A2复核记录_V1.0_20261105.md)。

- Stage A本地改写已执行：git-filter-repo 2.47.0处理967个提交，27个refs SHA变化；7条直接路径及已知Blob在本地改写镜像中零命中。
- Stage A未完成：第03卷8个、第05卷9个，共17个codex-import分块仍可达，包含7个受限成员；因此不能判定全历史清理PASS。
- 归档保全前置审查：657个成员中7个受限、650个非受限；650个非受限成员在Stage A main历史中有同路径SHA256副本（417个历史版本、233个main tip版本）。Stage A2必须在新快照重验。
- 2026-11-05实时扫描：21/21分支tip树级清洁；0个标签；17个PR refs中6个仍有受限路径。树级扫描不等于全历史扫描。
- Stage A快照已过期；Stage A2必须重新冻结和抓取21个分支、0个标签、17个PR refs。旧镜像不得直接推送。
