#!/usr/bin/env python3
"""Read-only structural audit and NDJSON export for the V0.3 candidate workbook.

Exit code 0 means the audit executed and artifacts were generated. The report
may correctly say BLOCKED; this is not an approval or Codex-ready signal.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, subprocess, sys, zipfile
from collections import Counter, defaultdict, deque
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

SPECS = {
    "阶段路线": (5, 6, 16, 11, "A5:H16"),
    "模块开发包": (5, 6, 48, 43, "A5:X48"),
    "验收台账": (5, 6, 134, 129, "A5:J134"),
    "用例映射": (5, 6, 84, 79, "A5:H84"),
    "独立断言": (5, 6, 42, 37, "A5:F42"),
    "单任务DoD": (5, 6, 19, 14, "A5:D19"),
}
SHEETS = list(SPECS)
PACKS = {0:4,1:3,2:3,3:3,4:3,5:3,6:5,7:6,8:4,9:5,10:4}
LAYERS = {"L0_STATIC","L1_PG16","L2_E2E"}
TASK_RE = re.compile(r"^P\d{2}-\d{2}$")
EV_RE = re.compile(r"^EV-(\d{3})$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
NEW_TASKS = {"P00-04","P06-04","P06-05","P07-04","P07-05","P07-06","P09-05","P10-01","P10-02","P10-03","P10-04"}
REQUIRED_DEPS = {
 "P00-04":{"P00-03"}, "P06-04":{"P06-03"}, "P06-05":{"P06-02","P06-04"},
 "P07-04":{"P06-04","P02-03","P04-03","P00-04"},
 "P07-05":{"P00-04","P02-03","P01-03"},
 "P07-01":{"P06-03","P07-04","P07-05"},
 "P07-06":{"P07-01","P07-05","P02-03","P01-03"},
 "P07-02":{"P07-01","P07-06"}, "P07-03":{"P07-02"},
 "P09-05":{"P09-04","P07-06","P06-04","P06-05"},
 "P10-01":{"P07-06"}, "P10-02":{"P10-01","P02-03"},
 "P10-03":{"P10-02","P06-04"}, "P10-04":{"P10-03","P09-05"},
}

def jv(v: Any) -> Any:
    if isinstance(v,(datetime,date,time)): return v.isoformat()
    if isinstance(v,(str,int,float,bool)) or v is None: return v
    return str(v)

def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def git_sha() -> str | None:
    try:
        if subprocess.run(["git","diff","--quiet","HEAD","--"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
            return None
        return subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    except Exception: return os.getenv("GITHUB_SHA")

def add(checks, check_id, ok, message, observed=None, expected=None, severity="BLOCKER",
        sheet=None, row=None, cell=None, status=None):
    checks.append({"kind":"validation","check_id":check_id,"severity":severity,
      "status":status or ("PASS" if ok else "FAIL"),"sheet":sheet,"excel_row":row,
      "cell":cell,"observed":jv(observed),"expected":jv(expected),"message":message})

def present(v): return v is not None and str(v).strip() != ""

def deps(v):
    if not present(v) or str(v).strip() in {"无","-","—","None","NONE"}: return []
    return re.findall(r"P\d{2}-\d{2}",str(v))

def raci_rows(path):
    out={}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"): continue
        c=[x.strip() for x in line.strip().strip("|").split("|")]
        if len(c)>=7 and TASK_RE.fullmatch(c[0]):
            out[c[0]]={"goal":c[1],"a":c[2],"r":c[3],"c":c[4],"ie":c[5],"status":c[6]}
    return out

def baseline_ids(path, sheet):
    out=set()
    if not path.exists(): return out
    for line in path.read_text(encoding="utf-8").splitlines():
        try: rec=json.loads(line)
        except Exception: continue
        if rec.get("kind")=="table" and rec.get("sheet")==sheet:
            for row in rec.get("values",[]):
                if row and isinstance(row[0],str) and (TASK_RE.fullmatch(row[0]) or EV_RE.fullmatch(row[0])):
                    out.add(row[0])
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workbook",required=True); p.add_argument("--raci",required=True)
    p.add_argument("--baseline-inspect",required=True); p.add_argument("--output-dir",required=True)
    p.add_argument("--wps-report",help="Optional real WPS save/reopen report, bound to this workbook SHA256")
    a=p.parse_args()
    xlsx=Path(a.workbook).resolve(); raci_path=Path(a.raci).resolve()
    baseline=Path(a.baseline_inspect).resolve(); outdir=Path(a.output_dir).resolve()
    outdir.mkdir(parents=True,exist_ok=True)
    if not xlsx.is_file() or not raci_path.is_file(): raise FileNotFoundError("Input workbook or RACI file missing")
    digest=sha256(xlsx); size=xlsx.stat().st_size; commit=git_sha()
    checks=[]; records=[]
    with zipfile.ZipFile(xlsx) as z:
        crc_error=z.testzip(); members=z.namelist()
    add(checks,"XLSX_ZIP_CRC",crc_error is None,"OOXML ZIP CRC",crc_error,None)
    side=xlsx.with_name(xlsx.name+".sha256")
    if side.exists():
        m=re.search(r"([0-9a-f]{64})",side.read_text(encoding="utf-8")); registered=m.group(1) if m else None
        add(checks,"XLSX_SHA256_SIDECAR",registered==digest,"SHA256 matches sidecar",digest,registered)
    else: add(checks,"XLSX_SHA256_SIDECAR",False,"SHA256 sidecar missing",digest,"sidecar present")
    wb=load_workbook(xlsx,data_only=False,read_only=False)
    wb_cached=load_workbook(xlsx,data_only=True,read_only=False)
    add(checks,"SHEET_NAMES",wb.sheetnames==SHEETS,"Canonical six-sheet order",wb.sheetnames,SHEETS)
    records.append({"kind":"workbook","file_name":xlsx.name,"file_sha256":digest,"file_size_bytes":size,
      "git_commit":commit,"generator_version":"v03-audit-0.1.0","python_version":sys.version.split()[0],
      "openpyxl_version":__import__("openpyxl").__version__,
      "generated_at_utc":datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00","Z"),
      "sheet_count":len(wb.sheetnames),"validation_profile":"V0.3_CANDIDATE_READ_ONLY",
      "zip_member_count":len(members),"zip_crc_error":crc_error})
    headers={}
    sheet_summary={}
    for name,(hr,start,end,count,logical_range) in SPECS.items():
        if name not in wb.sheetnames:
            add(checks,"SHEET_PRESENT_"+name,False,"Required sheet missing",wb.sheetnames,name); continue
        ws=wb[name]; wsc=wb_cached[name]
        h={str(ws.cell(hr,c).value).strip():c for c in range(1,ws.max_column+1) if present(ws.cell(hr,c).value)}
        headers[name]=h
        formulas=[{"cell":c.coordinate,"formula":c.value} for row in ws.iter_rows() for c in row if c.data_type=="f"]
        records.append({"kind":"sheet","sheet_name":name,"sheet_state":ws.sheet_state,
          "dimension":ws.calculate_dimension(),"max_row":ws.max_row,"max_column":ws.max_column,
          "logical_table_range":logical_range,"header_row":hr,"headers":h,
          "excel_tables":[{"name":t.name,"ref":t.ref} for t in ws.tables.values()],
          "merged_ranges":[str(r) for r in ws.merged_cells.ranges],
          "hidden_rows":[i for i,d in ws.row_dimensions.items() if d.hidden],
          "hidden_columns":[k for k,d in ws.column_dimensions.items() if d.hidden],
          "formula_cells":formulas})
        sheet_summary[name]={"dimension":ws.calculate_dimension(),"logical_table_range":logical_range,
          "formula_count":len(formulas),"max_row":ws.max_row,"max_column":ws.max_column}
        for r in range(1,ws.max_row+1):
            vals=[jv(ws.cell(r,c).value) for c in range(1,ws.max_column+1)]
            if not any(present(v) for v in vals): continue
            fvals={get_column_letter(c):ws.cell(r,c).value for c in range(1,ws.max_column+1) if ws.cell(r,c).data_type=="f"}
            cached=[jv(wsc.cell(r,c).value) for c in range(1,wsc.max_column+1)]
            row_type="header" if r==hr else ("logical_data" if start<=r<=end else "auxiliary_or_title")
            records.append({"kind":"row","sheet":name,"excel_row":r,"row_type":row_type,
              "raw_values":vals,"cached_values":cached,"formula_values":fvals,
              "source_cell_range":f"A{r}:{get_column_letter(ws.max_column)}{r}"})
        if name=="用例映射":
            n=sum(1 for r in range(start,end+1) if present(ws.cell(r,1).value) and present(ws.cell(r,2).value))
        else:
            id_col=1
            n=sum(1 for r in range(start,end+1) if present(ws.cell(r,id_col).value))
        add(checks,"ROW_COUNT_"+name,n==count,f"{name} logical row count",n,count,sheet=name)
        add(checks,"HEADER_PRESENT_"+name,bool(h),f"{name} header row present",list(h), "non-empty",sheet=name,row=hr)

    # Task IDs, pack distribution, dependency graph.
    tw=wb["模块开发包"]; th=headers.get("模块开发包",{})
    tasks={}
    for r in range(6,49):
        tid=tw.cell(r,1).value
        if isinstance(tid,str) and TASK_RE.fullmatch(tid):
            tasks[tid]={"row":r,"pack":tw.cell(r,2).value,"deps_raw":tw.cell(r,4).value,
              "owner":tw.cell(r,5).value,"approval":tw.cell(r,10).value,"receipt":tw.cell(r,11).value}
    ids=set(tasks)
    all_ids=[tw.cell(r,1).value for r in range(6,49) if isinstance(tw.cell(r,1).value,str) and TASK_RE.fullmatch(tw.cell(r,1).value)]
    add(checks,"TASK_COUNT",len(ids)==43,"43 unique task IDs",len(ids),43,sheet="模块开发包")
    add(checks,"TASK_ID_UNIQUE",len(ids)==len(all_ids),"Task IDs unique",len(all_ids)-len(ids),"0 duplicates",sheet="模块开发包")
    pc=Counter()
    for t in tasks.values():
        try: pc[int(t["pack"])]+=1
        except Exception: pass
    add(checks,"PACK_DISTRIBUTION",dict(sorted(pc.items()))==PACKS,"Pack0-10 distribution",dict(sorted(pc.items())),PACKS,sheet="模块开发包")
    graph={tid:deps(t["deps_raw"]) for tid,t in tasks.items()}
    dep_errors=[]
    for tid,ds in graph.items():
        for d in ds:
            if d not in ids: dep_errors.append(f"{tid}: missing {d}")
            if d==tid: dep_errors.append(f"{tid}: self dependency")
        if len(ds)!=len(set(ds)): dep_errors.append(f"{tid}: duplicate dependency")
    add(checks,"DEPENDENCY_REFERENCES",not dep_errors,"Dependency references valid",dep_errors,"none",sheet="模块开发包")
    indegree={tid:0 for tid in ids}; children=defaultdict(list)
    for tid,ds in graph.items():
        for d in ds:
            if d in ids and d!=tid: indegree[tid]+=1; children[d].append(tid)
    q=deque(sorted(t for t,n in indegree.items() if n==0)); topo=[]
    while q:
        node=q.popleft(); topo.append(node)
        for nxt in sorted(children[node]):
            indegree[nxt]-=1
            if indegree[nxt]==0:q.append(nxt)
    add(checks,"DEPENDENCY_DAG_ACYCLIC",len(topo)==len(ids),"Dependency graph acyclic",
        {"topological_count":len(topo),"task_count":len(ids)},"all tasks topologically ordered",sheet="模块开发包")
    mismatch={tid:{"observed":sorted(graph.get(tid,[])),"required":sorted(ds)}
      for tid,ds in REQUIRED_DEPS.items() if set(graph.get(tid,[]))!=ds}
    add(checks,"CRITICAL_DEPENDENCIES",not mismatch,"Critical new-task dependencies",mismatch,"required DAG",sheet="模块开发包")
    old_tasks=baseline_ids(baseline,"模块开发包")
    add(checks,"BASELINE_TASK_PRESERVATION",bool(old_tasks) and old_tasks.issubset(ids),
        "Preserve all original V0.2 task IDs",{"baseline_count":len(old_tasks),"missing":sorted(old_tasks-ids)},
        "all baseline IDs present",sheet="模块开发包")
    add(checks,"NEW_TASK_SET",ids-old_tasks==NEW_TASKS,"Exactly 11 added candidate tasks",
        sorted(ids-old_tasks),sorted(NEW_TASKS),sheet="模块开发包")

    # EV records and layer coverage.
    ew=wb["验收台账"]; ew_cached=wb_cached["验收台账"]; evs={}; by_task=defaultdict(list); ev_errors=[]
    for r in range(6,135):
        eid=ew.cell(r,1).value
        if isinstance(eid,str) and EV_RE.fullmatch(eid):
            e={"row":r,"task":ew.cell(r,2).value,"layer":ew.cell(r,3).value,
              "input":ew.cell(r,4).value,"run_ref":ew.cell(r,5).value,"sha":ew.cell(r,6).value,
              "exit":ew.cell(r,7).value,"independent":ew.cell(r,8).value,
              "effective":ew_cached.cell(r,9).value,"criteria":ew.cell(r,10).value}
            evs[eid]=e; by_task[str(e["task"])].append(e)
    expected_evs={f"EV-{i:03d}" for i in range(1,130)}
    add(checks,"EV_ID_CONTIGUOUS",set(evs)==expected_evs and len(evs)==129,
        "EV-001..EV-129 continuous",{"count":len(evs),"missing":sorted(expected_evs-set(evs)),
        "extra":sorted(set(evs)-expected_evs)},"129 continuous IDs",sheet="验收台账")
    for eid,e in evs.items():
        if e["task"] not in ids: ev_errors.append(f"{eid}: unknown task {e['task']}")
        if e["layer"] not in LAYERS: ev_errors.append(f"{eid}: invalid layer {e['layer']}")
        if not present(e["criteria"]): ev_errors.append(f"{eid}: empty criteria")
        if e["input"]=="PASS" and (not present(e["run_ref"]) or not isinstance(e["sha"],str)
          or not SHA_RE.fullmatch(e["sha"]) or e["exit"]!=0 or e["independent"]!="已核验"):
            ev_errors.append(f"{eid}: PASS without full independent evidence")
        if eid in {f"EV-{i:03d}" for i in range(97,130)}:
            formula=ew.cell(e["row"],9).value
            if e["input"]!="NOT_RUN" or not isinstance(formula,str) or f"D{e['row']}" not in formula:
                ev_errors.append(f"{eid}: new EV input must remain NOT_RUN and effective formula must reference its input status")
    add(checks,"EV_EVIDENCE_GATES",not ev_errors,"EV linkage/evidence/status integrity",
        ev_errors[:100],"no invalid EV rows",sheet="验收台账")
    coverage={}
    for tid in ids:
        layers=[e["layer"] for e in by_task.get(tid,[])]
        if len(layers)!=3 or set(layers)!=LAYERS or len(set(layers))!=3:
            coverage[tid]={"count":len(layers),"layers":layers}
    add(checks,"EV_THREE_LAYER_COVERAGE",not coverage,"Exactly one L0/L1/L2 EV per task",
        coverage,"3 layers per task",sheet="验收台账")

    # Case, assertion and DoD IDs.
    cw=wb["用例映射"]; case_keys=[]
    for r in range(6,85):
        if present(cw.cell(r,1).value) and present(cw.cell(r,2).value):
            case_keys.append((str(cw.cell(r,1).value).strip(),str(cw.cell(r,2).value).strip()))
    dups=[list(k) for k,n in Counter(case_keys).items() if n>1]
    add(checks,"CASE_KEY_UNIQUE",not dups,"Case source family + source ID unique",
        {"count":len(case_keys),"duplicates":dups},"unique",sheet="用例映射")
    aw=wb["独立断言"]; aids=[str(aw.cell(r,1).value).strip() for r in range(6,43) if present(aw.cell(r,1).value)]
    add(checks,"ASSERTION_IDS",len(aids)==37 and len(aids)==len(set(aids)),"37 unique assertion IDs",
        {"count":len(aids),"duplicates":[x for x,n in Counter(aids).items() if n>1]},37,sheet="独立断言")
    dw=wb["单任务DoD"]; dids=[str(dw.cell(r,1).value).strip() for r in range(6,20) if present(dw.cell(r,1).value)]
    add(checks,"DOD_IDS",len(dids)==14 and len(dids)==len(set(dids)),"14 unique DoD IDs",
        {"count":len(dids),"duplicates":[x for x,n in Counter(dids).items() if n>1]},14,sheet="单任务DoD")

    # Candidate RACI matrix crosswalk and schema gate.
    raci=raci_rows(raci_path); rids=set(raci)
    add(checks,"RACI_TASK_ID_MATCH",rids==ids and len(raci)==43,"RACI IDs match workbook task IDs",
        {"raci_count":len(raci),"missing":sorted(ids-rids),"extra":sorted(rids-ids)},
        "same 43 IDs",sheet="模块开发包")
    invalid={tid:v for tid,v in raci.items() if not re.fullmatch(r"M\d{2}",v["a"])
      or v["status"]!="PENDING" or not present(v["ie"])}
    add(checks,"RACI_CANDIDATE_SHAPE",not invalid,"Single A-candidate, evaluator slot and PENDING status",
        invalid,"valid candidate rows",sheet="模块开发包")
    owner_fields={"AccountableOwnerCandidate","AccountableOwnerConfirmed","ContributingOwners","Reviewers",
      "IndependentEvaluatorCandidate","IndependentEvaluatorConfirmed","OwnerDecisionStatus","OwnerDecisionRef",
      "RequiredCR","CRStatus","ApprovalStatus","ApprovalReceiptRef"}
    missing=sorted(owner_fields-set(th))
    add(checks,"OWNER_SCHEMA_READY",not missing,
        "Workbook must separate RACI fields; Markdown candidate is not writeback",
        {"missing_fields":missing,"actual_headers":list(th)},sorted(owner_fields),severity="BLOCKER",
        sheet="模块开发包",status="PASS" if not missing else "BLOCKED_OWNER")
    raci_crosswalk_errors=[]
    for tid,v in raci.items():
        if tid not in tasks: continue
        r=tasks[tid]["row"]
        expected_values={
          "AccountableOwnerCandidate":v["a"], "AccountableOwnerConfirmed":None,
          "ContributingOwners":v["r"], "Reviewers":v["c"],
          "IndependentEvaluatorCandidate":v["ie"], "IndependentEvaluatorConfirmed":None,
          "OwnerDecisionStatus":"PENDING", "OwnerDecisionRef":None,
          "RequiredCR":"PENDING_OWNER_DECISION", "CRStatus":"NOT_ASSESSED",
          "ApprovalStatus":"NOT_APPROVED", "ApprovalReceiptRef":None,
        }
        for field,expected_value in expected_values.items():
            col=th.get(field)
            if col is None or tw.cell(r,col).value != expected_value:
                raci_crosswalk_errors.append({"task":tid,"field":field,
                  "observed":tw.cell(r,col).value if col else "MISSING_FIELD","expected":expected_value})
    add(checks,"RACI_FIELD_CROSSWALK",not raci_crosswalk_errors,
        "Workbook candidate fields must match the RACI matrix and remain unconfirmed",
        raci_crosswalk_errors[:100],"all 43 rows match candidate RACI; confirmed fields blank",sheet="模块开发包")
    if "独立放行" in th:
        col=th["独立放行"]; bad=[{"task":tw.cell(r,1).value,"value":tw.cell(r,col).value}
          for r in range(6,49) if present(tw.cell(r,1).value) and tw.cell(r,col).value!="NOT_APPROVED"]
        add(checks,"NO_AUTO_APPROVAL",not bad,"No task approved without signed receipt",bad,
            "all NOT_APPROVED",sheet="模块开发包")
    if "ApprovalStatus" in th:
        col=th["ApprovalStatus"]; bad=[{"task":tw.cell(r,1).value,"value":tw.cell(r,col).value}
          for r in range(6,49) if present(tw.cell(r,1).value) and tw.cell(r,col).value!="NOT_APPROVED"]
        add(checks,"NO_APPROVAL_RECEIPT",not bad,"Candidate workbook must not auto-approve any task",bad,
            "all NOT_APPROVED",sheet="模块开发包")

    # Formula coverage and V0.3 references.
    formula_errors=[]; sw=wb["阶段路线"]
    for r in range(6,17):
        for c in (4,5,6):
            cell=sw.cell(r,c)
            if cell.data_type!="f": formula_errors.append(f"阶段路线!{cell.coordinate}: missing formula")
            elif c in (4,5) and "$B$6:$B$48" not in cell.value:
                formula_errors.append(f"阶段路线!{cell.coordinate}: stale task range")
            elif c==5 and "$L$6:$L$48" not in cell.value:
                formula_errors.append(f"阶段路线!{cell.coordinate}: stale release range")
    for r in range(6,49):
        for c in (9,12):
            cell=tw.cell(r,c)
            if cell.data_type!="f": formula_errors.append(f"模块开发包!{cell.coordinate}: missing formula")
            elif c==9 and ("$B$6:$B$134" not in cell.value or "$I$6:$I$134" not in cell.value):
                formula_errors.append(f"模块开发包!{cell.coordinate}: stale EV range")
    for r in range(6,135):
        if ew.cell(r,9).data_type!="f": formula_errors.append(f"验收台账!I{r}: missing formula")
    add(checks,"FORMULA_COVERAGE_AND_RANGES",not formula_errors,"Formula cells and expanded references",
        formula_errors[:100],"all expected formulas present",sheet="阶段路线",severity="ERROR")

    # Error literals are reported separately from formula cached values.
    error_literals=[]
    for name in wb.sheetnames:
        for row in wb[name].iter_rows():
            for cell in row:
                if isinstance(cell.value,str) and cell.value in {"#REF!","#NAME?","#VALUE!","#DIV/0!","#N/A","#NUM!","#NULL!"}:
                    error_literals.append(f"{name}!{cell.coordinate}={cell.value}")
    add(checks,"ERROR_LITERALS",not error_literals,"No Excel error literals",error_literals,"none",severity="ERROR")
    wps_verified=False
    if a.wps_report:
        desktop=json.loads(Path(a.wps_report).read_text(encoding="utf-8-sig"))
        phases=desktop.get("checks",[])
        wps_verified=(desktop.get("status")=="PASS" and desktop.get("application_vendor")=="WPS"
            and desktop.get("source_sha256_before")==digest==desktop.get("source_sha256_after")
            and desktop.get("original_workbook_modified") is False
            and [x.get("phase") for x in phases]==["SOURCE_OPEN","ROUNDTRIP_REOPEN"]
            and all(x.get("task_count")==43 and x.get("task_table_range")=="A5:X48"
                and x.get("sheet_names")==SHEETS and not x.get("formula_error_cells")
                and x.get("stage_formula_count")==33 and x.get("task_formula_count")==86
                and x.get("ev_formula_count")==129 for x in phases))
        add(checks,"WPS_DESKTOP_OPEN_SAVE",wps_verified,"WPS desktop report matches workbook SHA256 and both real verification phases",
            {"status":desktop.get("status"),"source_sha256":desktop.get("source_sha256_after")},
            "PASS with matching SHA256, six sheets, 43 tasks and 248 formulas",severity="ERROR")
    else:
        add(checks,"WPS_DESKTOP_OPEN_SAVE",False,"WPS desktop evidence was not supplied",
            "NOT_RUN","Run scripts/verify_v03_wps_desktop.ps1 and pass --wps-report",severity="WARNING",status="NOT_RUN")

    blockers=[c for c in checks if c["severity"]=="BLOCKER" and c["status"] not in {"PASS","NOT_APPLICABLE"}]
    errors=[c for c in checks if c["severity"]=="ERROR" and c["status"]!="PASS"]
    warnings=[c for c in checks if c["severity"]=="WARNING" and c["status"] not in {"PASS","NOT_APPLICABLE"}]
    overall="BLOCKED" if blockers or errors else ("PASS_WITH_WARNINGS" if warnings else "PASS_STATIC")
    owner_pending_count=sum(1 for r in range(6,49) if present(tw.cell(r,1).value) and tw.cell(r,th["OwnerDecisionStatus"]).value=="PENDING")
    owner_confirmed_count=sum(1 for r in range(6,49) if present(tw.cell(r,1).value) and present(tw.cell(r,th["AccountableOwnerConfirmed"]).value))
    evaluator_confirmed_count=sum(1 for r in range(6,49) if present(tw.cell(r,1).value) and present(tw.cell(r,th["IndependentEvaluatorConfirmed"]).value))
    cr_pending_count=sum(1 for r in range(6,49) if present(tw.cell(r,1).value) and tw.cell(r,th["RequiredCR"]).value=="PENDING_OWNER_DECISION")
    approval_not_approved_count=sum(1 for r in range(6,49) if present(tw.cell(r,1).value) and tw.cell(r,th["ApprovalStatus"]).value!="APPROVED")
    release_gate_status=("HOLD_OWNER_CR_APPROVAL" if wps_verified else "HOLD_OWNER_CR_APPROVAL_AND_WPS_REVIEW") if (owner_pending_count or evaluator_confirmed_count<43 or cr_pending_count or approval_not_approved_count or warnings) else "REVIEW_REQUIRED"
    summary={"kind":"summary","overall_status":overall,"release_gate_status":release_gate_status,
      "pending_owner_decisions":owner_pending_count,"confirmed_accountable_owners":owner_confirmed_count,
      "confirmed_independent_evaluators":evaluator_confirmed_count,"pending_cr_decisions":cr_pending_count,
      "not_approved_tasks":approval_not_approved_count,"source_file":xlsx.name,"source_sha256":digest,
      "source_size_bytes":size,"git_commit":commit,"counts":{"tasks":len(ids),"ev":len(evs),
      "cases":len(case_keys),"assertions":len(aids),"dod":len(dids),"raci_rows":len(raci),
      "checks":len(checks),"blockers":len(blockers),"errors":len(errors),"warnings_or_not_run":len(warnings)},
      "task_ids":sorted(ids),"new_task_ids":sorted(ids-old_tasks),"topological_order":topo,
      "pack_counts":dict(sorted(pc.items())),"sheet_summaries":sheet_summary,
      "raci_owner_schema_missing_fields":missing,"zip_member_count":len(members)}
    records.extend(checks); records.append(summary)
    stem=xlsx.name
    nd=outdir/(stem+".inspect.ndjson"); js=outdir/(stem+".inspect.json")
    md=outdir/(stem+".audit-report.md"); hs=outdir/(stem+".inspect.sha256")
    nd.write_text("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in records),encoding="utf-8")
    js.write_text(json.dumps({"summary":summary,"checks":checks},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    hs.write_text(f"{digest}  {stem}\n",encoding="utf-8")
    lines=["# V0.3 workbook automated audit report","",f"- Overall: **{overall}**",
      f"- Source SHA256: {digest}",f"- Source size: {size} bytes",f"- Git commit: {commit}",
      "", "## Extracted counts","",f"- Tasks: {len(ids)}",f"- EV rows: {len(evs)}",
      f"- Cases: {len(case_keys)}",f"- Assertions: {len(aids)}",f"- DoD rows: {len(dids)}",
      f"- RACI rows: {len(raci)}",f"- Confirmed accountable owners: {owner_confirmed_count}/43",
      f"- Pending owner decisions: {owner_pending_count}",f"- Confirmed independent evaluators: {evaluator_confirmed_count}/43",
      f"- Pending CR decisions: {cr_pending_count}",f"- Not-approved tasks: {approval_not_approved_count}/43",
      f"- Development release gate: {release_gate_status}","","## Gate summary","",
      f"- Blockers: {len(blockers)}",f"- Errors: {len(errors)}",f"- Warnings / NOT_RUN: {len(warnings)}",
      "","## Non-PASS findings",""]
    findings=[c for c in checks if c["status"] not in {"PASS","NOT_APPLICABLE"}]
    if findings:
        for c in findings:
            lines.append(f"- **{c['severity']} / {c['status']} / {c['check_id']}** — {c['message']}; observed={json.dumps(c['observed'],ensure_ascii=False)}")
    else: lines.append("- No static findings.")
    lines += ["","## Interpretation","",
      "A successful workflow means the audit ran and evidence files were generated. It does not mean the workbook is approved or Codex-ready. WPS desktop status is determined only by the supplied matching report; hosted Linux checks alone do not provide that evidence.",""]
    md.write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    print(f"NDJSON={nd}"); print(f"JSON={js}"); print(f"REPORT={md}"); print(f"SHA256={hs}")
    return 0

if __name__=="__main__":
    main()
