"""Run design regression, preserve originals, write current full-collection hashes."""
from pathlib import Path
import json,hashlib,subprocess,sys,re,os,datetime
import pypdfium2 as pdf
A=Path(__file__).resolve().parent;B=A.parent;ROOT=B.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
run=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(B/'tests'),'-p','test_*.py','-v'],capture_output=True,text=True,encoding='utf-8',errors='replace')
log=run.stdout+run.stderr;(B/'tests/m17_eval_design_test_results.txt').write_text(log,encoding='utf-8');m=re.search(r'Ran (\d+) tests',log)
if run.returncode:print(log[-8000:]);sys.exit(1)
d=json.loads((A/'eval_design_registry.json').read_text(encoding='utf-8'))
docs=[]
for prefix,folder,expected in [('09_M17','eval',12),('10_Codex','manual',15)]:
 p=next(B.glob(prefix+'*.docx'));cache=B/'m17_eval_审阅缓存'/folder;count=len(pdf.PdfDocument(cache/'review.pdf'));assert count==expected
 imgs=[cache/f'page-{i}.png' for i in range(1,count+1)];assert all(x.exists() for x in imgs)
 docs.append(dict(path=p.name,sha256=sha(p),pages=count,reviewed_pages=list(range(1,count+1)),pdf_sha256=sha(cache/'review.pdf'),page_hashes={x.name:sha(x) for x in imgs}))
