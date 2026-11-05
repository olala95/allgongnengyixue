"""Record completed human-visible page inspection and final additive hashes."""
from pathlib import Path
import hashlib,json
import pypdfium2 as pdf
B=Path(__file__).resolve().parent;SS=B.parents[1]/'00_权威合同_SingleSource'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
rf=B/'m07_m09_m11_m17_验证结果.json';result=json.loads(rf.read_text(encoding='utf-8'))
assert result['contract_tests']['status']=='PASS' and result['original_protection']['status']=='PASS'
documents=[]
for prefix,module,expected in [('07_M07','m07_m09',13),('08_M11','m11_m17',12)]:
    doc=next(B.glob(prefix+'*.docx'));cache=B/'m07_m09_m11_m17_审阅缓存'/module
    count=len(pdf.PdfDocument(cache/'review.pdf'));assert count==expected
    images=[cache/f'page-{n}.png' for n in range(1,count+1)];assert all(p.is_file() for p in images)
    documents.append(dict(file=doc.name,docx_sha256=sha(doc),page_count=count,reviewed_pages=list(range(1,count+1)),pdf_sha256=sha(cache/'review.pdf'),page_hashes={p.name:sha(p) for p in images}))
result['word_render']=dict(status='PASS',documents=documents,standard_renderer='UNAVAILABLE_LIBREOFFICE_MISSING',fallback='Hidden read-only Microsoft Word PDF export and pypdfium2 PNG inspection',inspection='All 25 pages inspected; final changed pages re-inspected. Remaining final page hashes unchanged.')
result['pg16'].update(prepared_regression_script='tests/pg16_m07_m09_m11_m17_regression.sql',prepared_assertion_count=7)
dump(rf,result);gf=B/'验证结果.json';g=json.loads(gf.read_text(encoding='utf-8'));g['m07_m09_m11_m17_addition']=result;dump(gf,g)
record=B/'验证记录与待审批事项.md';text=record.read_text(encoding='utf-8');marker='\nM07 M09 M11 M17最终交付核验：'
if marker in text:text=text[:text.index(marker)]
text+=f'{marker}两份Word分别13页与12页，共25页已逐页检查，最终改动页已复查，其他页图hash一致。公式使用原生Word上标结构。捆绑标准渲染器缺少LibreOffice，采用隐藏只读Word导出与pypdfium2页图。统一回归{result["contract_tests"]["count"]}项通过；原件核验无异常。7项真实数据库预备断言保持NOT_RUN；MILP/CP-SAT及B/C/K1端到端未执行。\n'
record.write_text(text,encoding='utf-8')
files=[p for pat in ['07_M07*.docx','07_M07*.md','08_M11*.docx','08_M11*.md'] for p in B.glob(pat)]
files += [B/n for n in ['add_m07_m09_m11_m17_sql.py','build_m07_m09_m11_m17_documents.py','verify_m07_m09_m11_m17_delivery.py','finalize_m07_m09_m11_m17_evidence.py','render_m07_m09_m11_m17_word.ps1','render_m07_m09_m11_m17_pages.py','README_M07_M09_M11_M17交付与运行说明.md','m07_m09_m11_m17_原件起始指纹.json','m07_m09_m11_m17_原件保护核验.json','m07_m09_m11_m17_验证结果.json','验证记录与待审批事项.md']]
files += [SS/n for n in ['core_contracts.sql','core_schemas.py','core_contracts.schema.json','ownership_registry.json','contract_manifest.json','m07_m09_m11_m17_reference.py']]
files += [B/'tests'/n for n in ['test_m07_m09_m11_m17_contracts.py','pg16_m07_m09_m11_m17_regression.sql','m07_m09_m11_m17_test_results.txt']]
dump(B/'m07_m09_m11_m17_delivery_manifest.json',dict(baseline_release_ref=result['baseline_release_ref'],status='S1_NOT_APPROVED',files=[dict(path=str(p.relative_to(B)),bytes=p.stat().st_size,sha256=sha(p)) for p in files]))
print(json.dumps(dict(tests=result['contract_tests']['count'],tables=len(result['new_tables']),pages=[d['page_count'] for d in documents],original_protection='PASS',word_review='PASS',pg16='NOT_RUN',solver_backends='NOT_RUN',clinical_approval='NOT_APPROVED')))
