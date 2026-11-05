"""Run synthetic assertions, preserve old evidence, update additive manifests."""
from pathlib import Path
import datetime, hashlib, importlib, json, re, subprocess, sys
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]; SS=BASE.parents[1]/'00_权威合同_SingleSource'
sys.path.insert(0,str(SS))
import core_schemas as c
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

# Run one regression pass for both existing and new contract tests.
run=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(BASE/'tests'),'-p','test_*.py','-v'],
                   capture_output=True,text=True,encoding='utf-8',errors='replace')
log=run.stdout+run.stderr
(BASE/'tests/m08_test_results.txt').write_text(log,encoding='utf-8')
count=re.search(r'Ran (\d+) tests',log)
before=json.loads((BASE/'m08_原件保护_起始指纹.json').read_text(encoding='utf-8'))
allowed={str((SS/n).relative_to(ROOT)) for n in ['core_contracts.sql','core_schemas.py','core_contracts.schema.json','ownership_registry.json','contract_manifest.json']}
allowed|={str((BASE/n).relative_to(ROOT)) for n in ['验证记录与待审批事项.md','验证结果.json']}
# The bootstrap script was created by this task before it captured the baseline.
allowed.add(str((BASE/'build_m08_assets.py').relative_to(ROOT)))
checks=[]; changed=[]
for rel,original in before.items():
    current=ROOT/rel
    status='UNCHANGED' if current.is_file() and sha(current)==original else 'AUTHORIZED_INCREMENT' if rel in allowed else 'UNEXPECTED_CHANGE'
    checks.append(dict(path=rel,status=status,before_sha256=original,after_sha256=sha(current) if current.is_file() else None))
    if status=='UNEXPECTED_CHANGE':changed.append(rel)
dump(BASE/'m08_原件保护_核验结果.json',dict(status='PASS' if not changed else 'FAIL',checks=checks,unexpected_changes=changed))

sql=(SS/'core_contracts.sql').read_text(encoding='utf-8')
tables=re.findall(r'CREATE TABLE fm_v14\.(m08_[a-z0-9_]+)',sql)
ownership_path=SS/'ownership_registry.json'; ownership=json.loads(ownership_path.read_text(encoding='utf-8'))
for table in tables:
    if not any(o['object_name']==table for o in ownership['objects']):
        ownership['objects'].append(dict(object_name=table,module_owner='M08',formal_slice='M08_SAFETY_CANDIDATE',
          authoritative_write_owner='M08/EVALUATION' if table.startswith('m08_eval_') else 'M08/RULE_PUBLICATION',
          projection_writer='M08_TO_M02_PUBLISHER' if table=='m08_m02_freshness_bindings' else None,
          read_contract_owner='M08',migration_owner='M00 reviewed isolated candidate only',
          normative_status='OWNED_CANDIDATE',approval_status='NOT_APPROVED'))
dump(ownership_path,ownership)
manifest_path=SS/'contract_manifest.json'; manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
manifest['module_additions']={'M08':{'version':'M08-1.0-candidate.1','status':'S1_NOT_APPROVED',
  'synthetic_scope':'SYNTHETIC_DEV_SANDBOX_ONLY','production_enabled':False,'tables':tables}}
manifest['models']=sorted(set(manifest['models'])|{n for n,v in vars(c).items() if n.startswith('M08') and isinstance(v,type)})
files={x['path'] for x in manifest['files']}|{p.name for p in SS.glob('m08_*') if p.is_file()}
manifest['files']=[dict(path=name,bytes=(SS/name).stat().st_size,sha256=sha(SS/name)) for name in sorted(files)]
dump(manifest_path,manifest)

