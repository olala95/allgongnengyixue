from pathlib import Path
from urllib.parse import unquote
import hashlib,importlib.util,json,re,subprocess,sys,unittest
from zipfile import ZipFile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐'
SS=OUT/'00_统一代码契约_SingleSource'
CACHE=ROOT/'99_审阅缓存/架构优化升级_20261102'
sys.path.insert(0,str(SS))
import core_schemas as c
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
protected=json.loads((CACHE/'protected_originals.json').read_text(encoding='utf-8'))
protection=[dict(path=p,before_sha256=h,after_sha256=sha(ROOT/p) if (ROOT/p).is_file() else None) for p,h in protected.items()]
assert all(r['before_sha256']==r['after_sha256'] for r in protection)
ledger=json.loads((OUT/'全文读取清单与源文件指纹.json').read_text(encoding='utf-8'))
assert all(sha(ROOT/f['path'])==f['sha256'] for f in ledger['files'])
(OUT/'原件保护核验.json').write_text(json.dumps({'status':'UNCHANGED','protected_files':len(protection),
 'all_read_sources_unchanged':True,'files':protection},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

run=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(OUT/'tests'),'-p','test_*.py','-v'],capture_output=True,text=True,encoding='utf-8')
test_log=run.stdout+run.stderr
(OUT/'tests/contract_test_results.txt').write_text(test_log,encoding='utf-8')
assert run.returncode==0,test_log
m=re.search(r'Ran (\d+) tests',test_log);assert m
schema=json.loads((SS/'core_contracts.schema.json').read_text(encoding='utf-8'))
assert schema==c.export_json_schema()
sql=(SS/'core_contracts.sql').read_text(encoding='utf-8')
sql_edges=json.loads(re.search(r"DECLARE edges jsonb:='([^']+)'::jsonb",sql).group(1))
assert sql_edges=={k:sorted(v) for k,v in c.PEV_EDGES.items()}
checks={
 'facts_and_hypotheses_separate': all('CREATE TABLE '+x in sql for x in ['m02_health_facts','m04_clinical_hypotheses']),
 'append_only_fact_trigger': 'FOREACH t IN ARRAY ARRAY[\'m02_health_facts\'' in sql and 'BEFORE UPDATE OR DELETE' in sql,
 'precise_same_subject_evidence_fk': 'REFERENCES m02_health_facts(tenant_id,fact_version_id,subject_person_id)' in sql,
 'current_version_filter': 'h.current_version_no=f.version_no' in sql,
 'conflict_and_ttl_gate': "f.freshness_state='FRESH'" in sql and "coalesce(d.outcome,'OPEN')<>'RESOLVED'" in sql,
 'rls_all_tables_loop': "c.relkind IN ('r','p')" in sql and 'FORCE ROW LEVEL SECURITY' in sql,
 'module_role_no_bypass': 'NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS' in sql,
 'scope_and_epoch_current': 'required_scope=ANY(c.consent_scope)' in sql and "current_setting('fm_v14.authorization_epoch',true)" in sql,
 'partition_global_identity_fk': 'FOREIGN KEY(tenant_id,event_id,occurred_at)' in sql,
 'inbox_global_dedupe': 'PRIMARY KEY(tenant_id,consumer,event_id)' in sql,
 'fact_outbox_audit_trigger': 'CREATE TRIGGER facts_outbox AFTER INSERT' in sql and 'INSERT INTO fm_v14.m00_audit_log' in sql,
 'integer_event_schema_sequence_trace': 'schema_version integer NOT NULL' in sql and 'sequence_no bigint NOT NULL' in sql and 'trace_id text NOT NULL' in sql,
 'synthetic_deployment_guard': '^fm_v14_synthetic_[a-z0-9_]+$' in sql,
 'monotone_budget_and_edges': 'Budget counters cannot roll back' in sql and 'Illegal PEV edge' in sql,
 'single_sql_attachment_source': '\\ir 00_统一代码契约_SingleSource/core_contracts.sql' in (OUT/'02_M02健康事实双时态与假设分表_DDL.sql').read_text(encoding='utf-8'),
}
assert all(checks.values()),checks
candidate=json.loads((SS/'policy_candidates.json').read_text(encoding='utf-8'))
assert all(p['enabled'] is False and p['approval_status']=='PROPOSED' for p in candidate['candidate_policies'])
registry=json.loads((SS/'ownership_registry.json').read_text(encoding='utf-8'))
for row in registry['objects']:
 if row['object_name']=='m02_health_facts':assert row['authoritative_write_owner']=='M02/FACT01'
 if row['object_name']=='m04_clinical_hypotheses':assert row['module_owner']=='M04'

