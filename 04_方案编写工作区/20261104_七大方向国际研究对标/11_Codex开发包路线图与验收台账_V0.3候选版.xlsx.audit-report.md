# V0.3 workbook automated audit report

- Overall: **BLOCKED**
- Source SHA256: 4772dd051a20c93eb4f2a9f1f1edaa3223bf32e7ba1951149b176934f04641c5
- Source size: 245901 bytes
- Git commit: 1fcf191e35884a0140cf64e7bed14a1a47811502

## Extracted counts

- Tasks: 43
- EV rows: 129
- Cases: 79
- Assertions: 37
- DoD rows: 14
- RACI rows: 43

## Gate summary

- Blockers: 2
- Errors: 0
- Warnings / NOT_RUN: 1

## Non-PASS findings

- **BLOCKER / FAIL / EV_EVIDENCE_GATES** — EV linkage/evidence/status integrity; observed="['EV-097: new EV must remain NOT_RUN', 'EV-098: new EV must remain NOT_RUN', 'EV-099: new EV must remain NOT_RUN', 'EV-100: new EV must remain NOT_RUN', 'EV-101: new EV must remain NOT_RUN', 'EV-102: new EV must remain NOT_RUN', 'EV-103: new EV must remain NOT_RUN', 'EV-104: new EV must remain NOT_RUN', 'EV-105: new EV must remain NOT_RUN', 'EV-106: new EV must remain NOT_RUN', 'EV-107: new EV must remain NOT_RUN', 'EV-108: new EV must remain NOT_RUN', 'EV-109: new EV must remain NOT_RUN', 'EV-110: new EV must remain NOT_RUN', 'EV-111: new EV must remain NOT_RUN', 'EV-112: new EV must remain NOT_RUN', 'EV-113: new EV must remain NOT_RUN', 'EV-114: new EV must remain NOT_RUN', 'EV-115: new EV must remain NOT_RUN', 'EV-116: new EV must remain NOT_RUN', 'EV-117: new EV must remain NOT_RUN', 'EV-118: new EV must remain NOT_RUN', 'EV-119: new EV must remain NOT_RUN', 'EV-120: new EV must remain NOT_RUN', 'EV-121: new EV must remain NOT_RUN', 'EV-122: new EV must remain NOT_RUN', 'EV-123: new EV must remain NOT_RUN', 'EV-124: new EV must remain NOT_RUN', 'EV-125: new EV must remain NOT_RUN', 'EV-126: new EV must remain NOT_RUN', 'EV-127: new EV must remain NOT_RUN', 'EV-128: new EV must remain NOT_RUN', 'EV-129: new EV must remain NOT_RUN']"
- **BLOCKER / BLOCKED_OWNER / OWNER_SCHEMA_READY** — Workbook must separate RACI fields; Markdown candidate is not writeback; observed="{'missing_fields': ['AccountableOwner', 'ApprovalReceiptRef', 'ApprovalStatus', 'CRStatus', 'ContributingOwners', 'IndependentEvaluator', 'OwnerDecisionRef', 'OwnerDecisionStatus', 'RequiredCR', 'Reviewers'], 'actual_headers': ['任务ID', 'Pack', '任务目标', '前置任务', 'Owner', '唯一输入ID', '拟新增或修改路径', '禁止边界', '通过层数', '独立放行', '批准回执引用', '任务结论']}"
- **WARNING / NOT_RUN / EXCEL_DESKTOP_OPEN_SAVE** — Desktop Excel validation must be performed separately; observed="NOT_RUN"

## Interpretation

A successful workflow means the audit ran and evidence files were generated. It does not mean the workbook is approved or Codex-ready. BLOCKED is a valid audit result. Desktop Excel open/save remains NOT_RUN.