result=dict(baseline_release_ref=c.BASELINE_RELEASE,module_addition='M08-1.0-candidate.1',
  checked_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
  contract_tests={'status':'PASS' if run.returncode==0 else 'FAIL','count':int(count.group(1)) if count else None,'exit_code':run.returncode,
                  'log':'tests/m08_test_results.txt','scope':'synthetic reference and original contracts only'},
  original_protection={'status':'PASS' if not changed else 'FAIL','unexpected_changes':changed},
  schema={'status':'PASS' if c.export_json_schema()==json.loads((SS/'core_contracts.schema.json').read_text(encoding='utf-8')) else 'FAIL'},
  pg16={'status':'NOT_RUN','reason':'No available PG16/psql service. SQL text checks do not prove syntax, permissions, triggers or transactions.',
        'prepared_script':'tests/pg16_m08_regression.sql','assertions_prepared':9},
  production_implementation={'status':'NOT_IMPLEMENTED','ports':['M01/M02 authentication','M08 publisher/seal/signature','Atomic receipt/suspension/outbox','M17 review queue','M11 activation','Current rule revocation barrier']},
  clinical_approval={'status':'NOT_APPROVED','synthetic_pack_only':True},
  word_render={'status':'PENDING_VISUAL_REVIEW','standard_renderer':'NOT_AVAILABLE_BUNDLED_LIBREOFFICE_MISSING',
               'fallback':'Microsoft Word read-only PDF export plus pypdfium2 PNGs'},
  rule_counts={k:len(v) for k,v in json.loads((SS/'m08_synthetic_seed_rules.json').read_text(encoding='utf-8')).items() if isinstance(v,list)})
# Preserve a separately recorded visual review across pure rechecks of unchanged DOCX.
dest=BASE/'m08_验证结果.json'
doc=next(BASE.glob('04_M08*.docx'))
if dest.exists():
    prior=json.loads(dest.read_text(encoding='utf-8'))
    if prior.get('word_render',{}).get('docx_sha256')==sha(doc):result['word_render']=prior['word_render']
dump(dest,result)
global_path=BASE/'验证结果.json'; global_result=json.loads(global_path.read_text(encoding='utf-8'))
global_result['m08_addition']=result;dump(global_path,global_result)
record=BASE/'验证记录与待审批事项.md'; original=record.read_text(encoding='utf-8')
marker='\n<!-- BEGIN M08 ADDITION -->'
if marker in original:original=original[:original.index(marker)]
original+=f'''
<!-- BEGIN M08 ADDITION -->

## M08 V1.0候选增量验证 2026年11月2日

本节是新增证据，前述历史结果不覆盖、不升级。M08规则权威覆盖红旗、五类人群、DSSI、UL、动作前置、TTL与变化率；M02仍管事实，M17仍管审核，M11仍管激活。

本次合成合同回归共{result['contract_tests']['count']}项，退出码{run.returncode}。原41项回归包含在总数中；新增M08测试逐条覆盖20红旗、30 DSSI、七ADR、有值UL超限，并覆盖多标签、证据缺失、时间窗、生产隔离、资质及版本失配。日志为tests/m08_test_results.txt。完整断言范围见tests/test_m08_safety.py。

原件保护对照见m08_原件保护_核验结果.json，未授权变更数{len(changed)}。仅对用户指定SingleSource契约、同源Schema与Owner清单、manifest以及验证记录作授权增量，原规范Word、policy_candidates.json及原测试脚本保持原样。

PG16实际DDL、权限、并发、事务回滚及M17/M11端到端仍为NOT_RUN。新增tests/pg16_m08_regression.sql备妥9项数据库负向断言，但本轮没有运行数据库。Python和SQL字符串检查不能作为实库PASS。

Word标准渲染器缺少运行包LibreOffice；已采用本机Word隐藏只读导出和pypdfium2页图检查。最终页数、逐页检查状态及文档SHA256见m08_验证结果.json，未完成页图检查时保持PENDING_VISUAL_REVIEW。

新增待审批项为医学规则来源与严重度、五类人群阈值及专业角色地域资质、UL的DRIs地域和化学形式、动作资料前置矩阵、生产发布签名及封印Port、当前撤回高水位、回执和暂停事务、M17工单及M11激活适配器。所有合成种子enabled=false，生产默认拒绝，不能作为临床批准或生产上线证据。
'''
record.write_text(original,encoding='utf-8')
print(json.dumps({k:result[k] for k in ['contract_tests','original_protection','pg16','word_render']},ensure_ascii=False,indent=2))
if run.returncode or changed:sys.exit(1)