link_errors=[];links=0
for p in OUT.rglob('*.md'):
 for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
  if '://' in target or target.startswith('#'):continue
  links+=1
  resolved=(p.parent/unquote(target.split('#')[0])).resolve()
  if not resolved.exists() and resolved!=(OUT/'验证结果.json').resolve():link_errors.append({'file':p.name,'target':target})
assert not link_errors,link_errors
docs=[]
for p in sorted(OUT.glob('0[123]_*.docx')):
 with ZipFile(p) as z:
  st=ET.fromstring(z.read('word/styles.xml'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
  assert not st.findall('.//w:pBdr',ns),'Title/paragraph borders reintroduced'
  body=ET.fromstring(z.read('word/document.xml'))
  assert body.findall('.//w:t',ns)
 docs.append({'path':p.name,'sha256':sha(p)})
assert len(docs)==3
source_part_gaps=[]
for f in ledger['files']:
 if not f['path'].endswith('.docx'):continue
 text=(CACHE/(f['id']+'.txt')).read_text(encoding='utf-8')
 with ZipFile(ROOT/f['path']) as z:
  xml=ET.fromstring(z.read('word/document.xml'))
  missing=[e.text for e in xml.iter() if e.tag.endswith('}t') and e.text and e.text not in text]
  if missing:source_part_gaps.append({'source':f['id'],'missing_runs':len(missing)})
assert not source_part_gaps,source_part_gaps
report={'date':'2026-11-02','candidate_status':'S1_NOT_APPROVED','read_sources':ledger['source_files'],
 'read_characters':ledger['source_characters'],'original_protection':'UNCHANGED','protected_files':len(protection),
 'python_version':sys.version.split()[0],'pydantic_version':__import__('pydantic').__version__,
 'contract_tests':{'status':'PASS','tests_run':int(m.group(1)),'exit_code':run.returncode},
 'static_contract_checks':{'status':'PASS','checks':checks},
 'source_word_body_run_coverage':'COMPLETE_IN_EXTRACTS','navigation_links':links,'missing_links':link_errors,
 'docx_outputs':docs,'visual_review':{'renderer':'Microsoft Word PDF export + pypdfium2',
 'canonical_renderer_attempt':'FAILED_MISSING_LIBREOFFICE_ON_WINDOWS','pages':[7,7,6],
 'all_20_pages_visually_inspected':True},
 'sql_parser_and_pg_execution':'NOT_RUN','pg16_integration':'NOT_RUN','retrieval_extensions':'NOT_RUN',
 'concurrency_and_outbound_revoke_race':'NOT_RUN','model_worker_sse_and_e2e':'NOT_RUN','ttft_and_revoke_latency':'NOT_RUN',
 'reason':'No PostgreSQL/psql service available; Docker Desktop Linux engine not running. No production connection attempted.'}
(OUT/'验证结果.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert (OUT/'验证结果.json').is_file()
manifest={'baseline_release_ref':c.BASELINE_RELEASE,'contract_version':c.CONTRACT_VERSION,'status':'PROPOSED_NOT_APPROVED',
 'sources':{'CR-FACT01-032':'OPEN_NOT_APPROVED','CR-M01-033':'OPEN_NOT_APPROVED'},
 'models':sorted(schema['$defs']),
 'field_mapping':'identity_field_crosswalk.json','ownership':'ownership_registry.json',
 'sql_scope':'new fm_v14_synthetic_* DB and fm_v14 schema only',
 'files':[{'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(SS.iterdir())
          if p.is_file() and p.name!='contract_manifest.json']}
(SS/'contract_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ('docx_outputs','static_contract_checks','reason')},ensure_ascii=False))
