from pathlib import Path
import hashlib,json,re,shutil
ROOT=Path('D:/功能医学agent');B=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐';O=B/'pack00_执行回执_20261102'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    result=json.loads((O/'pack00_execution_receipt.json').read_text(encoding='utf-8'))
    assert (result['L0_STATIC'],result['L1_PG16'],result['L2_E2E'])==('FAIL','NOT_RUN','NOT_RUN')
    assert len(result['evidence_rows'])==9 and all(x['execution_status']!='PASS' for x in result['evidence_rows'] if x['layer']!='L0_STATIC')
    assert result['pack01_release']=='HOLD' and result['independent_release']['signature'] is None
    for x in result['commands']:assert sha(O/x['log'])==x['log_sha256']
    delivery=json.loads((O/'pack00_delivery_manifest.json').read_text(encoding='utf-8'))
    assert all(sha(O/x['path'])==x['sha256'] for x in delivery['files'])
    assert all(sha(B/x['path'])==x['sha256'] for x in delivery['contracts'])
    original=json.loads((B/'全文读取清单与源文件指纹.json').read_text(encoding='utf-8'))
    assert all(sha(ROOT/x['path'])==x['sha256'] for x in original['files'])
    for p in O.glob('*.md'):assert b'\r' not in p.read_bytes().replace(b'\r\n',b''),p
    previous=B/'验证结果.json';g=json.loads(previous.read_text(encoding='utf-8'))
    g['pack00_execution']=dict(status='HOLD',L0_STATIC='FAIL',L1_PG16='NOT_RUN',L2_E2E='NOT_RUN',receipt=str((O/'pack00_execution_receipt.json').relative_to(B)),
       receipt_sha256=sha(O/'pack00_execution_receipt.json'),source_protection='PASS',pg_collected=7,pg_executed=0)
    dump(previous,g)
    p=B/'验证记录与待审批事项.md';s=p.read_text(encoding='utf-8');marker='\n## Pack0真实只读盘点与执行回执 2026年11月2日\n'
    if marker in s:s=s[:s.index(marker)]
    s+=marker+'\n指定DEV03归档已在99_审阅缓存/code_workspace_dev03独立展开，源码46文件及ZIP不变；真实head m00_0001，pytest收集56项含7项PG。L0部分通过（19项离线子集、9项门禁配置、6项脚本目标保护），但原源码Ruff9项失败，完整非PG在Windows socketpair处超时，整体L0 FAIL。Docker服务Stopped且测试目标未配置；L1/L2、迁移往返和CI NOT_RUN。EV-001至009配套JSON回执已生成，原Excel不改写，Pack0/Pack1保持HOLD。G-EVAL-01解除指定DEV03后端路径未知；02/03/04仅登记合成沙箱规范，未宣称实现或独立批准。生产激活守卫SQL哈希与前轮manifest一致。详见pack00_执行回执_20261102。\n'
    p.write_text(s,encoding='utf-8')
    before=O/'metadata_before'
    for name in ('SHA256_全套交付清单.json','SHA256_全套核验回执.json'):
        target=before/(name+'.before')
        if not target.exists():shutil.copy2(B/name,target)
    exclude={'SHA256_全套交付清单.json','SHA256_全套核验回执.json'}
    files=[p for p in B.rglob('*') if p.is_file() and p.name not in exclude and not p.name.endswith('.inspect.ndjson') and
           not any('审阅缓存' in x or x in ('node_modules','__pycache__','pytest_cache') for x in p.relative_to(B).parts)]
    manifest=dict(baseline='ARCH-20261102-V1.4-CANDIDATE',contract_version='1.4.0-candidate.2',status='S1_NOT_APPROVED',
      scope='Current candidate workspace including Pack0 actual FAIL/NOT_RUN evidence; fingerprint integrity does not grant release',
      exclusions=['All *审阅缓存*/','node_modules','__pycache__','pytest_cache','*.inspect.ndjson',*sorted(exclude)],
      files=[dict(path=str(p.relative_to(B)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(files)])
    dump(B/'SHA256_全套交付清单.json',manifest)
    assert all(sha(B/x['path'])==x['sha256'] for x in manifest['files'])
    dump(B/'SHA256_全套核验回执.json',dict(status='PASS_FILE_INTEGRITY_ONLY',manifest='SHA256_全套交付清单.json',manifest_sha256=sha(B/'SHA256_全套交付清单.json'),
      checked_file_count=len(files),missing_files=[],hash_mismatches=[],original_protection='PASS',pack00_release='HOLD',
      statement='Integrity only; Pack0 L0 FAIL, PG16/E2E/CI NOT_RUN, independent release NOT_APPROVED'))
    print(json.dumps(dict(verified_evidence_files=len(delivery['files']),protected_sources=len(original['files']),full_manifest_files=len(files),
       receipt_sha256=sha(O/'pack00_execution_receipt.json'),delivery_manifest_sha256=sha(O/'pack00_delivery_manifest.json'),release='HOLD'),ensure_ascii=False))
if __name__=='__main__':main()