book=B/'11_Codex开发包路线图与验收台账_V0.2候选版.xlsx'
native=json.loads((A/'native_excel_checks.json').read_text(encoding='utf-8-sig'));assert native[-1]['stage_gate']=='HOLD' and native[-1]['first_effective']=='NOT_RUN' and native[-1]['task_layers']==0
result=dict(baseline='ARCH-20261102-V1.4-CANDIDATE',status='S1_NOT_APPROVED',checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),design_counts=d['counts'],static_synthetic_regression=dict(status='PASS',tests=int(m.group(1)),log='tests/m17_eval_design_test_results.txt',scope='Contract/unit/design assets only; not PG16 or Agent E2E'),word_visual=dict(status='PASS',documents=docs,method='Hidden read-only Word PDF export + pypdfium2 page inspection; standard renderer unavailable without LibreOffice'),workbook=dict(status='PASS',path=book.name,sha256=sha(book),sheets=6,tasks=32,evidence_rows=96,formula_engine='Artifact Tool and native Excel CalculateFullRebuild',formula_error_scan='NO_UNEXPECTED_ERRORS',visual_method='Native Excel read-only PDF export; all six sheets inspected',native_checks=native,artifact_render='Unavailable: V0.1 read-only render probe exited 1; native Excel fallback used'),pg16='NOT_RUN',physical_isolation='NOT_DEPLOYED_NOT_RUN',business_agent_10x30='NOT_RUN',multi_seed_900_nodes='NOT_RUN',professional_approval='NOT_APPROVED',open_gates=d['open_gates'],hash_manifest='SHA256_全套交付清单.json',hash_receipt='SHA256_全套核验回执.json')
readme=B/'README_本轮修改清单与阅读顺序.md'
readme.write_text('''# 本轮修改清单与阅读顺序

2026年11月2日。候选集合为ARCH-20261102-V1.4-CANDIDATE，代码契约版本1.4.0-candidate.1。01至09号基线与模块细规、10号开发手册和11号开发台账现已组成可审阅集合，仍为S1候选，不表示模块已实现或生产基线已批准。

## 阅读与执行入口

1. [10 Codex开发总控手册 V0.2](10_Codex开发总控手册_开发顺序与单任务执行规范_V0.2候选版.docx)：正式编码先读；按Pack0至9、32个原子任务推进，不一次实现全平台。
2. [01 项目总控与唯一架构基线 V1.4](01_项目总控与唯一架构基线裁决清单_V1.4候选版.docx)：权威Owner、可信身份、PG16单底座、规则和T1边界。
3. [02 M02双时态事实与假设分表](02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版.docx)及[03 M04路由与PEV](03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.1候选版.docx)。
4. [M00 M01双侧与F01联动条款](04_M00_M01_双侧架构与F01逐章节联动修订条款.md)及[04 M08医疗安全与DSSI](04_M08确定性医疗安全规则与DSSI相互作用引擎工程规格_V1.0候选版.docx)。
5. [05 M16受控知识与六大通路](05_M16受控循证知识库与六大功能医学通路图谱工程规格_V1.0候选版.docx)及[06 M03纵向读投影](06_M03纵向患者状态模型与个人档案读投影工程规格_V1.0候选版.docx)。
6. [07 M07计算与M09求解](07_M07确定性营养计算与M09多目标配餐运筹求解器工程规格_V1.0候选版.docx)及[08 M11正式计划与M17双侧审核](08_M11正式健康计划版本与M17专业审核双侧闭环工程规格_V1.0候选版.docx)。
7. [09 M17四角色隔离仿真与独立断言](09_M17虚拟用户四角色隔离仿真与独立断言评测系统工程规格_V1.0候选版.docx)：25组硬断言、真值不可见、PG16独立裁判及10人30天覆盖。
8. [11 开发包路线图与验收台账 V0.2](11_Codex开发包路线图与验收台账_V0.2候选版.xlsx)：10 Pack、32任务、96条分层证据；6个工作表。黄色单元格填写真实执行证据；初态NOT_RUN/HOLD。
9. [SingleSource使用说明](../../00_权威合同_SingleSource/README_契约使用与隔离运行.md)与core_contracts.sql、core_schemas.py、自动JSON Schema、ownership_registry.json及各模块种子/参考函数。本轮仿真设计未修改SingleSource。
10. [验证记录与待审批事项](验证记录与待审批事项.md)、[本轮验证结果](m17_eval_验证结果.json)、[全套SHA256清单](SHA256_全套交付清单.json)及[核验回执](SHA256_全套核验回执.json)。

各Word同名Markdown可搜索和审阅；Word排版为正式候选交付。m17_eval_交付支持保存设计注册表、300日索引、只读SQL模板、构建与复现脚本；它不是已部署评测平台。缓存中的原始提取/私有oracle副本仅供本轮审阅，不得打入业务Agent镜像。

## 开发顺序与实测边界

Pack0存量盘点及DEV03实库验收；Pack1可靠事件；Pack2 M01身份/RLS/撤权；Pack3 M02事实/HFG/冲突；Pack4 M08规则；Pack5 M07/M09；Pack6 M16；Pack7 M04与DEV05/SSE；Pack8 M03/M11/M17审核；Pack9独立仿真。

DEV03历史原版为7个PG用例，Slice0为9个；现场必须按实际仓库与collect结果验收。既有DEV01/02/03不重做，旧migration、OpenAPI及Mock原件保护。真实代码根、前端路径、PG16与CI状态均须Pack0只读确认。

旧10人30天ZIP包含300节点：93显式事件、207静默节点。42条F01和16条M04原ID保留；旧PersonStateSnapshot、总状态、T0 ACTIVE及付款门禁按V1.4显式映射。文字映射不是E2E通过证据。

当前M08合成回执production_usable=false，不能直接通过M11生产激活守卫。G-EVAL-03要求独立合成ActivationAdapter经过设计审查；未实现时正向T1仿真BLOCKED，禁止改标合成规则为生产APPROVED，也不能因全WAIT_RULE而通过覆盖门禁。

## 原件 版本和待批事项

01/02/03/90原件、V0.1手册与台账、M08/M16种子及本轮之前的模块Word保持原样。本轮仅新增09/10/11及支持证据，并按任务更新本README和验证记录。原件保护见m17_eval_原件保护核验.json。

历史122份来源全文覆盖和差异依据继续见全文读取清单与源文件指纹.json、存量方案逐文件缺陷定位与修改对照总表.md。CR-032/033保持OPEN_NOT_APPROVED，医学阈值、身份/资质、规则发布与生产部署未代签。01号基线及旧M03中的M11仅Port引用属于当时阶段；08号规格按用户授权补齐同一Owner物理表，未形成第二权威。

历史交付manifest保留各自时点hash，不要求其中旧SingleSource指纹与当前文件相同。当前全套核验以SHA256_全套交付清单.json为准；清单自身由独立核验回执记录hash，避免自引用。缓存、node_modules联接、pycache及清单/回执自身的排除边界在清单中列明。

当前真实PG16、VM隔离、业务Agent仿真、OCR/真实求解后端及CI均未在本轮运行；静态/合成断言、文档视觉和文件hash分别记录，不能相互替代。下一步从Pack0只读识别开始。
''',encoding='utf-8')
record=B/'验证记录与待审批事项.md';text=record.read_text(encoding='utf-8');mark='\n<!-- BEGIN M17 EVAL CODEX V02 -->'
if mark in text:text=text[:text.index(mark)]
text+=f'''{mark}

## M17四角色评测与Codex V0.2候选交付 2026年11月2日

新增09号M17评测规格12页、10号开发手册15页及11号Excel台账6表。Word共27页逐页检查；Excel在原生Excel只读打开、CalculateFullRebuild及逐表PDF检查。捆绑Word渲染器缺LibreOffice、Artifact表格渲染探针退出1，已采用隐藏只读Word/Excel导出与pypdfium2检查；不把渲染失败写为原工具PASS。

开发路线10 Pack、32原子任务、96条分层证据。25组独立断言，10虚拟用户×30天=300节点，其中93显式事件/207静默节点，保留42 F01和16 M04原ID。原子任务逐项提供L0/L1/L2标准及前置依赖，台账初值NOT_RUN/HOLD，未代填批准人或实测记录。

本轮静态/合成设计与历史合同回归共{result['static_synthetic_regression']['tests']}项PASS，日志tests/m17_eval_design_test_results.txt；这不是业务Agent、数据库或900节点多seed仿真的结果。台账已验证缺证据PASS阻断、仅一层完成仍HOLD、前置未放行即使本项三层通过也HOLD，并恢复所有测试输入。

真实PG16/VM角色隔离、双会话撤权、OCR、真实求解器、CI、专业资质发行方及B/C/K1端到端仍NOT_RUN。judge_read_queries.sql为只读待执行模板，不是完整Judge实现。当前资料目录不是已识别业务代码仓库；开发路径为候选映射，Pack0需核验。

G-EVAL-01至05保持OPEN_NOT_APPROVED，尤其合成M08 production_usable=false与生产激活门禁不兼容；正向全链路需单独审查合成ActivationAdapter，不得伪造生产APPROVED或因全WAIT_RULE宣称通过。CR-032/033及既有医学/权限/租约参数未代签。

本轮只授权更新README与本记录；SingleSource、旧Word/V0.1台账、源ZIP及旧历史结果均保持原样。全套当前文件以SHA256_全套交付清单.json及SHA256_全套核验回执.json核验；自引用及缓存排除边界显式记录。旧manifest作为历史时点证据保留。
'''
record.write_text(text,encoding='utf-8')
before=json.loads((B/'m17_eval_原件起始指纹.json').read_text(encoding='utf-8'))
allowed={str((B/n).relative_to(ROOT)) for n in ['README_本轮修改清单与阅读顺序.md','验证记录与待审批事项.md']}
checks=[]
for name,old in before.items():
 p=ROOT/name;new=sha(p) if p.is_file() else None;checks.append(dict(path=name,before_sha256=old,after_sha256=new,status='UNCHANGED' if old==new else 'AUTHORIZED_UPDATE' if name in allowed else 'UNEXPECTED_CHANGE'))
