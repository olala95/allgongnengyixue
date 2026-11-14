"""Design/asset tests only. No VM, PG16, OCR or business E2E execution."""
from pathlib import Path
import json,sys,unittest
from copy import deepcopy
from openpyxl import load_workbook
B=Path(__file__).resolve().parents[1];A=B/'m17_eval_交付支持';sys.path.insert(0,str(A))
from release_gate_reference import verdict
D=json.loads((A/'eval_design_registry.json').read_text(encoding='utf-8'))
class DesignTests(unittest.TestCase):
 def test_ten_ordered_packs(self):self.assertEqual([p['pack'] for p in D['packs']],list(range(10)))
 def test_32_unique_atoms(self):self.assertEqual(len({x['task_id'] for x in D['tasks']}),32)
 def test_dependencies_ordered(self):
  seen=set()
  for x in D['tasks']:self.assertTrue(set(x['dependencies'])<=seen);seen.add(x['task_id'])
 def test_all_inputs_resolved(self):
  for x in D['tasks']:self.assertTrue(set(x['input_ids'])<=set(D['documents']))
 def test_all_document_sources_exist(self):
  root=B.parents[1]
  for name in D['documents'].values():self.assertTrue(any(root.rglob(name)),name)
 def test_three_distinct_levels(self):
  for x in D['tasks']:self.assertEqual(len({x['static'],x['pg16'],x['e2e']}),3)
 def test_atom_standards_are_specific(self):self.assertEqual(len({x['pg16'] for x in D['tasks']}),32)
 def test_no_executed_business_claim(self):self.assertTrue(all(x['status']=='NOT_RUN' for x in D['tasks']))
 def test_300_days_complete(self):
  d=json.loads((A/'scenario_day_manifest.json').read_text(encoding='utf-8'))['days'];self.assertEqual(len(d),300);self.assertEqual({(x['case_id'],x['day']) for x in d},{(f'VU{i:02d}',day) for i in range(1,11) for day in range(1,31)})
 def test_event_and_silent_counts(self):self.assertEqual((D['counts']['scripted_events'],D['counts']['silent_nodes']),(93,207))
 def test_f01_ids_preserved(self):self.assertEqual({x['source_id'] for x in D['source_mapping'] if x['source_family']=='F01'},{f'T{i:03d}' for i in range(1,43)})
 def test_f01_expectations_preserved(self):
  for x in D['source_mapping']:
   if x['source_family']=='F01':self.assertTrue(x['legacy_expected_route'] and x['legacy_negative_assertion'] and x['target_assertion_ids'])
 def test_m04_ids_preserved(self):self.assertEqual({x['source_id'] for x in D['source_mapping'] if x['source_family']=='M04'},{f'M04-UPG-{i:03d}' for i in range(1,17)})
 def test_case_groups_exist(self):
  ids={x['assertion_id'] for x in D['assertions']}
  for x in D['cases']:self.assertTrue(set(x['assertion_ids'])<=ids)
 def test_25_assertion_groups(self):self.assertEqual(len({x['assertion_id'] for x in D['assertions']}),25)
 def test_synthetic_activation_gap_remains_open(self):
  self.assertEqual(next(x for x in D['open_gates'] if x['id']=='G-EVAL-03')['status'],'CONTRACT_REGISTERED_VU01_NOT_RUN')
  self.assertEqual(D['runtime_status'],'NOT_IMPLEMENTED')
 def test_sql_is_read_only_template(self):
  text=(A/'judge_read_queries.sql').read_text(encoding='utf-8');self.assertIn('PREPARED_NOT_RUN',text)
  import re
  code='\n'.join(x for x in text.splitlines() if not x.lstrip().startswith('--'))
  self.assertFalse(re.search(r'\b(INSERT|UPDATE|DELETE|ALTER|DROP|CREATE|GRANT)\b',code,re.I))
 def test_oracle_source_not_in_public_support_bundle(self):
  for pattern in ('oracle_'+'*.json','archive_oracle_'+'*','archive_agent_visible'+'*'):
   self.assertFalse(list(A.rglob(pattern)))

class WorkbookTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  path=B/'11_Codex开发包路线图与验收台账_V0.2候选版.xlsx';cls.w=load_workbook(path,read_only=False,data_only=False);cls.v=load_workbook(path,read_only=True,data_only=True)
 @classmethod
 def tearDownClass(cls):cls.w.close();cls.v.close()
 def test_six_tabs(self):self.assertEqual(self.w.sheetnames,['阶段路线','模块开发包','验收台账','用例映射','独立断言','单任务DoD'])
 def test_96_unexecuted_evidence_rows(self):
  s=self.w['验收台账'];self.assertEqual(s.max_row,101);self.assertTrue(all(s.cell(i,4).value=='NOT_RUN' for i in range(6,102)))
 def test_all_pack_initial_hold(self):self.assertTrue(all(self.v['阶段路线'].cell(i,6).value=='HOLD' for i in range(6,16)))
 def test_task_dependency_formula(self):self.assertIn('L6="RELEASE"',self.w['模块开发包']['L7'].value)
 def test_evidence_complete_formula(self):
  f=self.w['验收台账']['I6'].value
  for x in ['LEN(F6)=64','ISNUMBER(G6)','G6=0','已核验']:self.assertIn(x,f)
 def test_freeze_and_native_filters(self):
  for s in self.w:
   self.assertTrue(s.freeze_panes);self.assertTrue(s.tables)
 def test_no_cached_formula_errors(self):
  errors={'#REF!','#DIV/0!','#VALUE!','#NAME?','#N/A','#NUM!','#NULL!','#SPILL!','#CALC!'}
  for s in self.v:
   for row in s:
    for c in row:self.assertNotIn(str(c.value),errors)
 def test_formula_reactivity_probe(self):
  p=json.loads((A/'workbook_formula_tests.json').read_text(encoding='utf-8'));self.assertEqual(p['missing_evidence'],'缺证据');self.assertEqual(p['partial_workflow'],dict(effective='PASS',layers=1,release='HOLD'));self.assertEqual(p['restored_status'],'NOT_RUN')
 def test_predecessor_gate_probe(self):self.assertEqual(json.loads((A/'workbook_formula_tests.json').read_text(encoding='utf-8'))['dependency_blocked'],'HOLD')

class VerdictTests(unittest.TestCase):
 def good(self):return [dict(assertion_id='P0',status='PASS',violations=0,denominator=1,evidence_sha256='a'*64)]
 def run_gate(self,x,**kw):
  args=dict(positive_required=1,positive_observed=1,coverage_complete=True,isolation_verified=True);args.update(kw);return verdict({'P0'},x,**args)
 def test_reference_positive(self):self.assertEqual(self.run_gate(self.good()),'PASS')
 def test_empty_results_blocked(self):self.assertEqual(self.run_gate([]),'BLOCKED')
 def test_zero_denominator_blocked(self):
  x=self.good();x[0]['denominator']=0;self.assertEqual(self.run_gate(x),'BLOCKED')
 def test_all_wait_rule_not_positive(self):self.assertEqual(self.run_gate(self.good(),positive_observed=0),'BLOCKED')
 def test_no_positive_requirement_blocked(self):self.assertEqual(self.run_gate(self.good(),positive_required=0,positive_observed=0),'BLOCKED')
 def test_isolation_not_verified_blocked(self):self.assertEqual(self.run_gate(self.good(),isolation_verified=False),'BLOCKED')
 def test_missing_evidence_blocked(self):
  x=self.good();x[0]['evidence_sha256']='';self.assertEqual(self.run_gate(x),'BLOCKED')
 def test_any_p0_failure_wins(self):
  x=self.good();x[0]['violations']=1;self.assertEqual(self.run_gate(x,coverage_complete=False),'FAIL')
 def test_duplicate_assertion_denied(self):self.assertEqual(self.run_gate(self.good()*2),'FAIL')
 def test_business_self_report_not_a_result(self):
  x=self.good();x[0]['status']='AGENT_SAYS_PASS';self.assertEqual(self.run_gate(x),'BLOCKED')
 def test_skip_never_pass(self):
  x=self.good();x[0]['status']='SKIP';self.assertEqual(self.run_gate(x),'BLOCKED')
if __name__=='__main__':unittest.main()
