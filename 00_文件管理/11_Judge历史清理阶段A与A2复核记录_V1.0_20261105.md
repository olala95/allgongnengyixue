# Judge真值隔离：Stage A / Stage A2复核记录 V1.0

> **历史审计记录（2026-11-05至11-06快照）：** 本文的refs数量、分支/PR路径扫描和历史对象结论是对应日期的快照，不代表2026-11-07 PR #34整合后的最新远端历史审计。Stage A2全历史对象扫描、650项成员保全和获批Stage B仍未关闭；当前准入状态以[15号主线合并准入进展](15_主线合并准入进展_20261107.md)及[16号分支/PR全量复核](16_分支PR全量复核与工程补充_20261107.md)为准。不得把本记录的树级扫描等同于全历史对象清理。

- 日期：2026-11-05
- 仓库：olala95/allgongnengyixue
- 状态：P0 OPEN / HOLD
- 本记录只描述本地历史改写预演和GitHub当前树扫描；不授权远端force-push，不代表历史对象已经从GitHub存储中回收。

## 0.1 2026-11-05 PR #14集成后的当前refs补记

- 本记录第4节的18个PR refs是PR #14合入PR #17之前的历史快照，不再代表当前ref总数。
- PR #14快进集成到PR #17分支后，GitHub不再提供`refs/pull/14/merge`；`refs/pull/14/head`仍指向脱敏集成提交。
- 最新`GET /git/matching-refs/pull`枚举为17个PR refs；21个分支、0个标签。17个ref的递归tree扫描均未截断。
- 当前6个仍显示受限路径的refs仍为：`refs/pull/1/head`、`refs/pull/2/merge`、`refs/pull/3/merge`、`refs/pull/7/head`、`refs/pull/8/head`、`refs/pull/10/head`；其余11个refs当前tree未发现7条受限路径。
- 这是最新tree级扫描，不是全历史对象扫描；Stage A2仍NOT_RUN，P0继续OPEN / HOLD。


## 0. 公开场景输入与私有指纹边界

- 2026-11-05记录时主工程仓库元数据为 **Public**；2026-11-06重新读取GitHub仓库元数据为 **Private**。可见性切换的精确时间尚未取得审计日志证据。`controller_input/agent_visible.json` 是独立合成场景输入：10个案例、300个日级节点，不含Oracle、隐藏真值或预期判分结果。
- `Scenario Controller only` 是运行时角色边界，不是GitHub ACL。该完整场景表公开可读，不能被当作保密留出测试集；业务Agent仍只能收到当前病例/当前日的最小`PatientTurn`投影。
- 原始混合ZIP、含隐藏真值的DOCX、Oracle及其派生文件属于Judge-private资产。原始源SHA-256、Oracle SHA-256、私有源Git Blob SHA和受限派生文件Blob指纹均属于受限完整性元数据，只保存在私有仓库`manifest.judge.json`及受限本地证据中。
- 公开工程仓库允许发布公开`agent_visible.json`自身的SHA-256；不得发布原始混合ZIP/DOCX/Oracle的SHA、受限派生Blob指纹或能直接关联私有资产的指纹。当前分支tip脱敏不代表旧Git历史中的指纹已清除。

## 1. 2026-11-04本地Stage A执行结果

用户提供的本地证据包括：阶段A复核记录.md、git-filter-repo-transcript.txt、changed-refs、stage-a-verification.json、import-archives-scan.json、refs-remote-before.tsv、refs-remote-after-stage-a.tsv、refs-remote-drift.tsv、refs-filtered.tsv。

- 使用git-filter-repo 2.47.0，启用--sensitive-data-removal；在两份独立镜像中操作，原始备份镜像未改写。
- 处理967个提交，27个引用的SHA发生变化；27个引用最新文件树比较通过。
- 已知7条受限路径在本地Stage A改写镜像的全引用历史/可达对象检查中均为零命中，7个已知Blob SHA不可达。
- 原始快照main：57900bd6883c0caadf1981cecc101187e69f9a8d。
- Stage A改写镜像main：3ad76a3f68bacde34fe6b04566e4d226287ce945。
- First Changed Commit(s)：原提交f3fb3066762e0f10c23156a35f352bfd3bad7d90；改写后2e5114fc5782bdd6ce9e46574aa02bcd7a6af3b4。
- 受影响PR head：#1、#2、#3、#7、#8、#9、#10、#13、#14。
- Git LFS未使用；该轮工具报告跳过LFS orphan检查。