bad=[x['path'] for x in checks if x['status']=='UNEXPECTED_CHANGE'];assert not bad,bad
dump(B/'m17_eval_原件保护核验.json',dict(status='PASS',protected_file_count=len(checks),authorized_paths=sorted(allowed),unexpected_changes=bad,checks=checks))
result['original_protection']=dict(status='PASS',files=len(checks),unexpected_changes=[]);dump(B/'m17_eval_验证结果.json',result)
# Final collection manifest avoids self-reference; its own digest is in receipt.
excluded={'SHA256_全套交付清单.json','SHA256_全套核验回执.json'};files=[]
for root,dirs,names in os.walk(B,followlinks=False):
 dirs[:]=[x for x in dirs if x not in ['node_modules','__pycache__'] and '审阅缓存' not in x]
 for name in sorted(names):
  p=Path(root)/name
  if name in excluded or name.endswith('.inspect.ndjson'):continue
  files.append(dict(path=str(p.relative_to(B)),bytes=p.stat().st_size,sha256=sha(p)))
files.sort(key=lambda x:x['path'])
manifest=dict(baseline='ARCH-20261102-V1.4-CANDIDATE',scope='Current complete candidate workspace files, including 01-11 primary documents, SingleSource, source fingerprints, scripts and validation evidence',status='S1_NOT_APPROVED',exclusions=['All *审阅缓存*/ (PDF/PNG/source read caches)','node_modules junction','__pycache__','*.inspect.ndjson','SHA256_全套交付清单.json (digest in receipt)','SHA256_全套核验回执.json (terminal receipt, no recursive self-hash)'],files=files)
mp=B/'SHA256_全套交付清单.json';dump(mp,manifest)
missing=[x['path'] for x in files if not (B/x['path']).is_file()];mismatch=[x['path'] for x in files if sha(B/x['path'])!=x['sha256']];assert not missing and not mismatch
dump(B/'SHA256_全套核验回执.json',dict(status='PASS',manifest=mp.name,manifest_sha256=sha(mp),checked_file_count=len(files),missing_files=missing,hash_mismatches=mismatch,original_protection='PASS',checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),statement='Fingerprint integrity only; not signature authenticity, clinical approval, deployed physical isolation or E2E acceptance.'))
print(json.dumps(dict(tests=result['static_synthetic_regression']['tests'],word_pages=[12,15],workbook_sheets=6,hash_files=len(files),hash_check='PASS',originals='PASS',PG16='NOT_RUN',Agent_E2E='NOT_RUN'),ensure_ascii=False))
