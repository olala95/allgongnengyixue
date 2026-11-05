"""Generate source map, regress all contracts and record additive audit evidence."""
from pathlib import Path
import datetime,hashlib,json,re,subprocess,sys
B=Path(__file__).resolve().parent;ROOT=B.parents[1];SS=B.parents[1]/'00_权威合同_SingleSource';sys.path.insert(0,str(SS))
import core_schemas as c
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
fieldmap=dict(mapping_release_ref='M03-FIELD-MAP-1.0-CANDIDATE',baseline_release_ref=c.BASELINE_RELEASE,
 cr032_status='OPEN_NOT_APPROVED',cr033_status='OPEN_NOT_APPROVED',
 fields=[dict(field_code=k,source_owner=v[0],source_field_path=v[1],
  physical_mapping_state='PORT_ONLY_NO_M11_TABLE' if v[0]=='M11' else 'CANDIDATE_FIELD_MAPPING',
  transform_code='AGE_COMPLETED_YEARS_V1' if k=='age_years' else 'REFERENCE_SET' if k.endswith('_refs') else 'IDENTITY',
  writable_via_m03=False,requires_current_guard=True) for k,v in c.M03_FIELD_SOURCES.items()],
 unresolved_fields=['display_name','contact','M01 GuardianQualification exact legacy columns','M03 communication preferences dictionary','PersonStateSnapshot'],
 forbidden_sources=['m04_clinical_hypotheses','m16_kg_nodes','m16_kg_edges','LLM_SUMMARY_AS_FACT'])
dump(SS/'m03_projection_field_map.json',fieldmap)
if '--map-only' in sys.argv:sys.exit(0)
run=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(B/'tests'),'-p','test_*.py','-v'],capture_output=True,text=True,encoding='utf-8',errors='replace')
log=run.stdout+run.stderr;(B/'tests/m16_m03_test_results.txt').write_text(log,encoding='utf-8')
match=re.search(r'Ran (\d+) tests',log)
before=json.loads((B/'m16_m03_原件起始指纹.json').read_text(encoding='utf-8'))
allowed={str((SS/n).relative_to(ROOT)) for n in ['core_contracts.sql','core_schemas.py','core_contracts.schema.json','ownership_registry.json','contract_manifest.json']}
allowed|={str((B/n).relative_to(ROOT)) for n in ['验证记录与待审批事项.md','验证结果.json']}
checks=[]
for name,prior in before.items():
    p=ROOT/name;new=sha(p) if p.is_file() else None
    checks.append(dict(path=name,before_sha256=prior,after_sha256=new,status='UNCHANGED' if prior==new else 'AUTHORIZED_INCREMENT' if name in allowed else 'UNEXPECTED_CHANGE'))
bad=[x['path'] for x in checks if x['status']=='UNEXPECTED_CHANGE']
dump(B/'m16_m03_原件保护核验.json',dict(status='PASS' if not bad else 'FAIL',unexpected_changes=bad,checks=checks))
sql=(SS/'core_contracts.sql').read_text(encoding='utf-8')
newtables=re.findall(r'CREATE TABLE fm_v14\.((?:m16|m04_pathway)_[a-z0-9_]+)',sql+(SS/'m16_retrieval_extensions.sql').read_text(encoding='utf-8'))
ownership_file=SS/'ownership_registry.json';own=json.loads(ownership_file.read_text(encoding='utf-8'))
for name in newtables+['m03_person_profile_base','m03_current_trend_points','m16_rag_eligible_chunks','m16_kg_nodes_legacy_projection','m16_kg_edges_legacy_projection']:
    if not any(x['object_name']==name for x in own['objects']):
        module='M04' if name.startswith('m04_') else 'M03' if name.startswith('m03_') else 'M16'
        projection=name.startswith('m03_') or name in ('m16_rag_eligible_chunks','m16_kg_nodes_legacy_projection','m16_kg_edges_legacy_projection')
        own['objects'].append(dict(object_name=name,module_owner=module,formal_slice=module+'_CANDIDATE',
          authoritative_write_owner=None if projection else module,projection_writer='REBUILD_FROM_OWNER_READ_PORTS' if projection else None,
          read_contract_owner=module,migration_owner='M00 reviewed isolated candidate only',normative_status='READ_PROJECTION_NO_SECOND_AUTHORITY' if projection else 'OWNED_CANDIDATE',approval_status='NOT_APPROVED'))
dump(ownership_file,own)
manifest_file=SS/'contract_manifest.json';manifest=json.loads(manifest_file.read_text(encoding='utf-8'))
manifest.setdefault('module_additions',{}).update(dict(M16={'version':'M16-1.0-candidate.1','status':'S1_NOT_APPROVED','production_enabled':False},
 M03={'version':'M03-1.0-candidate.1','status':'S1_NOT_APPROVED','authority':'READ_PROJECTION_ONLY'}))
