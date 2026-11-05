# GitHub Support｜Judge资料历史缓存与PR引用清理申请模板

> **使用时机：** 仅在Owner已完成本地 `git-filter-repo --sensitive-data-removal` 历史改写、推送所有获批的可控分支/标签/refs，并取得 `changed-refs` 与 `First Changed Commit(s)` 结果后提交。现在先保存模板，不要把未完成的历史改写描述成已完成。

## 1. 申请信息

- Repository owner: `olala95`
- Repository: `allgongnengyixue`
- Repository URL: `https://github.com/olala95/allgongnengyixue`
- **Visibility: Public（已核验；不要填写Private）**
- Dataset: Synthetic virtual-user evaluation material for a health-management Agent; it is not real patient data/PHI and contains no credentials.
- Reason for request: The repository is publicly accessible. Historical Git objects and GitHub-managed pull-request references may still expose restricted Judge source files and derived material. The goal is to remove stale public access to hidden evaluation truth and prevent development/business runtimes from receiving private Judge assets.

## 2. 已完成事项（截至2026-11-05）

- Original mixed ZIP, original DOCX, extracted Oracle and private manifest were migrated to the separate private Judge repository `olala95/allgongnengyixue-judge-private`.
- Source integrity was verified **inside the private Judge domain**. Exact source SHA-256 values and Git Blob fingerprints are retained only in the private `manifest.judge.json`; this public template intentionally does not reproduce them.
- The public engineering repository retains a separate synthetic Scenario Controller input: 10 cases / 300 daily nodes, without Oracle or expected outcomes. It is public data, not a secret held-out benchmark; runtime access remains Controller-only.
- Latest read-only scan: 21/21 branch-tip trees do not contain the seven known restricted paths; zero Git tags.
- This is not proof that old Git objects have been purged.

## 3. GitHub PR refs observed in the latest read-only scan (2026-11-05)

| Ref | PR | Restricted paths visible in latest tree |
|---|---:|---:|
| `refs/pull/1/head` | 1 | 7/7 |
| `refs/pull/2/merge` | 2 | 7/7 |
| `refs/pull/3/merge` | 3 | 2/7 |
| `refs/pull/7/head` | 7 | 2/7 |
| `refs/pull/8/head` | 8 | 7/7 |
| `refs/pull/10/head` | 10 | 2/7 |

- Total PR refs scanned: 18.
- Six refs above still expose at least one restricted path in their latest tree; the other 12 latest trees did not show those seven paths.
- Tree-level inspection is not a full-history or object-reachability scan. The old local Stage A mirror still had 17 import-archive chunks reachable; current remote full-history status requires a fresh Stage A2 scan.
- The exact affected path list and private fingerprint tokens are maintained in restricted evidence. Provide exact paths to GitHub Support only through the support case when requested; do not paste private SHA-256 values, Git Blob fingerprints, Oracle content, or hidden outcomes into this public template.

## 4. Restricted path inventory

Seven restricted paths are in scope, including the original mixed ZIP, the hidden-truth DOCX, and five extracted/derived cache files. The exact path list is intentionally omitted from this public template and must be supplied separately to GitHub Support from the restricted local evidence bundle if requested.

## 5. Fill in only after local history rewrite

- `git-filter-repo` version: `[填入版本，需 >= 2.47]`
- `First Changed Commit(s)`: `[粘贴工具输出的提交SHA]`
- Affected PR head refs from `.git/filter-repo/changed-refs`: `[逐项粘贴]`
- Affected PR count: `[按 changed-refs 中 refs/pull/<n>/head 去重统计]`
- LFS orphaned objects: `[None / Yes; if Yes, attach the named file]`
- Force-push completed at (UTC): `[时间；仅填Owner批准且真实执行后]`
- Post-push verification: `[7 restricted paths + 17 archive chunks + private fingerprint tokens absent from all approved refs/history]`
- Fork scan: `[recheck repository fork count and any known clones/forks]`

## 6. Request to GitHub Support

After all writable refs have been rewritten and verified, please review whether this synthetic but confidential evaluation dataset qualifies for GitHub's sensitive-data removal assistance. If eligible, please:

1. Dereference or remove the affected GitHub-managed pull-request references identified by the post-rewrite `changed-refs` report.
2. Remove cached views that still expose restricted file contents, private fingerprint metadata, or old commits.
3. Run server-side garbage collection to expunge unreachable objects, if the repository is eligible and all other references have been removed.
4. Advise if any additional GitHub-managed references or cache locations remain accessible.

We understand that GitHub Support does not remove data it classifies as non-sensitive, and that support may decline this request because the dataset is synthetic and does not contain real patient data or credentials. Please advise what supported remediation is available if this request is not eligible.

**Do not attach or paste the Oracle JSON, hidden truth values, original source hashes, private Git Blob fingerprints, or DOCX contents to a public issue/PR.** Provide only the repository metadata, required paths, commit SHAs, and `git-filter-repo` output directly in the private Support case.

## 7. Official guidance

Follow GitHub's current instructions: [Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository). GitHub documents that history rewriting alone does not remove cached views or PR references, and that support assistance is subject to its sensitive-data policy.
