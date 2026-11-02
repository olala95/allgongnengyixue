from pathlib import Path
import json,re

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐'
SS=OUT/'00_统一代码契约_SingleSource'
tables=re.findall(r'CREATE TABLE (\w+)\s*\(', (SS/'core_contracts.sql').read_text(encoding='utf-8'))
def owner(t):
 if t.startswith('m01_'):return ('M01','AUTH04' if 'signal' in t or 'barrier' in t else 'AUTH03' if 'consent' in t else 'AUTH01')
 if t.startswith('m02_fact_conflict'):return ('M02','FACT04')
 if t=='m02_hfg_decisions':return ('M02','FACT02')
 if t.startswith('m02_'):return ('M02','FACT01')
 if t.startswith('m04_'):return ('M04','ORCH')
 if t.startswith('m00_'):return ('M00','DEV04' if 'event' in t or 'outbox' in t or 'inbox' in t else 'DEV06')
 return ('M16','KNOW')
rows=[dict(object_name=t,module_owner=owner(t)[0],formal_slice=owner(t)[1],
 authoritative_write_owner=owner(t)[0]+'/'+owner(t)[1],projection_writer=None,
 read_contract_owner=owner(t)[0],migration_owner='M00 reviewed collective candidate only',
 normative_status='OWNED_CANDIDATE',approval_status='NOT_APPROVED') for t in tables]
rows += [dict(object_name=n,module_owner=m,formal_slice=s,authoritative_write_owner=w,
 projection_writer=p,read_contract_owner=m,migration_owner=None,normative_status=status,approval_status='NOT_APPROVED')
 for n,m,s,w,p,status in [
 ('GoalVersion','M11','PLAN','M11',None,'REFERENCE_ONLY'),
 ('HealthPlanVersion','M11','PLAN','M11',None,'REFERENCE_ONLY'),
 ('ProfessionalReviewDecision','M17','REVIEW','M17',None,'REFERENCE_ONLY'),
 ('ReviewWorkItem','M17','REVIEW','M17',None,'REFERENCE_ONLY'),
 ('PersonProfileProjection','M02','FACT05',None,'M02/FACT05 candidate','PROJECTION'),
 ('FactSnapshot','M02','FACT05','M02/FACT05 candidate',None,'OWNER_DECISION'),
 ('PersonStateSnapshot',None,None,None,None,'OWNER_DECISION'),
 ('Observation','M02','FACT01','M02',None,'CONCEPT_ALIAS'),
 ]]
