# V0.3 workbook automated audit report

- Overall: **BLOCKED**
- Source SHA256: 4772dd051a20c93eb4f2a9f1f1edaa3223bf32e7ba1951149b176934f04641c5
- Source size: 245901 bytes
- Git commit: d333a93d849f19168f24cf95a328f35b83be446c

## Extracted counts

- Tasks: 43
- EV rows: 129
- Cases: 79
- Assertions: 37
- DoD rows: 14
- RACI rows: 43

## Gate summary

- Blockers: 1
- Errors: 0
- Warnings / NOT_RUN: 1

## Non-PASS findings

- **BLOCKER / BLOCKED_OWNER / OWNER_SCHEMA_READY** — Workbook must separate RACI fields; Markdown candidate is not writeback; observed="{'missing_fields': ['AccountableOwner', 'ApprovalReceiptRef', 'ApprovalStatus', 'CRStatus', 'ContributingOwners', 'IndependentEvaluator', 'OwnerDecisionRef', 'OwnerDecisionStatus', 'RequiredCR', 'Reviewers'], 'actual_headers': ['任务ID', 'Pack', '任务目标', '前置任务', 'Owner', '唯一输入ID', '拟新增或修改路径', '禁止边界', '通过层数', '独立放行', '批准回执引用', '任务结论']}"
- **WARNING / NOT_RUN / EXCEL_DESKTOP_OPEN_SAVE** — Desktop Excel validation must be performed separately; observed="NOT_RUN"

## Interpretation

A successful workflow means the audit ran and evidence files were generated. It does not mean the workbook is approved or Codex-ready. BLOCKED is a valid audit result. Desktop Excel open/save remains NOT_RUN.
