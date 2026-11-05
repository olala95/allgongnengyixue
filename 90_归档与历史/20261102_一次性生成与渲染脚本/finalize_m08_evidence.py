"""Record the completed human-visible page inspection and final package hashes."""
from pathlib import Path
import hashlib, json
B=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
doc=next(B.glob('04_M08*.docx'))
cache=B/'m08_审阅缓存'
pages=[cache/f'page-{i}.png' for i in range(1,17)]
assert all(p.exists() for p in pages)
result=json.loads((B/'m08_验证结果.json').read_text(encoding='utf-8'))
assert result['contract_tests']['status']=='PASS' and result['original_protection']['status']=='PASS'
result['word_render']=dict(status='PASS',page_count=16,reviewed_pages=list(range(1,17)),
  method='All pages inspected as full page PNGs; final changed pages reinspected; unchanged PNG hashes compared.',
  standard_renderer='NOT_AVAILABLE_BUNDLED_LIBREOFFICE_MISSING',fallback='Microsoft Word hidden read-only export plus pypdfium2',
  docx_sha256=sha(doc),review_pdf_sha256=sha(cache/'m08_review.pdf'),
  page_hashes={p.name:sha(p) for p in pages})
dump(B/'m08_验证结果.json',result)
global_file=B/'验证结果.json';global_result=json.loads(global_file.read_text(encoding='utf-8'));global_result['m08_addition']=result;dump(global_file,global_result)
paths=[doc,doc.with_suffix('.md'),B/'README_M08交付与运行说明.md',B/'m08_验证结果.json',B/'m08_原件保护_核验结果.json',
 B/'tests/test_m08_safety.py',B/'tests/pg16_m08_regression.sql',B/'tests/m08_test_results.txt',
 B/'验证记录与待审批事项.md']
paths+=list((B.parents[1]/'00_权威合同_SingleSource').glob('m08_*'))
paths+=[B.parents[1]/'00_权威合同_SingleSource'/n for n in ['core_contracts.sql','core_schemas.py','core_contracts.schema.json','contract_manifest.json','ownership_registry.json']]
dump(B/'m08_delivery_manifest.json',dict(baseline_release_ref='ARCH-20261102-V1.4-CANDIDATE',
  module_addition='M08-1.0-candidate.1',status='S1_CANDIDATE_NOT_CLINICALLY_APPROVED',
  files=[dict(path=str(p.relative_to(B)),bytes=p.stat().st_size,sha256=sha(p)) for p in paths if p.is_file()]))
print(json.dumps(dict(tests=result['contract_tests']['count'],word_pages=16,word_review='PASS',original_protection='PASS',pg16='NOT_RUN',production='NOT_APPROVED'),ensure_ascii=False))
