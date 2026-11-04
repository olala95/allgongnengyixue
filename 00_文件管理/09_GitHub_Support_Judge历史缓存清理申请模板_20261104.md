# GitHub Support｜Judge资料历史缓存与PR引用清理申请模板

> **使用时机：** 仅在Owner已完成本地 `git-filter-repo --sensitive-data-removal` 历史改写、推送所有可控分支/标签/refs，并取得 `changed-refs` 与 `First Changed Commit(s)` 结果后提交。现在先保存模板，不要把未完成的历史改写描述成已完成。

## 1. 申请信息

- Repository owner: `olala95`
- Repository: `allgongnengyixue`
- Repository URL: `https://github.com/olala95/allgongnengyixue`
- Visibility: Private
- Dataset: Synthetic virtual-user evaluation material for a health-management Agent; it is not real patient data/PHI and contains no credentials.
- Reason for request: The repository history contains a confidential evaluation Oracle and expected outcomes. Although current branch tips have been cleaned, old GitHub-managed pull-request references and cached views still expose the old files to repository collaborators. The goal is to prevent the business Agent and development identities from accessing hidden evaluation truth.

## 2. What has already been done

- Original ZIP, original DOCX, extracted Oracle and private manifest were migrated to the separate private Judge repository `olala95/allgongnengyixue-judge-private`.
- The migration was verified using original source SHA256, ZIP member/CRC checks, DOCX package validation and the 10-case/300-day structure checks.
- The engineering repository's current branch tips were scanned; at the 2026-11-04 audit, 14/14 branch tips did not contain the seven restricted paths.
- GitHub tags scan returned zero tags.
- This is not yet proof that the old Git objects have been purged.

## 3. GitHub refs observed before history rewrite

The following GitHub-managed refs still exposed restricted paths in their trees at the 2026-11-04 audit:

| Ref | PR | Observed restricted paths |
|---|---:|---:|
| `refs/pull/1/head` | 1 | 7/7 |
| `refs/pull/2/merge` | 2 | 7/7 |
| `refs/pull/3/merge` | 3 | 2/7 |
| `refs/pull/7/head` | 7 | 2/7 |
| `refs/pull/8/head` | 8 | 7/7 |
| `refs/pull/10/head` | 10 | 2/7 |

The refs above are a pre-rewrite snapshot. The definitive affected PR head list and count must be taken from `.git/filter-repo/changed-refs` after the rewrite; do not assume the six tree-visible refs are the final affected PR count.

## 4. Restricted Git paths

1. `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10人30天虚拟测试资料包_V0.1.zip`
2. `90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx`
3. `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_oracle_private.json.txt`
4. `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/archive_agent_visible.json.txt`
5. `04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_审阅缓存/source_read/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.source.txt`
6. `99_审阅缓存/review_work/text/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt`
7. `99_审阅缓存/重新提取/sources/90_来源资料包/Agent项目_当前工作资料包_20261031/05_虚拟用户测试资料/健康管理Agent_10个虚拟用户30天业务与架构推演_V0.1.docx.txt`

## 5. Fill in after local history rewrite

- `git-filter-repo` version: `[填入版本，需 >= 2.47]`
- `First Changed Commit(s)`: `[粘贴工具输出的提交SHA]`
- Affected PR head refs from `.git/filter-repo/changed-refs`: `[逐项粘贴]`
- Affected PR count: `[按 changed-refs 中 refs/pull/<n>/head 去重统计]`
- LFS orphaned objects: `[None / Yes; if Yes, attach the named file]`
- Force-push completed at (UTC): `[时间]`
- Post-push verification: `[7 paths absent from all branches/tags and all writable refs]`
- Fork scan: `[recheck repository fork count and any known clones/forks]`

## 6. Request to GitHub Support

After all writable refs have been rewritten and verified, please review whether this synthetic but confidential evaluation dataset qualifies for GitHub's sensitive-data removal assistance. If eligible, please:

1. Dereference or remove the affected GitHub-managed pull-request references identified by the post-rewrite `changed-refs` report.
2. Remove cached views that still expose the restricted file contents or old commits.
3. Run server-side garbage collection to expunge unreachable objects, if the repository is eligible and all other references have been removed.
4. Advise if any additional GitHub-managed references or cache locations remain accessible.

We understand that GitHub Support does not remove data it classifies as non-sensitive, and that support may decline this request because the dataset is synthetic and does not contain real patient data or credentials. Please advise what supported remediation is available if this request is not eligible.

**Do not attach or paste the Oracle JSON, hidden truth values, or DOCX contents to this support request.** Provide only repository metadata, paths, commit SHAs and the `git-filter-repo` output required by Support.

## 7. Official guidance

Follow GitHub's current instructions: [Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository). GitHub documents that history rewriting alone does not remove cached views or PR references, and that Support assistance is subject to its sensitive-data policy.
