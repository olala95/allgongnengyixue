#!/usr/bin/env python3
"""Materialize candidate-only RACI/approval columns in the V0.3 workbook.

This is an idempotent migration of the candidate workbook only. It never
confirms an owner, assigns a real evaluator, approves a task, or approves a CR.
The original combined Owner column is retained as legacy trace data.
"""
from __future__ import annotations
import argparse, hashlib, json, re, tempfile
from copy import copy
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.worksheet.table import TableColumn, AutoFilter

TASK_RE = re.compile(r"^P\d{2}-\d{2}$")
HEADERS = [
    "AccountableOwnerCandidate",
    "AccountableOwnerConfirmed",
    "ContributingOwners",
    "Reviewers",
    "IndependentEvaluatorCandidate",
    "IndependentEvaluatorConfirmed",
    "OwnerDecisionStatus",
    "OwnerDecisionRef",
    "RequiredCR",
    "CRStatus",
    "ApprovalStatus",
    "ApprovalReceiptRef",
]
WIDTHS = [25,25,30,42,42,30,22,30,25,22,22,30]

def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def parse_raci(path: Path):
    out={}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"): continue
        c=[x.strip() for x in line.strip().strip("|").split("|")]
        if len(c)>=7 and TASK_RE.fullmatch(c[0]):
            out[c[0]]={"a":c[2],"r":c[3],"c":c[4],"ie":c[5],"status":c[6]}
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workbook",required=True)
    p.add_argument("--raci",required=True)
    a=p.parse_args()
    xlsx=Path(a.workbook).resolve(); raci_file=Path(a.raci).resolve()
    if not xlsx.is_file() or not raci_file.is_file(): raise FileNotFoundError("Workbook or RACI source missing")
    raci=parse_raci(raci_file)
    if len(raci)!=43: raise ValueError(f"Expected 43 unique RACI rows, got {len(raci)}")
    before=sha(xlsx)
    wb=load_workbook(xlsx,data_only=False)
    ws=wb["模块开发包"]
    if ws.max_row < 48 or ws.max_column < 12: raise ValueError("Unexpected task sheet dimensions")
    existing={str(ws.cell(5,c).value).strip():c for c in range(1,ws.max_column+1) if ws.cell(5,c).value is not None}
    present=[h for h in HEADERS if h in existing]
    if present and len(present)!=len(HEADERS):
        raise ValueError(f"Partial RACI schema detected; refusing unsafe partial migration: {present}")
    if len(present)==len(HEADERS):
        # Idempotent verification: do not rewrite an already-materialized workbook.
        for r in range(6,49):
            tid=ws.cell(r,1).value
            if isinstance(tid,str) and TASK_RE.fullmatch(tid):
                v=raci.get(tid)
                if not v: raise ValueError(f"Missing RACI row for {tid}")
                if ws.cell(r,13).value != v["a"] or ws.cell(r,15).value != v["r"] or ws.cell(r,16).value != v["c"] or ws.cell(r,17).value != v["ie"]:
                    raise ValueError(f"Existing RACI candidate columns differ from source matrix at {tid}")
        print(json.dumps({"status":"ALREADY_MATERIALIZED","sha256":before,"task_count":43},ensure_ascii=False))
        return 0

    # The old combined field remains untouched except for its explicit legacy label.
    if ws.cell(5,5).value == "Owner":
        ws.cell(5,5).value = "Owner（旧合并字段，仅追溯）"
    elif ws.cell(5,5).value != "Owner（旧合并字段，仅追溯）":
        raise ValueError(f"Unexpected legacy Owner header: {ws.cell(5,5).value!r}")

    # Copy cell formatting from existing owner/approval columns, then append the new headers.
    owner_header=ws.cell(5,5)
    owner_body=ws.cell(6,5)
    approval_header=ws.cell(5,10)
    approval_body=ws.cell(6,10)
    for offset, header in enumerate(HEADERS, start=13):
        hc=ws.cell(5,offset)
        source_h=approval_header if offset>=19 else owner_header
        hc._style=copy(source_h._style)
        hc.font=copy(source_h.font); hc.fill=copy(source_h.fill)
        hc.border=copy(source_h.border); hc.alignment=copy(source_h.alignment)
        hc.number_format=source_h.number_format; hc.protection=copy(source_h.protection)
        hc.value=header
        for r in range(6,49):
            cell=ws.cell(r,offset)
            source=approval_body if offset>=19 else owner_body
            cell._style=copy(source._style)
            cell.font=copy(source.font); cell.fill=copy(source.fill)
            cell.border=copy(source.border); cell.alignment=copy(source.alignment)
            cell.number_format=source.number_format; cell.protection=copy(source.protection)

    # Populate only candidate/coordination data; all formal confirmation and approval fields stay empty/pending.
    for r in range(6,49):
        tid=ws.cell(r,1).value
        if not isinstance(tid,str) or not TASK_RE.fullmatch(tid): continue
        if tid not in raci: raise ValueError(f"Task {tid} has no RACI candidate row")
        v=raci[tid]
        if not re.fullmatch(r"M\d{2}",v["a"]): raise ValueError(f"Invalid single A candidate for {tid}: {v['a']}")
        if v["status"]!="PENDING": raise ValueError(f"RACI row for {tid} is not PENDING")
        values=[
            v["a"], None, v["r"], v["c"], v["ie"], None,
            "PENDING", None, "PENDING_OWNER_DECISION", "NOT_ASSESSED",
            "NOT_APPROVED", None,
        ]
        for col,value in enumerate(values,start=13):
            ws.cell(r,col).value=value

    # Extend the existing Excel structured table without changing other sheets.
    table=ws.tables.get("T_1")
    if table is None: raise ValueError("Expected Excel table T_1 not found")
    if len(table.tableColumns)!=12: raise ValueError(f"Expected 12 existing table columns, got {len(table.tableColumns)}")
    for idx,header in enumerate(HEADERS,start=13):
        table.tableColumns.append(TableColumn(id=idx,name=header))
    table.ref="A5:X48"
    if table.autoFilter is None: table.autoFilter=AutoFilter(ref="A5:X48")
    else: table.autoFilter.ref="A5:X48"
    ws.auto_filter.ref="A5:X48"
    for col,width in enumerate(WIDTHS,start=13):
        ws.column_dimensions[chr(64+col)].width=width

    # Force a full formula recalculation when the workbook is opened in Excel.
    if hasattr(wb,"calculation"):
        wb.calculation.fullCalcOnLoad=True
        wb.calculation.forceFullCalc=True
        wb.calculation.calcMode="auto"

    # Save to a sibling temporary file, validate it, then atomically replace the candidate copy.
    with tempfile.NamedTemporaryFile(prefix="v03-raci-",suffix=".xlsx",dir=xlsx.parent,delete=False) as tmp:
        tmp_path=Path(tmp.name)
    try:
        wb.save(tmp_path)
        check=load_workbook(tmp_path,data_only=False,read_only=False)
        check_ws=check["模块开发包"]
        check_table=check_ws.tables["T_1"]
        if check_table.ref!="A5:X48" or len(check_table.tableColumns)!=24:
            raise ValueError("Excel table extension validation failed")
        if [check_ws.cell(5,c).value for c in range(13,25)]!=HEADERS:
            raise ValueError("RACI header validation failed after save")
        if check_ws.max_column<24: raise ValueError("RACI columns missing after save")
        check.close()
        wb.close()
        tmp_path.replace(xlsx)
    except Exception:
        if tmp_path.exists(): tmp_path.unlink()
        raise

    after=sha(xlsx)
    sidecar=xlsx.with_name(xlsx.name+".sha256")
    sidecar.write_text(f"{after}  {xlsx.name}\n",encoding="utf-8")
    print(json.dumps({
        "status":"MATERIALIZED_CANDIDATE_ONLY",
        "before_sha256":before,"after_sha256":after,
        "task_count":43,"added_columns":HEADERS,
        "legacy_owner_column":"Owner（旧合并字段，仅追溯）",
        "formal_owner_confirmation":"PENDING",
        "independent_evaluator_confirmation":"PENDING",
        "required_cr":"PENDING_OWNER_DECISION",
        "cr_status":"NOT_ASSESSED",
        "approval_status":"NOT_APPROVED",
        "table_ref":"A5:X48",
        "formula_recalculation":"Excel desktop required"
    },ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