## 2. Stage A未完成的关键残留：17个导入分块

Stage A直接路径检查通过，但导入归档的二进制分块仍然可达：

| 卷 | 分块路径 | 数量 | 其中包含已知受限成员 |
|---|---|---:|---:|
| 03 | JUDGE_PRIVATE_SOURCE_07 至 JUDGE_PRIVATE_SOURCE_08 | 8 | 6 |
| 05 | JUDGE_PRIVATE_SOURCE_09 至 JUDGE_PRIVATE_SOURCE_10 | 9 | 1 |
| 合计 | — | 17 | 7 |

这17个分块对象在原始镜像全部引用、已核对的远端main历史、Stage A镜像全部引用及其main历史中均可达。虽然7条受限路径和已知Blob已从Stage A普通Git文件历史中移除，但仍可通过这些归档分块重建，因此Stage A不能判定为历史清理PASS。

## 3. 非受限资料保全评估

阶段A2前置审查对第03卷和第05卷共657个归档成员进行了逐项核对：

- 7个已知受限成员：必须排除。
- 650个非受限成员：在Stage A镜像main历史中均有相同路径的普通Git文件副本，逐项SHA-256核对通过。
- 650个副本分布：417个需从main历史恢复的版本、233个在main tip已有副本。
- 该结论仅针对本次成员清单和已知受限内容分类；不代表对650个文件做了全面内容去敏审查。

Stage A2必须在新的实际引用快照上重新验证650个成员的路径、大小和SHA-256。若任一成员不匹配，立即停止，不得盲目删除分块或恢复未经批准的归档内容。完整成员清单和分块SHA清单保留在受限本地证据目录，不提交到普通工程仓库。

## 4. 2026-11-05 GitHub当前引用实时复核

本轮通过GitHub API重新枚举当前引用并逐个读取tree：

- 当前分支：21个；21/21个分支tip均未发现7条受限路径，也未发现第03/05卷17个分块路径。
- Git标签：0个。
- GitHub PR refs：18个；逐个tree检查无截断。
- 仍能在PR ref最新tree中读取受限路径的6个引用：

| PR ref | 受限路径数 |
|---|---:|
| refs/pull/1/head | 7/7 |
| refs/pull/2/merge | 7/7 |
| refs/pull/3/merge | 2/7 |
| refs/pull/7/head | 2/7 |
| refs/pull/8/head | 7/7 |
| refs/pull/10/head | 2/7 |

其余12个PR refs当前tree未发现上述7条受限路径。对全部18个PR refs的tree扫描也未发现第03/05卷17个分块路径；但tree扫描只验证最新文件树，不验证所有历史对象。旧Stage A镜像仍记录17个归档分块对象可达，当前远端历史对象是否仍可达必须由新Stage A2全历史扫描确认。

## 5. 旧Stage A快照已经过期，不得直接推送

Stage A开始时快照为14个分支、0个标签和13个PR refs。预演期间已发现以下远端引用变化：

- audit/20261104-global-architecture-v1-rebased
- refs/pull/9/head
- refs/pull/9/merge

此后仓库又新增/更新分支与PR refs；截至2026-11-05最新只读枚举为21个分支、0个标签和18个PR refs。PR #14/#16/#17堆叠及其更新的PR merge refs均在旧Stage A快照之后。旧Stage A改写镜像不包含这些新引用和新提交，禁止将旧Stage A镜像直接force-push到远端。

## 6. Stage A2必须完成的动作（仍未执行）