manifest['models']=sorted(set(manifest['models'])|{k for k,v in vars(c).items() if k.startswith(('M16','M03','M04Pathway','M07Pathway')) and isinstance(v,type)})
names={x['path'] for x in manifest['files']}|{p.name for p in SS.glob('m16_*') if p.is_file()}|{'m03_projection_field_map.json'}
manifest['files']=[dict(path=n,bytes=(SS/n).stat().st_size,sha256=sha(SS/n)) for n in sorted(names)]
dump(manifest_file,manifest)
seed=json.loads((SS/'m16_synthetic_pathway_seed.json').read_text(encoding='utf-8'))
result=dict(baseline_release_ref=c.BASELINE_RELEASE,module_additions=['M16-1.0-candidate.1','M03-1.0-candidate.1'],
 checked_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
 contract_tests=dict(status='PASS' if run.returncode==0 else 'FAIL',count=int(match.group(1)) if match else None,exit_code=run.returncode,log='tests/m16_m03_test_results.txt'),
 original_protection=dict(status='PASS' if not bad else 'FAIL',unexpected_changes=bad),
 seed=dict(pathways=len(seed['pathways']),nodes=len(seed['nodes']),edges=len(seed['edges']),m08_pending_bindings=len(seed['m08_safety_bindings']),enabled=False),
 pg16=dict(status='NOT_RUN',reason='No available PG16/psql service; no DDL, query plan, extension, RLS or performance execution evidence.'),
 clinical_approval='NOT_APPROVED',production_ports='NOT_IMPLEMENTED',
 word_render={'status':'PENDING_VISUAL_REVIEW','method':'Bundled renderer unavailable without LibreOffice; use hidden read-only Word export then PNG inspection.'})
prior_file=B/'m16_m03_验证结果.json'
if prior_file.exists():
    prior=json.loads(prior_file.read_text(encoding='utf-8'))
    visual=prior.get('word_render',{})
    if visual.get('status')=='PASS' and all((B/p['file']).is_file() and sha(B/p['file'])==p['docx_sha256'] for p in visual.get('documents',[])):
        result['word_render']=visual
dump(prior_file,result)
global_file=B/'验证结果.json';global_json=json.loads(global_file.read_text(encoding='utf-8'));global_json['m16_m03_addition']=result;dump(global_file,global_json)
record=B/'验证记录与待审批事项.md';text=record.read_text(encoding='utf-8');marker='\n<!-- BEGIN M16 M03 ADDITION -->'
if marker in text:text=text[:text.index(marker)]
text+=f'''
<!-- BEGIN M16 M03 ADDITION -->

## M16与M03 V1.0候选增量验证 2026年11月2日

统一契约回归共{result['contract_tests']['count']}项，退出码{run.returncode}；保留原M08及更早的测试和历史日志，新增日志为tests/m16_m03_test_results.txt。新测试覆盖六大通路节点/边Schema、发布隔离、上下游路径和循环/预算、十步状态门禁、隔离区不得进入RAG、精确白名单、M07比值、单一轻度异常不得高置信、M03字段Owner和双时态趋势。原件核验异常数{len(bad)}，见m16_m03_原件保护核验.json。

种子包含六个体系、{len(seed['nodes'])}节点、{len(seed['edges'])}边；仅合成开发夹具，enabled=false。三个M08专用安全绑定仍待新发布，缺规则不能由M16自行补值；本轮未修改M08种子或原Word。M03只建security_invoker读视图，不建PersonStateSnapshot、第二事实库或M11计划表。

真实PG16 DDL、扩展安装与版本组合、CTE EXPLAIN/超时/RLS、HNSW与词法索引、中文分词、发布/撤回并发、M17专业审核和M11端到端均NOT_RUN。合成Python检查不能写成数据库或临床PASS。Word最终逐页检查与hash见m16_m03_验证结果.json。

原M08交付清单是其历史时点指纹；本轮统一契约的新指纹在当前SingleSource/contract_manifest.json及m16_m03_delivery_manifest.json中。原有CR-032、CR-033保持OPEN_NOT_APPROVED，原字段未批项、医学阈值、来源版本和独立审核未代签。
'''
record.write_text(text,encoding='utf-8')
print(json.dumps(dict(tests=result['contract_tests'],original_protection=result['original_protection'],seed=result['seed']),ensure_ascii=False,indent=2))
if run.returncode:
    print(log[-7000:]);sys.exit(run.returncode)
if bad:sys.exit(1)
