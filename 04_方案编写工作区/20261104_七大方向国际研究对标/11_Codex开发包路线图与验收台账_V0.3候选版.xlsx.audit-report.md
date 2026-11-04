# V0.3 workbook automated audit report

- Overall: **PASS_WITH_WARNINGS**
- Source SHA256: 4e0ff266e359fcde9714dd643e25b3910b79ada736fddbba2d4a2528824ecfae
- Source size: 55249 bytes
- Git commit: a95bf2d8dcd2504a4b398cd236f32fa3f45ebd8a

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

- **WARNING / NOT_RUN / WPS_DESKTOP_OPEN_SAVE** — Desktop Excel validation is NOT_RUN until scripts/verify_v03_excel_desktop.ps1 is executed on Windows with WPS Office installed; observed="NOT_RUN"

## Interpretation

A successful workflow means the audit ran and evidence files were generated. It does not mean the workbook is approved or Codex-ready. BLOCKED is a valid audit result. WPS desktop open/recalculate/save/re-open remains NOT_RUN in hosted Linux CI; run scripts/verify_v03_wps_desktop.ps1 on Windows with WPS Office installed.
