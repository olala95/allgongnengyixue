# V0.3 workbook automated audit report

- Overall: **PASS_WITH_WARNINGS**
- Source SHA256: 4e0ff266e359fcde9714dd643e25b3910b79ada736fddbba2d4a2528824ecfae
- Source size: 55249 bytes
- Git commit: 9403d177ab1d839b23359ede175ceb5bac19aedf

## Extracted counts

- Tasks: 43
- EV rows: 129
- Cases: 79
- Assertions: 37
- DoD rows: 14
- RACI rows: 43
- Confirmed accountable owners: 0/43
- Pending owner decisions: 43
- Confirmed independent evaluators: 0/43
- Pending CR decisions: 43
- Not-approved tasks: 43/43
- Development release gate: HOLD_OWNER_CR_APPROVAL_AND_EXCEL_REVIEW

## Gate summary

- Blockers: 0
- Errors: 0
- Warnings / NOT_RUN: 1

## Non-PASS findings

- **WARNING / NOT_RUN / EXCEL_DESKTOP_OPEN_SAVE** — Desktop Excel validation is NOT_RUN until scripts/verify_v03_excel_desktop.ps1 is executed on Windows with Excel installed; observed="NOT_RUN"

## Interpretation

A successful workflow means the audit ran and evidence files were generated. It does not mean the workbook is approved or Codex-ready. BLOCKED is a valid audit result. Desktop Excel open/save remains NOT_RUN in hosted Linux CI; run scripts/verify_v03_excel_desktop.ps1 on Windows with Excel installed.
