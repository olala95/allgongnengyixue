from __future__ import annotations
import argparse,csv,hashlib,json,re
from pathlib import Path
from collections import Counter

def find_repo_root(start):
 for p in (start,*start.parents):
  if (p/"00_权威合同_SingleSource").is_dir(): return p
 raise SystemExit("repository root not found")
def balanced_end(sql,opening):
 depth=0; single=False; double=False; i=opening
 while i<len(sql):
  c=sql[i]
  if single:
   if c=="'" and i+1<len(sql) and sql[i+1]=="'": i+=2; continue
   if c=="'": single=False
  elif double:
   if c=='"' and i+1<len(sql) and sql[i+1]=='"': i+=2; continue
   if c=='"': double=False
  elif c=="'": single=True
  elif c=='"': double=True
  elif c=="(": depth+=1
  elif c==")":
   depth-=1
   if depth==0: return i
  i+=1
 raise ValueError("unbalanced CREATE TABLE")
def split_top(body):
 out=[]; start=0; depth=0; single=False; double=False; i=0
 while i<len(body):
  c=body[i]
  if single:
   if c=="'" and i+1<len(body) and body[i+1]=="'": i+=2; continue
   if c=="'": single=False
  elif double:
   if c=='"' and i+1<len(body) and body[i+1]=='"': i+=2; continue
   if c=='"': double=False
  elif c=="'": single=True
  elif c=='"': double=True
  elif c=="(": depth+=1
  elif c==")": depth-=1
  elif c=="," and depth==0: out.append(body[start:i]); start=i+1
  i+=1
 out.append(body[start:]); return out
def parse_tables(sql):
 tables={}
 pat=re.compile(r"CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?\s+(?:(?:fm_v14)\.)?([A-Za-z_][A-Za-z0-9_]*)\s*\(",re.I)
 for m in pat.finditer(sql):
  op=m.end()-1; cl=balanced_end(sql,op); cols={}
  for item in split_top(sql[op+1:cl]):
   line=re.sub(r"--[^\n]*","",item).strip()
   if not line or re.match(r"^(CONSTRAINT|PRIMARY|UNIQUE|FOREIGN|CHECK|EXCLUDE)\b",line,re.I): continue
   cm=re.match(r'^"?([A-Za-z_][A-Za-z0-9_]*)"?\s+([A-Za-z][A-Za-z0-9_ ]*(?:\([^)]*\))?(?:\[\])?)',line)
   if cm:
    declared=re.sub(r"\s+"," ",cm.group(2).strip().lower())
    cols[cm.group(1)]=re.split(r"\s+(?=not\b|null\b|default\b|check\b|references\b|primary\b|unique\b|generated\b|collate\b)",declared,maxsplit=1)[0]
  tables[m.group(1)]=cols
 return tables
def expected_type(x):
 def atom(value):
  value=value.strip().lower()
  if "uuid" in value:return "uuid"
  if "timestamp" in value or "timestamptz" in value:return "timestamp"
  if value=="date":return "date"
  if "json" in value or value in {"object","array","dict"}:return "json"
  if "decimal" in value or "numeric" in value or value in {"number","float"}:return "numeric"
  if value in {"integer","int","bigint","smallint"}:return "integer"
  if value in {"boolean","bool"}:return "boolean"
  if value=="actorref":return "json"
  if value in {"string","text","code","enum","hex64","opaque_ref","opaquevalue"}:return "text"
  return "unknown"
 return {normalized for normalized in (atom(part) for part in re.split(r"\s*(?:/|\||,)\s*",x)) if normalized!="unknown"}
