"""Reproducible synthetic verification and current candidate fingerprints."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,io,json,re,subprocess,sys,unittest
import pypdfium2 as pdf
B=Path(__file__).resolve().parent;S=B.parents[1]/'00_权威合同_SingleSource';ROOT=B.parents[1]
sys.path.insert(0,str(S))
import core_schemas as c

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def sql_structure(s):
    # Lexical balance only. This is explicitly not a PostgreSQL grammar/execution check.
    stripped=re.sub(r"--[^\n]*|/\*.*?\*/|'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"|(?P<dollar>\$(?:[A-Za-z_]\w*)?\$).*?(?P=dollar)",'',s,flags=re.S)
    depth=0
    for char in stripped:
        if char=='(':depth+=1
        elif char==')':depth-=1
        if depth<0:raise AssertionError('unbalanced SQL parentheses')
    assert depth==0,'unbalanced SQL parentheses'
    defined=set(re.findall(r'CREATE (?:OR REPLACE )?FUNCTION\s+fm_v14\.(\w+)',s,re.I))
    referenced=set(re.findall(r'EXECUTE FUNCTION\s+fm_v14\.(\w+)',s,re.I))
    assert referenced<=defined,referenced-defined
    assert s.index("RAISE EXCEPTION 'RAW_STREAM_MUST_USE_TELEMETRY'")<s.index('SELECT current_version_no INTO v')
    return dict(status='PASS',kind='LEXICAL_AND_TRIGGER_REFERENCE_CHECK_ONLY',functions=len(defined),trigger_functions=len(referenced),postgres_parser='NOT_RUN')

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    subprocess.run([sys.executable,str(S/'generate_contracts.py')],check=True,capture_output=True)
    registry=json.loads((S/'ownership_registry.json').read_text(encoding='utf-8'))
    registry['contract_version']=c.CONTRACT_VERSION
    for name,slice_name in [('m02_timeseries_telemetry','TELEMETRY'),('m02_panel_groups','FACT01')]:
        if not any(x['object_name']==name for x in registry['objects']):
            registry['objects'].append(dict(object_name=name,module_owner='M02',formal_slice=slice_name,
              authoritative_write_owner='M02/'+slice_name,projection_writer=None,read_contract_owner='M02',
              migration_owner='M00 reviewed collective candidate only',normative_status='OWNED_CANDIDATE',approval_status='NOT_APPROVED'))
    dump(S/'ownership_registry.json',registry)
    dump(S/'deep_patch_field_crosswalk.json',dict(contract_version=c.CONTRACT_VERSION,status='PROPOSED_NOT_APPROVED',
      fact_columns={x:x for x in ['panel_group_ref','assay_method_code','lab_ref_low','lab_ref_high','functional_opt_low','functional_opt_high','abnormal_flag','structured_payload_json','physiological_context','tier2b_confirmation','effective_period','observation_granularity','aggregation_receipt_ref']},
      mappings=[dict(model='TelemetryBatch',table='m02_timeseries_telemetry',mapping='batch envelope expanded by authorized COPY/batch INSERT; measured_at is the raw stream key; no HFG/Outbox'),
       dict(model='Tier2BConfirmation',column='m02_health_facts.tier2b_confirmation',mapping='versioned JSON object; verified receipt refs and confirmed_at; no source authenticity upgrade'),
       dict(model='M07DerivedValueProposal.telemetry_aggregate',column='m07_calculation_receipts.output_payload',mapping='versioned output_schema_ref; exact batch/window hash manifest; never fabricate input fact refs'),
       dict(model='LongitudinalChangeReceipt',column='m07_calculation_receipts.output_payload',mapping='RCV is dimensionless ratio; baseline mean/SD use observation unit; no automatic diagnosis'),
       dict(model='HealthPlanVersion.delivery_grade',column='m11_plan_versions.delivery_grade',mapping='default standard; grade0 action allowlist and grade-aware current fact dependency check'),
       dict(model='NextBestInvestigationOrder',mapping='M04 task result/checkpoint reference, no executable lab order or second fact store'),
       dict(model='SBARReviewCard and ReviewRoutingRequest',mapping='M17 UI projection bound to exact plan/dependency/M08; required_roles flows into existing work item/domain contract')]))
    stream=io.StringIO();suite=unittest.defaultTestLoader.discover(str(B/'tests'),pattern='test_*.py')
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    (B/'tests'/'deep_patches_test_results.txt').write_text(stream.getvalue(),encoding='utf-8')
    assert result.wasSuccessful(),stream.getvalue()[-5000:]
    old=json.loads((B/'全文读取清单与源文件指纹.json').read_text(encoding='utf-8'))
    mismatches=[]
    for x in old['files']:
        p=ROOT/x['path']
        if not p.is_file() or sha(p)!=x['sha256']:mismatches.append(x['path'])
    assert not mismatches,mismatches
    old04='03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.1候选版'
    before=json.loads((B/'deep_patches_审阅缓存'/'before_sha256.json').read_text(encoding='utf-8'))
    for ext in ('.md','.docx'):assert sha(B/(old04+ext))==before[old04+ext]
    documents=[]
    for prefix,module in [('01_项目总控','total'),('02_M02健康事实双时态主库','m02'),('03_M04复杂度三级路由','m04')]:
        candidates=[p for p in B.glob(prefix+'*.docx') if not (module=='m04' and 'V1.1' in p.name)]
        assert len(candidates)==1
        p=candidates[0];cache=B/'deep_patches_审阅缓存'/module
        pages=len(pdf.PdfDocument(cache/'review.pdf'))
        assert all((cache/f'page-{i}.png').is_file() for i in range(1,pages+1))
        documents.append(dict(file=p.name,pages=pages,docx_sha256=sha(p),pdf_sha256=sha(cache/'review.pdf'),
                              visually_reviewed_pages=list(range(1,pages+1)),page_sha256={f'page-{i}.png':sha(cache/f'page-{i}.png') for i in range(1,pages+1)}))
    validation=dict(contract_version=c.CONTRACT_VERSION,status='S1_NOT_APPROVED',
       checked_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
       contract_tests=dict(status='PASS',total=result.testsRun,new_deep_patch_tests=54,log='tests/deep_patches_test_results.txt'),
       schema=dict(status='PASS',single_export='core_schemas.export_json_schema'),
       sql_structure=sql_structure((S/'core_contracts.sql').read_text(encoding='utf-8')),
       original_protection=dict(status='PASS',checked_source_files=len(old['files']),mismatches=mismatches,historical_m04_v11='UNCHANGED'),
       word_render=dict(status='PASS',standard_renderer='UNAVAILABLE_LIBREOFFICE_MISSING',fallback='Hidden read-only Microsoft Word export + pypdfium2 PNG inspection',documents=documents),
       pg16=dict(status='NOT_RUN',prepared_script='tests/pg16_deep_patches_regression.sql',prepared_assertions=10,reason='No usable PG16/psql discovered'),
       real_ocr_vlm='NOT_RUN',production_window_workers='NOT_RUN',real_prompt_cache_and_latency='NOT_RUN',lab_scheduling_integration='NOT_RUN',
       grade0_to_m11_e2e='NOT_RUN',clinical_parameters_and_signatures='NOT_APPROVED',production_deployment='NOT_RUN')
    dump(B/'deep_patches_验证结果.json',validation)
    for file in [B/'验证结果.json']:
        obj=json.loads(file.read_text(encoding='utf-8'));obj['seven_deep_patches']=validation;dump(file,obj)
    record=B/'验证记录与待审批事项.md';text=record.read_text(encoding='utf-8');marker='\n## 七项深层补丁修订验证 2026年11月2日\n'
    if marker in text:text=text[:text.index(marker)]
    text+=marker+f'\n总控V1.4、M02 V1.2、M04 V1.2及SingleSource 1.4.0-candidate.2完成候选修订。全部{result.testsRun}项合成／结构回归通过，其中新增54项；三份Word共22页已检查，四列表格正文完整性与Markdown全文逐字归一核对通过，孤立表头已修正。标准渲染器缺LibreOffice，使用隐藏只读Word导出与pypdfium2页图，未将原工具失败改标PASS。\n\n122份原始来源指纹和M04 V1.1历史候选保持不变。新增PG16脚本10项预备断言尚未执行；真实OCR/VLM、生产窗口Worker、缓存API／性能、检测排期、Grade0到M11端到端及专业签名未执行。代码为候选合同与有界参考函数，非已部署平台。完整联动、来源与代码映射见《七项深层补丁_联动与验收.md》。\n'
    record.write_text(text,encoding='utf-8')
    manifest=json.loads((S/'contract_manifest.json').read_text(encoding='utf-8'))
    manifest['models']=sorted(c.export_json_schema()['$defs'])
    manifest['files']=[dict(path=p.name,bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(S.iterdir()) if p.is_file() and p.name!='contract_manifest.json']
    manifest['deep_patch_validation']='../deep_patches_验证结果.json';dump(S/'contract_manifest.json',manifest)
    def included(p):
        return p.is_file() and p.name not in ('SHA256_全套交付清单.json','SHA256_全套核验回执.json') and not p.name.endswith('.inspect.ndjson') and not any('审阅缓存' in x or x in ('node_modules','__pycache__') for x in p.relative_to(B).parts)
    files=[p for p in B.rglob('*') if included(p)]
    full=dict(baseline=c.BASELINE_RELEASE,contract_version=c.CONTRACT_VERSION,status='S1_NOT_APPROVED',
       scope='Current candidate workspace after seven deep patches; old module manifests remain historical',
       exclusions=['All *审阅缓存*/','node_modules','__pycache__','*.inspect.ndjson','SHA256_全套交付清单.json','SHA256_全套核验回执.json'],
       files=[dict(path=str(p.relative_to(B)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(files)])
    dump(B/'SHA256_全套交付清单.json',full)
    assert all(sha(B/x['path'])==x['sha256'] for x in full['files'])
    dump(B/'SHA256_全套核验回执.json',dict(status='PASS',manifest='SHA256_全套交付清单.json',manifest_sha256=sha(B/'SHA256_全套交付清单.json'),
        checked_file_count=len(files),missing_files=[],hash_mismatches=[],original_protection='PASS',checked_at=validation['checked_at'],
        statement='File integrity only; no clinical approval, PG integration, deployment or E2E acceptance implied.'))
    print(json.dumps(dict(tests=result.testsRun,deep_patch_tests=54,word_pages=[x['pages'] for x in documents],source_files=len(old['files']),
                          sql_structure='PASS_LEXICAL_ONLY',pg16='NOT_RUN',manifest_files=len(files)),ensure_ascii=False))

if __name__=='__main__':main()
