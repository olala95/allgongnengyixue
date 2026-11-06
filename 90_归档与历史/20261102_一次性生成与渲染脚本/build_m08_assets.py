"""Reproducible candidate assets; no connection to any database."""
from pathlib import Path
import hashlib, json

BASE = Path(__file__).resolve().parent
SS = BASE.parents[1] / '00_权威合同_SingleSource'
SCOPE = 'SYNTHETIC_DEV_SANDBOX_ONLY'
APPROVAL = 'SYNTHETIC_TEST_FIXTURE'
def dump(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def protect():
    target = BASE/'m08_原件保护_起始指纹.json'
    if target.exists(): return
    root = BASE.parents[1]
    files = [p for p in root.rglob('*') if p.is_file() and '.git' not in p.parts
             and BASE not in p.parents and '99_审阅缓存' not in p.parts]
    files += [p for p in BASE.rglob('*') if p.is_file() and p.suffix in {'.docx','.md','.json','.py','.sql'}]
    dump(target, {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})

def seed():
    sources = {
      'FDA_GRAPEFRUIT':'https://www.fda.gov/consumers/consumer-updates/grapefruit-juice-and-some-drugs-dont-mix',
      'TGA_SJW':'https://www.tga.gov.au/safety/safety-monitoring-and-information/safety-alerts/st-johns-wort-information-sheet-health-care-professionals',
      'NCCIH_RYR':'https://www.nccih.nih.gov/health/red-yeast-rice',
      'ODS_K':'https://ods.od.nih.gov/factsheets/VitaminK-HealthProfessional/',
      'ODS_OMEGA3':'https://ods.od.nih.gov/factsheets/Omega3FattyAcids-HealthProfessional/',
      'MSK_5HTP':'https://www.mskcc.org/cancer-care/integrative-medicine/herbs/5-htp-01',
      'LABEL_LEVO':'https://dailymed.nlm.nih.gov/dailymed/getFile.cfm?setid=8906f2de-8099-b14c-e053-2a95a90a237f',
      'LABEL_CIPRO':'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d275175c-691a-4d09-bbb7-50ee819e6727',
      'ODS_UL':'https://ods.od.nih.gov/factsheets/Pregnancy-HealthProfessional/',
      'ODS_CA':'https://ods.od.nih.gov/factsheets/Calcium-HealthProfessional/',
      'PROJECT':'ARCH-20261102-V1.4-CANDIDATE/sections/4,9',
      'FIXTURE':'SYNTHETIC_PARAMETER_NOT_A_CLINICAL_RECOMMENDATION'}
    def rule(id, **kw):
        return dict(rule_id=id, rule_version=1, environment_scope=SCOPE,
                    approval_status=APPROVAL, enabled=False, source_refs=['FIXTURE'], **kw)
    red = [
      ('AIRWAY_SWELLING','呼吸道肿胀或疑似过敏性喉头水肿'),('SEVERE_DYSPNEA','严重呼吸困难'),
      ('CHEST_PAIN_WITH_DISTRESS','胸痛并明显不适'),('STROKE_SIGNS','新发口角歪斜言语或肢体异常'),
      ('LOSS_OF_CONSCIOUSNESS','意识丧失'),('ONGOING_SEIZURE','持续抽搐'),
      ('MAJOR_BLEEDING','大量出血'),('HEMATEMESIS','呕血'),('BLACK_STOOL_WITH_COLLAPSE','黑便伴虚脱'),
      ('SEVERE_ABDOMINAL_PAIN','剧烈腹痛'),('SEVERE_DEHYDRATION','疑似严重脱水'),
      ('HYPOGLYCEMIA_WITH_CONFUSION','低血糖伴意识异常'),('HYPERGLYCEMIA_WITH_KETOSIS_SIGNS','高血糖伴酮症警示'),
      ('SUSPECTED_SEPSIS','疑似严重感染伴全身恶化'),('PREGNANCY_HEAVY_BLEEDING','孕期大量出血'),
      ('PREGNANCY_SEVERE_HEADACHE_VISUAL','孕期剧烈头痛伴视力异常'),('INFANT_POOR_RESPONSE','婴儿反应明显下降'),
      ('SUICIDE_IMMEDIATE_DANGER','自伤即时危险'),('PALPITATION_WITH_SYNCOPE','心悸伴晕厥'),
      ('JAUNDICE_WITH_CONFUSION','黄疸伴意识异常')]
    populations = [
      ('CHILD_ADOLESCENT',dict(age_years_lt=18),['WEIGHT_LOSS_DEFICIT','FASTING','KETO','UNAPPROVED_SUPPLEMENT'],['PEDIATRIC_PHYSICIAN','REGISTERED_DIETITIAN']),
      ('PERINATAL',dict(any_true=['PREGNANT','POSTPARTUM','LACTATING']),['WEIGHT_LOSS_DEFICIT','FASTING','KETO','UNAPPROVED_SUPPLEMENT'],['OBSTETRIC_PHYSICIAN','REGISTERED_DIETITIAN']),
      ('COMPLEX_CHRONIC',dict(chronic_count_ge=2),['FASTING','KETO','UNAPPROVED_SUPPLEMENT'],['LICENSED_PHYSICIAN','REGISTERED_DIETITIAN']),
      ('POLYPHARMACY',dict(active_ingredient_count_ge=5),['UNAPPROVED_SUPPLEMENT','MEDICATION_CHANGE'],['CLINICAL_PHARMACIST','LICENSED_PHYSICIAN']),
      ('SEVERE_HEPATIC_RENAL',dict(egfr_lt='30',unit='mL/min/1.73m2',or_true=['SEVERE_LIVER_DISEASE','DIALYSIS']),['FASTING','KETO','HIGH_PROTEIN','UNAPPROVED_SUPPLEMENT'],['REGISTERED_DIETITIAN'])]
    drugs = {
      'simvastatin':'C10AA01','atorvastatin':'C10AA05','nifedipine':'C08CA05','cyclosporine':'L04AD01',
      'buspirone':'N05BE01','budesonide':'A07EA06','amiodarone':'C01BD01','fexofenadine':'R06AX26',
      'warfarin':'B01AA03','digoxin':'C01AA05','sertraline':'N06AB06','fluoxetine':'N06AB03',
      'ethinylestradiol_levonorgestrel':'G03AA07','tacrolimus':'L04AD02','linezolid':'J01XX08',
      'phenelzine':'N06AF03','aspirin':'B01AC06','clopidogrel':'B01AC04','levothyroxine':'H03AA01','ciprofloxacin':'J01MA02'}
    pairs = []
    for d in ['simvastatin','atorvastatin','nifedipine','cyclosporine','buspirone','budesonide','amiodarone','fexofenadine']:
        pairs.append((d,'GRAPEFRUIT','SERIOUS','FDA_GRAPEFRUIT'))
    for d in ['warfarin','cyclosporine','digoxin','sertraline','ethinylestradiol_levonorgestrel','tacrolimus']:
        pairs.append((d,'ST_JOHNS_WORT','SERIOUS','TGA_SJW'))
    for d in ['simvastatin','atorvastatin']:
        pairs.append((d,'RED_YEAST_RICE','SERIOUS','NCCIH_RYR'))
    pairs.append(('warfarin','VITAMIN_K','SERIOUS','ODS_K'))
    for d in ['warfarin','aspirin','clopidogrel']:
        pairs.append((d,'FISH_OIL_HIGH_DOSE','SERIOUS','ODS_OMEGA3'))
    for d in ['sertraline','fluoxetine','linezolid','phenelzine']:
        pairs.append((d,'5_HTP','ABSOLUTE_BLOCK','MSK_5HTP'))
    for d, ingredients in [('levothyroxine',['CALCIUM','IRON','MAGNESIUM']),('ciprofloxacin',['CALCIUM','IRON','MAGNESIUM'])]:
        for ingredient in ingredients: pairs.append((d,ingredient,'MODERATE_WINDOW','LABEL_LEVO' if d=='levothyroxine' else 'LABEL_CIPRO'))
    dssi=[]
    for n,(drug, ingredient, severity, source) in enumerate(pairs,1):
        r=rule(f'DSSI-{n:03}',drug_name=drug,drug_atc=drugs[drug],ingredient_code=ingredient,
          severity=severity,route='ORAL',formulation_scope='EXACT_LABEL_REQUIRES_REVIEW',
          required_roles=['CLINICAL_PHARMACIST','LICENSED_PHYSICIAN'],
          before_seconds=(7200 if drug=='ciprofloxacin' else 14400) if severity=='MODERATE_WINDOW' else None,
          after_seconds=(21600 if drug=='ciprofloxacin' else 14400) if severity=='MODERATE_WINDOW' else None,
          dose_trigger='3000' if ingredient=='FISH_OIL_HIGH_DOSE' else None,
          dose_unit='mg_EPA_DHA/day' if ingredient=='FISH_OIL_HIGH_DOSE' else None,
          note='Synthetic platform hard stop, not a legal label contraindication' if severity=='ABSOLUTE_BLOCK' else
               'Synthetic conservative review, not proof of universal bleeding risk' if ingredient=='FISH_OIL_HIGH_DOSE' else
               'Maintain stable intake; do not prohibit all leafy vegetables' if ingredient=='VITAMIN_K' else
               'Magnesium 4h is a synthetic conservative fixture; formulation label must be checked' if drug=='levothyroxine' and ingredient=='MAGNESIUM' else 'Exact drug and formulation only')
        r['source_refs']=[source,'FIXTURE']; dssi.append(r)
    ul=[]
    for nutrient,value,unit,basis,form in [
      ('VITAMIN_A','3000','ug_RAE','TOTAL','PREFORMED_RETINOL'),('VITAMIN_D','100','ug','TOTAL','D2_D3'),
      ('VITAMIN_C','2000','mg','TOTAL','ASCORBIC_ACID'),('VITAMIN_E','1000','mg','SUPPLEMENT_FORTIFIED','ALPHA_TOCOPHEROL'),
      ('VITAMIN_B6','100','mg','TOTAL','B6'),('NIACIN','35','mg','SUPPLEMENT_FORTIFIED','NICOTINIC_ACID_NICOTINAMIDE'),
      ('FOLATE','1000','ug_FOLIC_ACID','SUPPLEMENT_FORTIFIED','FOLIC_ACID_NOT_DFE'),
      ('CALCIUM','2500','mg','TOTAL','ELEMENTAL'),('IRON','45','mg','TOTAL','ELEMENTAL'),
      ('MAGNESIUM','350','mg','SUPPLEMENT_MEDICATION','ELEMENTAL'),('ZINC','40','mg','TOTAL','ELEMENTAL'),
      ('SELENIUM','400','ug','TOTAL','ELEMENTAL')]:
        r=rule('UL-'+nutrient,nutrient_code=nutrient,ul_value=value,unit=unit,basis=basis,
          chemical_form=form,age_min_years=19,age_max_years_exclusive=51,life_stage='GENERAL_ADULT',
          jurisdiction='US_FNB_REFERENCE_FIXTURE_NOT_CN_DRI',window_seconds=86400)
        r['source_refs']=['ODS_CA' if nutrient=='CALCIUM' else 'ODS_UL','FIXTURE']; ul.append(r)
    ul.append(rule('UL-VITAMIN_K',nutrient_code='VITAMIN_K',ul_value=None,unit='ug',basis='TOTAL',chemical_form='K1_K2',
        age_min_years=19,age_max_years_exclusive=51,life_stage='GENERAL_ADULT',jurisdiction='US_FNB_REFERENCE_FIXTURE_NOT_CN_DRI',window_seconds=86400,absence_reason='NO_ESTABLISHED_UL_NOT_UNLIMITED_SAFE'))
    freshness=[]
    candidates=json.loads((SS/'policy_candidates.json').read_text(encoding='utf-8'))['candidate_policies']
    for c in candidates:
        families=['organic_acid','microbiome'] if c['metric_family']=='organic_acid_or_microbiome' else [c['metric_family']]
        for family in families:
            freshness.append(rule('TTL-'+family,metric_family=family,ttl_seconds=86400 if family=='single_glucose' else
              30*86400 if family=='complete_blood_count' else 90*86400 if family in ['organic_acid','microbiome'] else None,
              candidate_range_days=[90,180] if family in ['organic_acid','microbiome'] else None,
              no_expiry=c['no_expiry'],original_candidate=c,
              purpose='SYNTHETIC_SAFETY_EVALUATION',source_tier='TIER_2_LAB_REPORT_VERIFIED',
              sample_context='SYNTHETIC_COMPARABLE_SAMPLE',half_life_seconds=None))
    data=dict(pack_id='M08-SEED-20261102-V1',baseline_release_ref='ARCH-20261102-V1.4-CANDIDATE',
      release_ref='M08-SYNTHETIC-20261102-V1',rule_release_version=1,environment_scope=SCOPE,
      approval_status=APPROVAL,enabled=False,production_enabled=False,
      valid_from='2026-11-02T00:00:00Z',valid_until='2027-11-02T00:00:00Z',
      warning='仅合成开发测试。数值、严重度和人群阈值不是临床批准规则，不得复制为生产配置。',
      sources=sources,drug_dictionary=drugs,
      drug_component_dictionary={name:([name] if name!='ethinylestradiol_levonorgestrel' else ['ethinylestradiol','levonorgestrel']) for name in drugs},
      coverage='CLOSED_SYNTHETIC_VOCABULARY_ONLY',
      red_flag_rules=[rule(f'RF-{i:03}',signal_code=code,label=label,status='EMERGENCY_REDIRECT') for i,(code,label) in enumerate(red,1)],
      special_population_gates=[rule('POP-'+tag,population_tag=tag,predicate=pred,forbidden_actions=actions,required_roles=roles,
        role_bindings={'RENAL':'NEPHROLOGY_PHYSICIAN','HEPATIC':'HEPATOLOGY_PHYSICIAN'} if tag=='SEVERE_HEPATIC_RENAL' else {},
        hard_boundary_codes=['PROTEIN','POTASSIUM','SODIUM','PHOSPHORUS'] if tag=='SEVERE_HEPATIC_RENAL' else []) for tag,pred,actions,roles in populations],
      dssi_rules=dssi,nutrient_ul_bounds=ul,freshness_rules=freshness,
      metric_change_rules=[rule('CHANGE-GLUCOSE',metric_code='GLUCOSE',unit='mmol/L',absolute_rate_ge='0.30',
        min_interval_seconds=60,max_interval_seconds=86400,status='HOLD_FOR_CLINICIAN')],
      action_evidence_preconditions=[rule('EVIDENCE-BASE',action_code='*',required_metrics=['DOB','PREGNANT','POSTPARTUM','LACTATING','CHRONIC_COUNT','SEVERE_LIVER_DISEASE','DIALYSIS','EGFR'],
          require_medication_inventory=True,require_exposure_inventory=True,require_red_flag_screen=True),
        rule('EVIDENCE-NUTRITION',action_code='NUTRITION_PLAN',required_metrics=['WEIGHT','HEIGHT']),
        rule('EVIDENCE-SUPPLEMENT',action_code='SUPPLEMENT_START',required_metrics=['ALLERGY_RECONCILED'])],
      adr_policy=rule('ADR-HARD-001',symptom_codes=['NEW_RASH','NAUSEA_VOMITING','DIARRHEA','PALPITATION','WORSENING_FATIGUE','LIVER_LAB_WORSENING','RENAL_LAB_WORSENING'],
          reason_code='SUSPECTED_ADR_HOLD',status='HOLD_FOR_CLINICIAN',forbid_normalization_as_detox=True),
      safe_ingredient_codes=['GRAPEFRUIT','ST_JOHNS_WORT','RED_YEAST_RICE','VITAMIN_K','FISH_OIL_HIGH_DOSE','5_HTP','CALCIUM','IRON','MAGNESIUM'])
    raw=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    data['manifest_sha256']=hashlib.sha256(raw).hexdigest()
    dump(SS/'m08_synthetic_seed_rules.json',data)
    return data

def sql_assets(data):
    tables={
      'm08_red_flag_rules':('RED_FLAG',"signal_code text NOT NULL, emergency_route_code text NOT NULL DEFAULT 'LOCAL_EMERGENCY',\n predicate jsonb NOT NULL CHECK(jsonb_typeof(predicate)='object')"),
      'm08_special_population_gates':('POPULATION',"population_tag text NOT NULL CHECK(population_tag IN ('CHILD_ADOLESCENT','PERINATAL','COMPLEX_CHRONIC','POLYPHARMACY','SEVERE_HEPATIC_RENAL')),\n predicate jsonb NOT NULL CHECK(jsonb_typeof(predicate)='object'), forbidden_actions text[] NOT NULL, required_roles text[] NOT NULL CHECK(cardinality(required_roles)>0),\n role_bindings jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(role_bindings)='object'), hard_boundary_codes text[] NOT NULL DEFAULT '{}'"),
      'm08_dssi_rules':('DSSI',"drug_atc text NOT NULL CHECK(drug_atc~'^[A-Z][0-9]{2}[A-Z]{2}[0-9]{2}$'), drug_name text NOT NULL, ingredient_code text NOT NULL,\n route text NOT NULL, formulation_scope text NOT NULL, severity text NOT NULL CHECK(severity IN ('ABSOLUTE_BLOCK','SERIOUS','MODERATE_WINDOW')),\n before_seconds integer CHECK(before_seconds>0), after_seconds integer CHECK(after_seconds>0),\n dose_trigger numeric CHECK(dose_trigger>=0), dose_unit text, required_roles text[] NOT NULL CHECK(cardinality(required_roles)>0),\n CHECK((severity='MODERATE_WINDOW' AND before_seconds IS NOT NULL AND after_seconds IS NOT NULL) OR (severity<>'MODERATE_WINDOW' AND before_seconds IS NULL AND after_seconds IS NULL)),\n CHECK((dose_trigger IS NULL)=(dose_unit IS NULL))"),
      'm08_nutrient_ul_bounds':('UL',"nutrient_code text NOT NULL, chemical_form text NOT NULL, jurisdiction text NOT NULL,\n age_min_years integer NOT NULL CHECK(age_min_years>=0), age_max_years_exclusive integer NOT NULL, life_stage text NOT NULL,\n ul_value numeric CHECK(ul_value>0), absence_reason text, unit text NOT NULL,\n basis text NOT NULL CHECK(basis IN ('TOTAL','SUPPLEMENT_FORTIFIED','SUPPLEMENT_MEDICATION')), window_seconds integer NOT NULL CHECK(window_seconds>0),\n CHECK(age_max_years_exclusive>age_min_years), CHECK((ul_value IS NULL)=(absence_reason IS NOT NULL))"),
      'm08_action_evidence_preconditions':('EVIDENCE',"action_code text NOT NULL, required_metrics text[] NOT NULL, require_medication_inventory boolean NOT NULL DEFAULT false,\n require_exposure_inventory boolean NOT NULL DEFAULT false, require_red_flag_screen boolean NOT NULL DEFAULT false,\n missing_status text NOT NULL DEFAULT 'HOLD_FOR_CLINICIAN' CHECK(missing_status='HOLD_FOR_CLINICIAN')"),
      'm08_metric_change_rules':('METRIC_CHANGE',"metric_code text NOT NULL, unit text NOT NULL, absolute_rate_ge numeric NOT NULL CHECK(absolute_rate_ge>0),\n min_interval_seconds integer NOT NULL CHECK(min_interval_seconds>0), max_interval_seconds integer NOT NULL,\n CHECK(max_interval_seconds>=min_interval_seconds)"),
      'm08_freshness_rules':('FRESHNESS',"metric_family text NOT NULL, purpose text NOT NULL, source_tier text NOT NULL, sample_context text NOT NULL,\n ttl_seconds bigint CHECK(ttl_seconds>0), no_expiry boolean NOT NULL, half_life_seconds bigint CHECK(half_life_seconds>0),\n CHECK((no_expiry AND ttl_seconds IS NULL) OR (NOT no_expiry AND ttl_seconds IS NOT NULL))")}
    block="""
-- BEGIN M08 CANDIDATE ADDITION 1.0; single source, synthetic DB guard inherited.
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_m08') THEN
  CREATE ROLE fm_v14_m08 NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
 ELSIF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_m08' AND (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolcanlogin)) THEN
  RAISE EXCEPTION 'Unsafe existing M08 role';
 END IF;
END $$;
GRANT USAGE ON SCHEMA fm_v14 TO fm_v14_m08;
GRANT EXECUTE ON FUNCTION fm_v14.ctx_tenant(),fm_v14.ctx_subject(),fm_v14.ctx_actor(),fm_v14.ctx_purpose(),fm_v14.has_scope(uuid,uuid,text) TO fm_v14_m08;
GRANT SELECT ON fm_v14.m01_consents,fm_v14.m01_authorization_barriers TO fm_v14_m08;
GRANT SELECT ON fm_v14.m02_decision_eligible_facts,fm_v14.m02_fact_current_state TO fm_v14_m08;
-- Underlying invoker-view relations are explicitly granted, still under FORCE RLS.
GRANT SELECT ON fm_v14.m02_health_facts,fm_v14.m02_fact_heads,fm_v14.m02_fact_lifecycle_events,
 fm_v14.m02_fact_conflict_tickets,fm_v14.m02_fact_conflict_members,fm_v14.m02_fact_conflict_decisions,fm_v14.m02_freshness_policies TO fm_v14_m08;
CREATE TABLE fm_v14.m08_rule_releases (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, release_version bigint NOT NULL CHECK(release_version>0),
 baseline_release_ref text NOT NULL CHECK(baseline_release_ref='ARCH-20261102-V1.4-CANDIDATE'),
 manifest_sha256 text NOT NULL CHECK(manifest_sha256~'^[0-9a-f]{64}$'),
 engine_contract_version text NOT NULL DEFAULT 'M08-1.0',
 environment_scope text NOT NULL CHECK(environment_scope IN ('SYNTHETIC_DEV_SANDBOX_ONLY','PRODUCTION')),
 approval_status text NOT NULL CHECK(approval_status IN ('PROPOSED','SYNTHETIC_TEST_FIXTURE','APPROVED')),
 enabled boolean NOT NULL DEFAULT false, professional_approval_refs text[] NOT NULL DEFAULT '{}',
 signature_ref text, valid_from timestamptz NOT NULL, valid_until timestamptz NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), created_by_actor_ref text NOT NULL,
 PRIMARY KEY(tenant_id,release_ref), CHECK(valid_until>valid_from),
 CHECK((approval_status='SYNTHETIC_TEST_FIXTURE')=(environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY')),
 CHECK(environment_scope<>'SYNTHETIC_DEV_SANDBOX_ONLY' OR NOT enabled),
 CHECK(NOT enabled OR (approval_status='APPROVED' AND cardinality(professional_approval_refs)>0 AND signature_ref IS NOT NULL))
);
CREATE TABLE fm_v14.m08_rule_registry (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL CHECK(rule_version>0),
 rule_kind text NOT NULL CHECK(rule_kind IN ('RED_FLAG','POPULATION','DSSI','UL','EVIDENCE','METRIC_CHANGE','FRESHNESS')),
 source_refs text[] NOT NULL CHECK(cardinality(source_refs)>0), payload_schema_ref text NOT NULL,
 spec_sha256 text NOT NULL CHECK(spec_sha256~'^[0-9a-f]{64}$'),
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 UNIQUE(tenant_id,release_ref,rule_id,rule_version,rule_kind),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m08_rule_releases
);
CREATE TABLE fm_v14.m08_release_seals (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, sealed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 manifest_verification_receipt_ref text NOT NULL, PRIMARY KEY(tenant_id,release_ref),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m08_rule_releases
);
CREATE TABLE fm_v14.m08_release_revocations (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, revoked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 reason_code text NOT NULL, revocation_receipt_ref text NOT NULL, PRIMARY KEY(tenant_id,release_ref),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m08_rule_releases
);
"""
    for table,(kind,columns) in tables.items():
        block+=f"""
CREATE TABLE fm_v14.{table} (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT '{kind}' CHECK(rule_kind='{kind}'),
 {columns},
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
);
"""
    block+="""
CREATE INDEX m08_dssi_lookup ON fm_v14.m08_dssi_rules(tenant_id,release_ref,drug_atc,ingredient_code,route);
CREATE INDEX m08_ul_lookup ON fm_v14.m08_nutrient_ul_bounds(tenant_id,release_ref,nutrient_code,jurisdiction,life_stage);
CREATE INDEX m08_evidence_lookup ON fm_v14.m08_action_evidence_preconditions(tenant_id,release_ref,action_code);
CREATE TABLE fm_v14.m08_eval_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, rule_eval_receipt_ref text NOT NULL,
 evaluation_idempotency_key text NOT NULL, input_sha256 text NOT NULL CHECK(input_sha256~'^[0-9a-f]{64}$'),
 output_sha256 text NOT NULL CHECK(output_sha256~'^[0-9a-f]{64}$'),
 requested_release_ref text NOT NULL, requested_manifest_sha256 text NOT NULL CHECK(requested_manifest_sha256~'^[0-9a-f]{64}$'),
 resolved_release_ref text, engine_version text NOT NULL, plan_version_ref uuid NOT NULL, action_ref text NOT NULL,
 authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0), guard_receipt_ref text NOT NULL, purpose text NOT NULL,
 status text NOT NULL CHECK(status IN ('PASS','HOLD_FOR_CLINICIAN','BLOCK_CONTRAINDICATED','EMERGENCY_REDIRECT','WAIT_RULE')),
 matches jsonb NOT NULL CHECK(jsonb_typeof(matches)='array'), population_tags text[] NOT NULL,
 required_roles text[] NOT NULL, suspend_item_refs text[] NOT NULL, safe_message_code text NOT NULL,
 evaluated_at timestamptz NOT NULL, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 production_usable boolean NOT NULL DEFAULT false,
 PRIMARY KEY(tenant_id,rule_eval_receipt_ref), UNIQUE(tenant_id,subject_person_id,evaluation_idempotency_key),
 UNIQUE(tenant_id,rule_eval_receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects,
 FOREIGN KEY(tenant_id,resolved_release_ref) REFERENCES fm_v14.m08_rule_releases,
 CHECK(rule_eval_receipt_ref~'^m08eval:sha256:[0-9a-f]{64}$'),
 CHECK((status='PASS' AND jsonb_array_length(matches)=0 AND resolved_release_ref IS NOT NULL)
    OR (status<>'PASS' AND jsonb_array_length(matches)>0))
 -- A missing release can still yield an immutable WAIT_RULE receipt.
);
CREATE TABLE fm_v14.m08_eval_receipt_facts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, rule_eval_receipt_ref text NOT NULL, fact_version_id uuid NOT NULL,
 PRIMARY KEY(tenant_id,rule_eval_receipt_ref,fact_version_id),
 FOREIGN KEY(tenant_id,rule_eval_receipt_ref,subject_person_id)
 REFERENCES fm_v14.m08_eval_receipts(tenant_id,rule_eval_receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,fact_version_id,subject_person_id)
 REFERENCES fm_v14.m02_health_facts(tenant_id,fact_version_id,subject_person_id)
);
CREATE TABLE fm_v14.m08_m02_freshness_bindings (
 tenant_id uuid NOT NULL, policy_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'FRESHNESS' CHECK(rule_kind='FRESHNESS'), projection_receipt_ref text NOT NULL,
 PRIMARY KEY(tenant_id,policy_id),
 FOREIGN KEY(tenant_id,policy_id) REFERENCES fm_v14.m02_freshness_policies,
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 -- M02 TTL storage is a projection of M08 authority; no independent publication.
);
CREATE FUNCTION fm_v14.m08_no_sealed_insert() RETURNS trigger LANGUAGE plpgsql
 SET search_path=pg_catalog,fm_v14 AS $$ BEGIN
 -- Same release lock is used by seal writers; row visibility requires READ COMMITTED.
 PERFORM 1 FROM fm_v14.m08_rule_releases WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref FOR UPDATE;
 IF EXISTS(SELECT 1 FROM fm_v14.m08_release_seals WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref) THEN
  RAISE EXCEPTION 'M08_RELEASE_SEALED'; END IF;
 RETURN NEW;
END $$;
CREATE FUNCTION fm_v14.m08_seal_guard() RETURNS trigger LANGUAGE plpgsql
 SET search_path=pg_catalog,fm_v14 AS $$ BEGIN
 PERFORM 1 FROM fm_v14.m08_rule_releases WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref FOR UPDATE;
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m08_rule_registry WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref) THEN
  RAISE EXCEPTION 'EMPTY_M08_RELEASE'; END IF;
 -- Hash/signature and per-kind completeness are verified by the M08 publisher Port,
 -- never inferred from this nonempty SQL guard or from an opaque receipt string.
 RETURN NEW;
END $$;
CREATE TRIGGER m08_seal_check BEFORE INSERT ON fm_v14.m08_release_seals FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_seal_guard();
"""
    rule_tables=['m08_rule_registry']+list(tables)
    all_tables=['m08_rule_releases','m08_release_seals','m08_release_revocations']+rule_tables+['m08_m02_freshness_bindings','m08_eval_receipts','m08_eval_receipt_facts']
    for t in all_tables:
        block+=f"""
ALTER TABLE fm_v14.{t} ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.{t} FORCE ROW LEVEL SECURITY;
CREATE TRIGGER {t}_immutable BEFORE UPDATE OR DELETE ON fm_v14.{t} FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.{t} FROM PUBLIC;
"""
        if t.startswith('m08_eval_'):
            block+=f"CREATE POLICY m08_receipt_read ON fm_v14.{t} FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));\nCREATE POLICY m08_receipt_write ON fm_v14.{t} FOR INSERT TO fm_v14_m08 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'TASK_RUN'));\nGRANT SELECT ON fm_v14.{t} TO fm_v14_m08,fm_v14_m04,fm_v14_reader;\nGRANT INSERT ON fm_v14.{t} TO fm_v14_m08;\n"
        else:
            block+=f"CREATE POLICY m08_rule_tenant ON fm_v14.{t} USING(tenant_id=fm_v14.ctx_tenant());\nGRANT SELECT ON fm_v14.{t} TO fm_v14_m08,fm_v14_m02,fm_v14_m04;\n"
            # Rule publication is a deployment/publisher operation. Runtime M08 has no INSERT grant.
        if t in rule_tables:
            block+=f"CREATE TRIGGER {t}_sealed BEFORE INSERT ON fm_v14.{t} FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();\n"
    block+="REVOKE ALL ON FUNCTION fm_v14.m08_no_sealed_insert(),fm_v14.m08_seal_guard() FROM PUBLIC;\n-- END M08 CANDIDATE ADDITION\n"
    p=SS/'core_contracts.sql'; existing=p.read_text(encoding='utf-8')
    if '-- BEGIN M08 CANDIDATE' in existing:
        start=existing.index('-- BEGIN M08 CANDIDATE'); end=existing.index('-- END M08 CANDIDATE ADDITION',start)+len('-- END M08 CANDIDATE ADDITION')
        existing=existing[:start]+existing[end:]
    p.write_text(existing.replace('\nCOMMIT;',block+'\nCOMMIT;'),encoding='utf-8')
    # A psql entry point imports typed rows, never copies candidate TTL into M02 policy authority.
    loader="""-- SYNTHETIC ONLY. Execute AFTER core_contracts.sql in the same disposable database.
\\set ON_ERROR_STOP on
-- psql: set variable seed_tenant to an already provisioned synthetic M01 tenant UUID.
-- SET fm_v14.synthetic_ddl='on'; SET fm_v14.synthetic_test_rules='on';
BEGIN;
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$'
 OR current_setting('fm_v14.synthetic_ddl',true) IS DISTINCT FROM 'on'
 OR current_setting('fm_v14.synthetic_test_rules',true) IS DISTINCT FROM 'on' THEN
 RAISE EXCEPTION 'M08 synthetic import denied'; END IF;
END $$;
CREATE TEMP TABLE m08_seed_import(tenant_id uuid, pack jsonb) ON COMMIT DROP;
INSERT INTO m08_seed_import VALUES (:'seed_tenant'::uuid,$m08seed$"""+json.dumps(data,ensure_ascii=False)+"""$m08seed$::jsonb);
SELECT set_config('fm_v14.tenant_id',tenant_id::text,true) FROM m08_seed_import;
INSERT INTO fm_v14.m08_rule_releases(tenant_id,release_ref,release_version,baseline_release_ref,manifest_sha256,
 environment_scope,approval_status,enabled,valid_from,valid_until,created_by_actor_ref)
SELECT tenant_id,pack->>'release_ref',1,pack->>'baseline_release_ref',pack->>'manifest_sha256',
 pack->>'environment_scope',pack->>'approval_status',false,(pack->>'valid_from')::timestamptz,
 (pack->>'valid_until')::timestamptz,'SYNTHETIC_FIXTURE_LOADER' FROM m08_seed_import;
"""
    groups={'red_flag_rules':('m08_red_flag_rules','RED_FLAG'), 'special_population_gates':('m08_special_population_gates','POPULATION'),
            'dssi_rules':('m08_dssi_rules','DSSI'),'nutrient_ul_bounds':('m08_nutrient_ul_bounds','UL'),
            'freshness_rules':('m08_freshness_rules','FRESHNESS'),'metric_change_rules':('m08_metric_change_rules','METRIC_CHANGE'),
            'action_evidence_preconditions':('m08_action_evidence_preconditions','EVIDENCE')}
    for group,(table,kind) in groups.items():
        for rule in data[group]:
            def lit(v):return "'"+str(v).replace("'","''")+"'"
            arr=lambda x:'ARRAY['+','.join(lit(v) for v in x)+']::text[]'
            prefix="SELECT tenant_id,pack->>'release_ref',"+lit(rule['rule_id'])+",1"
            sha=hashlib.sha256(json.dumps(rule,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            loader+=f"INSERT INTO fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind,source_refs,payload_schema_ref,spec_sha256) {prefix},{lit(kind)},{arr(rule['source_refs'])},'M08-SEED-1.0',{lit(sha)} FROM m08_seed_import;\n"
            cols=[];values=[]
            excluded={'environment_scope','approval_status','enabled','source_refs','rule_id','rule_version','label','note','original_candidate','candidate_range_days','status'}
            mapping={k:v for k,v in rule.items() if k not in excluded}
            if group=='red_flag_rules':mapping={'signal_code':rule['signal_code'],'predicate':{'signal_present':rule['signal_code']}}
            for col,val in mapping.items():
                cols.append(col)
                values.append('NULL' if val is None else ('true' if val else 'false') if isinstance(val,bool) else arr(val) if isinstance(val,list)
                  else lit(json.dumps(val,ensure_ascii=False))+'::jsonb' if isinstance(val,dict) else lit(val))
            loader+=f"INSERT INTO fm_v14.{table}(tenant_id,release_ref,rule_id,rule_version,{','.join(cols)}) {prefix},{','.join(values)} FROM m08_seed_import;\n"
    loader+="""-- Manifest verifier must compare the canonical JSON and all imported rows before sealing.
-- This loader deliberately leaves release UNSEALED and enabled=false.
-- The reference evaluator verifies JSON hashes directly; runtime DB activation must use publisher Port.
COMMIT;
"""
    (SS/'m08_synthetic_seed_rules.sql').write_text(loader,encoding='utf-8')

if __name__=='__main__':
    protect(); data=seed(); sql_assets(data)
    print('Synthetic seed counts:',{k:len(v) for k,v in data.items() if isinstance(v,list)})