(SS/'ownership_registry.json').write_text(json.dumps({'contract_version':'1.4.0-candidate.1',
 'status':'PROPOSED_NOT_APPROVED','sql_enforcement':'MODULE_LEVEL_CANDIDATE',
 'slice_isolation':'需在正式业务Port及迁移白名单落实；候选M02数据库角色并不证明FACT01/02/04切片权限已验收',
 'objects':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
crosswalk=[
 ('subject_ref','M01 Subject Registry','SubjectRef','m01_subjects.subject_ref','对外opaque；不得当客户端授权凭据'),
 ('subject_person_id','M01 Subject Registry','UUID','m01_subjects.subject_person_id','内部解析键；旧subject_id逐表映射，编码方案仍待CR033'),
 ('tenant_id','M01 ResourceOwner lookup','UUID','all authority tables.tenant_id','数据权威分区，不等于请求机构'),
 ('requesting_organization_ref','M01 AUTH02','opaque ref','trusted request context only','机构角色和资格不等于健康访问许可'),
 ('account_ref','M01 AUTH01','AccountRef','AUTH01 adapter pending inventory','Account不等于Subject'),
 ('actor_ref','M01 Actor Mapping','ActorRef','consent.grantee_actor_ref / provenance','Actor不默认等于Account；Registry待签核'),
 ('principal_ref','AUTH01 Provider Verifier','PrincipalRef','runtime context only','必须认证验签；Schema校验不构成认证'),
 ('session_ref','AUTH01 Session Port','opaque ref','human identity only','短期可撤销；服务路径无伪人类Session'),
 ('service_ref','AUTH01 workload identity','opaque ref','service identity only','生产服务认证Schema待批准'),
 ('asserted_by_actor_ref','source owner and M01','ActorRef','m02_health_facts.asserted_by_actor_ref','陈述/观察者与录入者分离'),
 ('recorded_by_actor_ref','source trusted adapter','ActorRef','m02_health_facts.recorded_by_actor_ref','记录来源不证明专业核验'),
 ('submitted_by_actor_ref','FACT02 HFG adapter','ActorRef','m02_health_facts.submitted_by_actor_ref','模型不可自由填写可信提交者'),
 ('consent_version','AUTH03','positive integer','m01_consents.consent_version','只在同一Consent版本域比较'),
 ('authorization_epoch','M01 AUTH04 barrier','positive integer','m01_authorization_barriers.authorization_epoch','当前上下文绑定版本；非跨来源版本大小比较'),
 ('policy_release_ref','AUTH03 policy registry','opaque ref','m01_consents.policy_release_ref','已发布策略引用；未审批不可用'),
 ('eligibility_ref','AUTH02 Eligibility Port','opaque ref','m01_consents.eligibility_ref','只读资格证据，资格不是ALLOW'),
 ('resource_version','resource owner','positive integer','trusted context / owner version','提交点重验'),
 ('source_tier','M02/HFG','SourceTier enum','m02_health_facts.source_tier','四级排序来源，不替代独立核验轴'),
 ('effective_time','source event','aware datetime or precision-safe null','m02_health_facts.effective_time','不以入库时间或伪造午夜代替'),
 ('recorded_time','database clock','aware datetime','m02_health_facts.recorded_time','由数据库生成的系统时间'),
 ('valid_from / valid_until','approved M02 freshness policy','purpose-specific interval','m02_health_facts.valid_from / valid_until','不等同生理状态持续时间或系统历史区间'),
 ('subject_alias','M01 outbound gateway','task UUID pseudonym','external prompt only','内部subject_person_id不外发；UUID不是匿名化证明'),
 ]
(SS/'identity_field_crosswalk.json').write_text(json.dumps({'status':'SOURCE_BACKED_PROPOSED_MAPPING',
 'source_cr':'CR-M01-033','cr_status':'OPEN_NOT_APPROVED',
 'mappings':[dict(field=f,owner=o,python_type=t,sql_or_boundary=s,constraint=n) for f,o,t,s,n in crosswalk]},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
candidates=[
 dict(metric_family='single_glucose',ttl_hours=24,no_expiry=False),
 dict(metric_family='complete_blood_count',ttl_days=30,no_expiry=False),
 dict(metric_family='organic_acid_or_microbiome',ttl_days_min=90,ttl_days_max=180,no_expiry=False),
 dict(metric_family='genetic_locus_observation',ttl_seconds=None,no_expiry=True),
]
for x in candidates:x.update(approval_status='PROPOSED',enabled=False,professional_approval_ref=None,
 user_requested_example=True,purpose='UNRESOLVED_REQUIRES_PROFESSIONAL_POLICY',half_life_seconds=None)
(SS/'policy_candidates.json').write_text(json.dumps({'warning':'用户提出的示例，不是经验证的生理半衰期或临床通用时效；不得自动发布。',
 'candidate_policies':candidates,'source_tier_weights':{'TIER_1_CLINICIAN_VERIFIED':'1.00','TIER_2_LAB_REPORT_VERIFIED':'0.95','TIER_3_WEARABLE_DEVICE':'0.85','TIER_4_USER_SELF_REPORTED':'0.60'},
 'weight_meaning':'候选排序权重，不是准确率或概率；半衰期值未批准不计算衰减'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(SS/'requirements-candidate.txt').write_text('pydantic==2.14.1\n',encoding='utf-8')
print(json.dumps({'table_objects':len(tables),'ownership_entries':len(rows),'field_mappings':len(crosswalk)},ensure_ascii=False))
