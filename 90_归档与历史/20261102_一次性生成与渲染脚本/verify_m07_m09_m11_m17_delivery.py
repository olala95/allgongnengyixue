"""Reproducible synthetic regression and additive original-file audit."""
from pathlib import Path
import sys,json,re,hashlib,subprocess,datetime
B=Path(__file__).resolve().parent;ROOT=B.parents[1];SS=B.parents[1]/'00_权威合同_SingleSource';sys.path.insert(0,str(SS))
import core_schemas as c
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
subprocess.run([sys.executable,str(SS/'generate_contracts.py')],check=True)
run=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(B/'tests'),'-p','test_*.py','-v'],capture_output=True,text=True,encoding='utf-8',errors='replace')
log=run.stdout+run.stderr;(B/'tests/m07_m09_m11_m17_test_results.txt').write_text(log,encoding='utf-8');m=re.search(r'Ran (\d+) tests',log)
before=json.loads((B/'m07_m09_m11_m17_原件起始指纹.json').read_text(encoding='utf-8'))
allowed={str((SS/n).relative_to(ROOT)) for n in ['core_contracts.sql','core_schemas.py','core_contracts.schema.json','ownership_registry.json','contract_manifest.json']}
allowed|={str((B/n).relative_to(ROOT)) for n in ['验证记录与待审批事项.md','验证结果.json']}
checks=[]
for name,prior in before.items():
    p=ROOT/name;new=sha(p) if p.is_file() else None;checks.append(dict(path=name,before_sha256=prior,after_sha256=new,status='UNCHANGED' if prior==new else 'AUTHORIZED_INCREMENT' if name in allowed else 'UNEXPECTED_CHANGE'))
bad=[x['path'] for x in checks if x['status']=='UNEXPECTED_CHANGE'];dump(B/'m07_m09_m11_m17_原件保护核验.json',dict(status='FAIL' if bad else 'PASS',unexpected_changes=bad,checks=checks))
sql=(SS/'core_contracts.sql').read_text(encoding='utf-8');tables=sorted(set(re.findall(r'CREATE TABLE fm_v14\.((?:m07|m09|m11|m17)_[a-z0-9_]+)',sql)))
own=json.loads((SS/'ownership_registry.json').read_text(encoding='utf-8'))
for name in tables:
    if not any(x['object_name']==name for x in own['objects']):
        owner=name[:3].upper();own['objects'].append(dict(object_name=name,module_owner=owner,formal_slice=owner+'_CANDIDATE',authoritative_write_owner=owner,read_contract_owner=owner,migration_owner='M00 reviewed isolated candidate only',normative_status='OWNED_CANDIDATE',approval_status='NOT_APPROVED'))
dump(SS/'ownership_registry.json',own)
manifest=json.loads((SS/'contract_manifest.json').read_text(encoding='utf-8'))
manifest.setdefault('module_additions',{}).update({k:dict(version=k+'-1.0-candidate.1',status='S1_NOT_APPROVED',production_enabled=False) for k in ['M07','M09','M11','M17']})
manifest['models']=sorted(set(manifest['models'])|{k for k,v in vars(c).items() if isinstance(v,type) and (k.startswith(('M07','M09','M11','M17')) or k in ['SolverRequest','SolverSolution','HealthPlanVersion','TechVerificationReceipt','ProfessionalReviewDecision','ReviewWorkItem','K1ProductionGuardEvidence'])})
names={x['path'] for x in manifest['files']}|{'m07_m09_m11_m17_reference.py'}
manifest['files']=[dict(path=n,bytes=(SS/n).stat().st_size,sha256=sha(SS/n)) for n in sorted(names)];dump(SS/'contract_manifest.json',manifest)
out=dict(baseline_release_ref=c.BASELINE_RELEASE,module_additions=['M07','M09','M11','M17'],checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),contract_tests=dict(status='PASS' if run.returncode==0 else 'FAIL',count=int(m.group(1)) if m else None,log='tests/m07_m09_m11_m17_test_results.txt'),original_protection=dict(status='FAIL' if bad else 'PASS',unexpected_changes=bad),new_tables=tables,pg16=dict(status='NOT_RUN',reason='No PG16/psql service; no executed migration, SQL trigger, RLS or concurrency evidence.'),solver_backends=dict(status='NOT_RUN',reason='No installed MILP/CP-SAT backend; exhaustive synthetic fixture only, not an IIS implementation.'),clinical_approval='NOT_APPROVED',production_ports='NOT_IMPLEMENTED',word_render=dict(status='PENDING_VISUAL_REVIEW'))
prior=B/'m07_m09_m11_m17_验证结果.json'
if prior.exists():
    visual=json.loads(prior.read_text(encoding='utf-8')).get('word_render',{})
    if visual.get('status')=='PASS' and all(sha(B/x['file'])==x['docx_sha256'] for x in visual.get('documents',[])):out['word_render']=visual
dump(prior,out);globalfile=B/'验证结果.json';g=json.loads(globalfile.read_text(encoding='utf-8'));g['m07_m09_m11_m17_addition']=out;dump(globalfile,g)
record=B/'验证记录与待审批事项.md';text=record.read_text(encoding='utf-8');mark='\n<!-- BEGIN M07 M09 M11 M17 ADDITION -->'
if mark in text:text=text[:text.index(mark)]
text+=f'''{mark}

## M07 M09 M11 M17 V1.0候选增量验证

本轮统一契约回归{out['contract_tests']['count']}项，状态{out['contract_tests']['status']}。日志tests/m07_m09_m11_m17_test_results.txt。覆盖Decimal计算、保留率与出品率、批次时间窗、过敏与硬上限、配餐无解与超时区分、受控文字核验、八域清单、同版签核、授权变更和K1独立生产门禁。新增{len(tables)}张Owner表，Schema来自同一Python定义。原件保护异常{len(bad)}项；旧Word、旧种子、历史记录与日志不改写。

PG16 DDL/RLS/外键/触发器/事务并发为NOT_RUN；MILP IIS与CP-SAT不可满足核心的真实后端为NOT_RUN。本轮Python仅有小规模合成穷举夹具、输入契约和纯函数门禁，不能视为生产实现、独立服务部署证明或临床批准。真实资质验真、签名、完整依赖向量重验、监护权及跨Owner锁协议须由认证Port实施和集成验收。

用户本轮显式要求补齐M11/M17 Owner表，因而此前M03中的M11 PORT_ONLY_NO_M11_TABLE描述是当时阶段记录；不改旧交付，当前物理绑定见08号规格。CR-032/CR-033及生产医学策略继续OPEN_NOT_APPROVED。Word最终页数、逐页检查和文件指纹见m07_m09_m11_m17_验证结果.json；当前统一契约指纹见SingleSource/contract_manifest.json。
'''
record.write_text(text,encoding='utf-8');print(json.dumps(dict(tests=out['contract_tests'],new_table_count=len(tables),unexpected_changes=bad),ensure_ascii=False,indent=2))
if run.returncode:print(log[-6000:])
if run.returncode or bad:sys.exit(1)
