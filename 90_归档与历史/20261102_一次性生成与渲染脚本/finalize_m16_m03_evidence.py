"""Record completed visual QA and package hashes; no document content mutations."""
from pathlib import Path
import hashlib,json
import pypdfium2 as pdf
B=Path(__file__).resolve().parent;SS=B.parents[1]/'00_权威合同_SingleSource'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
result_file=B/'m16_m03_验证结果.json';result=json.loads(result_file.read_text(encoding='utf-8'))
assert result['contract_tests']['status']=='PASS' and result['original_protection']['status']=='PASS'
documents=[]
for prefix,module,expected in [('05_M16','m16',14),('06_M03','m03',8)]:
    doc=next(B.glob(prefix+'*.docx'));cache=B/'m16_m03_审阅缓存'/module
    rendered=pdf.PdfDocument(cache/'review.pdf');count=len(rendered);assert count==expected
    images=[cache/f'page-{i}.png' for i in range(1,count+1)];assert all(p.exists() for p in images)
    documents.append(dict(file=doc.name,docx_sha256=sha(doc),page_count=count,reviewed_pages=list(range(1,count+1)),
      pdf_sha256=sha(cache/'review.pdf'),page_hashes={p.name:sha(p) for p in images}))
result['word_render']=dict(status='PASS',documents=documents,
 standard_renderer='UNAVAILABLE_BUNDLED_LIBREOFFICE_MISSING',
 fallback='Microsoft Word hidden read-only PDF export plus pypdfium2 PNGs',
 inspection='All 22 pages inspected at full size. Changed final pages reinspected; other page hashes unchanged.')
result['pg16']['prepared_regression_script']='tests/pg16_m16_m03_regression.sql'
result['pg16']['negative_assertions_prepared']=10
dump(result_file,result)
global_file=B/'验证结果.json';global_result=json.loads(global_file.read_text(encoding='utf-8'));global_result['m16_m03_addition']=result;dump(global_file,global_result)
record=B/'验证记录与待审批事项.md';text=record.read_text(encoding='utf-8')
text+='\nM16最终Word为14页，M03为8页，共22页已逐页检查；最终修订页已复查，未改动页比对PNG指纹一致。标准渲染器缺少运行包LibreOffice，采用隐藏只读Word导出及pypdfium2页图。PG16新增10项负向回归脚本已备妥，仍NOT_RUN。\n'
record.write_text(text,encoding='utf-8')
files=[p for pattern in ['05_M16*.docx','05_M16*.md','06_M03*.docx','06_M03*.md'] for p in B.glob(pattern)]
files += [B/n for n in ['m16_m03_验证结果.json','m16_m03_原件保护核验.json','m16_m03_原件起始指纹.json','验证记录与待审批事项.md',
 'README_M16_M03交付与运行说明.md','build_m16_seed.py','add_m16_m03_sql.py','build_m16_m03_documents.py','verify_m16_m03_delivery.py']]
files += [p for pattern in ['m16_*','m03_*'] for p in SS.glob(pattern) if p.is_file()]
files += [SS/n for n in ['core_contracts.sql','core_schemas.py','core_contracts.schema.json','ownership_registry.json','contract_manifest.json']]
files += [B/'tests'/n for n in ['test_m16_m03_contracts.py','pg16_m16_m03_regression.sql','m16_m03_test_results.txt']]
dump(B/'m16_m03_delivery_manifest.json',dict(baseline_release_ref='ARCH-20261102-V1.4-CANDIDATE',status='S1_NOT_APPROVED',
 files=[dict(path=str(p.relative_to(B)),bytes=p.stat().st_size,sha256=sha(p)) for p in files]))
print(json.dumps(dict(tests=result['contract_tests']['count'],original_protection='PASS',word_pages=[d['page_count'] for d in documents],
 word_review='PASS',pg16='NOT_RUN',clinical_approval='NOT_APPROVED'),ensure_ascii=False))