1. 在Owner批准的写入冻结窗口重新抓取所有refs，记录21个分支、0个标签、18个PR refs的最新SHA；若数量或SHA变化，按新快照重新审阅。
2. 从最新远端快照重新创建原始备份镜像和独立改写镜像；不得复用旧Stage A镜像作为推送源。
3. 使用路径清单同时过滤7条受限路径和上述17个codex-import分块路径。
4. 依据受限本地完整成员清单，逐项核验650个非受限成员仍有获准保留的相同路径副本，大小与SHA-256一致。
5. 在改写镜像所有refs中重新执行路径、已知Blob、17个分块对象和内容派生物扫描；输出changed-refs、First Changed Commit(s)、受影响PR head、ref树比较、归档保全结果和LFS检查。
6. 使用私有`manifest.judge.json`中的指纹清单，在所有公开历史对象和审计元数据文件版本中扫描私有SHA-256/Git Blob指纹；只输出命中数量、文件路径和脱敏结果，不把指纹值写入公开日志。对历史命中执行受控替换/清理并复扫。
7. Stage A2仍只在本地执行，不推送。任何残留、未知别名、保全不匹配或引用漂移均停止并重新审查。

## 7. Stage B远端操作门禁

Stage B必须由Owner对具体快照、changed-refs、First Changed Commit(s)、受影响PR、回滚包、旧clone处置、维护窗口和GitHub Support路径作出明确批准。只允许对批准的可控分支使用逐ref、带预期旧SHA的force-with-lease；不得使用未经核对的git push --mirror。GitHub管理的refs/pull/*不得作为普通分支推送；应按GitHub流程更新/重算可控PR后复扫，并对仍残留的已合并/已关闭PR refs申请Support处理。

## 8. 最终判定

- 当前分支最新树：PASS（21/21，仅树级检查）。
- 当前PR refs最新树：FAIL / HOLD（18个中6个仍有受限路径）。
- 本地Stage A：PARTIAL（7条直接路径清除，但17个归档分块仍可达）。
- Stage A2：NOT_RUN。
- 远端历史改写/force-push：NOT_RUN。
- GitHub PR refs/Support清理：NOT_RUN。
- ACL、Judge Runner ALLOW、Codex/业务Agent DENY、M17四角色隔离和独立PG16 Judge：NOT_RUN。

**P0继续OPEN / HOLD。不得因21/21分支tip树级清洁或Stage A直接路径检查通过而关闭P0。**


## 9. 2026-11-06 最新refs与可见性补充（替代此前“最新”快照）

本节为2026-11-06重新读取GitHub refs后的当前状态；本文件第1—8节中的21/18等数字保留为2026-11-05历史快照，不再作为当前refs数量。

- 仓库当前元数据：`Private`。此前记录为`Public`；具体可见性切换时间、历史公开起止时间尚未通过审计日志核实。
- 当前refs：24个分支、0个标签、19个GitHub PR refs。
- 24/24个分支tip递归Tree均未发现已知7类受限Judge路径；19个PR refs递归Tree均未截断。
- 仍含受限路径的PR refs为6个：`refs/pull/1/head`、`refs/pull/10/head`、`refs/pull/2/merge`、`refs/pull/3/merge`、`refs/pull/7/head`、`refs/pull/8/head`。其余13个PR refs当前Tree未发现上述路径。
- PR #17 head和merge preview当前Tree均未发现上述受限路径；PR #17当前仍为Draft / OPEN / not merged。
- 本次扫描仅验证各refs当前tip Tree，不验证历史commit、可达/不可达Git对象、归档分块、LFS、缓存、fork或GitHub内部保留对象。
- Stage A2仍为`NOT_RUN`；Stage B远端历史改写仍为`OWNER_APPROVAL_REQUIRED`。不得force-push，不得把PR refs当作普通分支推送。
- 当前仓库Private不消除此前可能发生的公开暴露，也不替代GitHub Support缓存处理、旧clone处置和真实ACL验证。

**结论不变：P0 OPEN / HOLD。** 以上refs Tree扫描不能关闭Issue #11，也不能作为历史清理PASS。