def actual_type(x):
 x=x.lower()
 if x=="uuid":return "uuid"
 if x.startswith("timestamp"):return "timestamp"
 if x=="date":return "date"
 if x in {"json","jsonb"}:return "json"
 if x.startswith(("numeric","decimal","real","double precision")):return "numeric"
 if x in {"integer","int","bigint","smallint"}:return "integer"
 if x in {"boolean","bool"}:return "boolean"
 if x=="text" or x.startswith(("varchar","character varying","character")):return "text"
 if x=="bytea":return "bytes"
 return "unknown"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--output"); ap.add_argument("--strict",action="store_true"); args=ap.parse_args()
 package=Path(__file__).resolve().parent; repo=find_repo_root(package)
 cross=package/"tests"/"fact01_05_field_crosswalk.csv"
 core=repo/"00_权威合同_SingleSource"/"core_contracts.sql"
 candidate=package/"tests"/"gdec04_candidate_schema.sql"
 with cross.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
 baseline=parse_tables(core.read_text(encoding="utf-8")); proposed=parse_tables(candidate.read_text(encoding="utf-8"))
 counts=Counter(); mismatches=[]; fields=[]
 for row in rows:
  mapping=row["physical_column_mapping"].strip(); refs=[]
  if mapping.startswith("NOT_MAPPED"): category="NOT_MAPPED"
  elif mapping.startswith("NONE"): category="RESERVED_NONE"
  else:
   pairs=re.findall(r"(?:fm_v14\.)?([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)",mapping); states=[]
   for table,column in pairs:
    bt=baseline.get(table,{}).get(column); ct=proposed.get(table,{}).get(column)
    if bt is not None: state,actual="BASELINE",bt
    elif ct is not None: state,actual="CANDIDATE_ONLY",ct
    elif table in baseline or table in proposed: state,actual="COLUMN_MISSING",None
    else: state,actual="TABLE_MISSING",None
    projection=re.search(re.escape(table)+r'\.'+re.escape(column)+r"\s*->\s*'([^']+)'",mapping)
    refs.append({"table":table,"column":column,"state":state,"baseline_type":bt,"candidate_type":ct,
                 "json_member_projection":projection.group(1) if projection else None}); states.append(state)
    exp,act=expected_type(row["type"]),actual_type(actual) if actual else "unknown"
    if actual and exp and act!="unknown" and act not in exp and not (act=="json" and projection):
     mismatches.append({"field":row["subdomain"]+"/"+row["object"]+"."+row["field"],"expected":row["type"],"actual":actual,"table":table,"column":column})
   if not pairs: category="UNPARSED_MAPPING"
   elif "TABLE_MISSING" in states or "COLUMN_MISSING" in states: category="MISSING_PHYSICAL_REFERENCE"
   elif set(states)=={"BASELINE"}: category="BASELINE_PHYSICAL"
   elif set(states)=={"CANDIDATE_ONLY"}: category="CANDIDATE_ONLY_PHYSICAL"
   else: category="MIXED_BASELINE_AND_CANDIDATE"
  counts[category]+=1
  fields.append({"subdomain":row["subdomain"],"object":row["object"],"field":row["field"],"declared_type":row["type"],"physical_status":category,"mapping":mapping,"references":refs})
 result={"status":"AUDIT_ONLY_NOT_APPROVAL","crosswalk_rows":len(rows),
  "declared_mapped_rows":sum(not r["physical_column_mapping"].startswith(("NOT_MAPPED","NONE")) for r in rows),
  "not_mapped_rows":sum(r["physical_column_mapping"].startswith("NOT_MAPPED") for r in rows),
  "reserved_none_rows":sum(r["physical_column_mapping"].startswith("NONE") for r in rows),
  "physical_status_counts":dict(counts),"type_mismatch_count":len(mismatches),"type_mismatches":mismatches,
  "source_hashes":{"core_contracts.sql":digest(core),"gdec04_candidate_schema.sql":digest(candidate),"fact01_05_field_crosswalk.csv":digest(cross)},
  "fields":fields}
 encoded=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
 if args.output:
  out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(encoded,encoding="utf-8")
 print(encoded,end="")
 if args.strict and (counts["MISSING_PHYSICAL_REFERENCE"] or counts["UNPARSED_MAPPING"] or mismatches): raise SystemExit(1)
if __name__=="__main__":main()

