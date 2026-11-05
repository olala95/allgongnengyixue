from pathlib import Path
B=Path(__file__).resolve().parent;S=B.parents[1]/'00_权威合同_SingleSource'

def main():
    p=S/'core_contracts.sql';s=p.read_text(encoding='utf-8')
    # Core defines append_only; no undefined trigger function is introduced.
    for file in (p,S/'deep_patch_extensions.fragment.sql'):
        t=file.read_text(encoding='utf-8').replace('fm_v14.reject_mutation()','fm_v14.append_only()')
        t=t.replace('value numeric NOT NULL CHECK(value::text', 'value numeric CHECK(value::text')
        t=t.replace("quality_flag text NOT NULL CHECK(quality_flag IN ('VALID','SUSPECT','MISSING')),", "quality_flag text NOT NULL CHECK(quality_flag IN ('VALID','SUSPECT','MISSING')),\n CHECK((quality_flag='MISSING')=(value IS NULL)),")
        file.write_text(t,encoding='utf-8')
    s=p.read_text(encoding='utf-8')
    s=s.replace(" no_expiry boolean NOT NULL DEFAULT false,", " no_expiry boolean NOT NULL DEFAULT false,\n time_basis text NOT NULL DEFAULT 'PRECISE_SAMPLE' CHECK(time_basis IN ('PRECISE_SAMPLE','USER_CONFIRMATION')),\n CHECK(time_basis<>'USER_CONFIRMATION' OR (source_tier='TIER_2B_USER_CONFIRMED_REPORT' AND purpose='DELIVERY_GRADE_0_FOUNDATIONAL')),")
    s=s.replace('DECLARE v bigint; p fm_v14.m02_freshness_policies%ROWTYPE;', 'DECLARE v bigint; p fm_v14.m02_freshness_policies%ROWTYPE; basis_time timestamptz;')
    old="""   -- DATE/UNKNOWN sampling times cannot silently acquire midnight TTL boundaries.
   IF NEW.effective_time IS NULL THEN RAISE EXCEPTION 'TTL_REQUIRES_PRECISE_TIME'; END IF;
   NEW.valid_from=NEW.effective_time;
   NEW.valid_until=CASE WHEN p.no_expiry THEN NULL ELSE NEW.effective_time+make_interval(secs=>p.ttl_seconds::double precision) END;"""
    new="""   IF p.time_basis='USER_CONFIRMATION' THEN
     -- This is confirmation freshness for foundational actions, not sample age.
     IF NEW.source_tier<>'TIER_2B_USER_CONFIRMED_REPORT' OR p.purpose<>'DELIVERY_GRADE_0_FOUNDATIONAL' THEN RAISE EXCEPTION 'CONFIRMATION_POLICY_SCOPE'; END IF;
     basis_time:=(NEW.tier2b_confirmation->>'confirmed_at')::timestamptz;
     IF basis_time IS NULL OR basis_time>clock_timestamp() THEN RAISE EXCEPTION 'VERIFIED_CONFIRMATION_TIME_REQUIRED'; END IF;
   ELSE
     -- DATE/UNKNOWN sampling times cannot silently acquire midnight TTL boundaries.
     IF NEW.effective_time IS NULL THEN RAISE EXCEPTION 'TTL_REQUIRES_PRECISE_TIME'; END IF;
     basis_time:=NEW.effective_time;
   END IF;
   NEW.valid_from=basis_time;
   NEW.valid_until=CASE WHEN p.no_expiry THEN NULL ELSE basis_time+make_interval(secs=>p.ttl_seconds::double precision) END;"""
    assert old in s;s=s.replace(old,new)
    s=s.replace("WHEN f.effective_time>statement_timestamp() THEN 'UNKNOWN'", "WHEN f.effective_time>statement_timestamp() OR f.valid_from>statement_timestamp() THEN 'UNKNOWN'")
    s=s.replace(" CHECK(source_tier<>'TIER_2B_USER_CONFIRMED_REPORT' OR (tier2b_confirmation IS NOT NULL AND", " CHECK(source_tier<>'TIER_2B_USER_CONFIRMED_REPORT' OR coalesce((tier2b_confirmation IS NOT NULL AND")
    s=s.replace("coalesce(length(tier2b_confirmation->>'source_region_ref'),0)>0)))),", "coalesce(length(tier2b_confirmation->>'source_region_ref'),0)>0))),false)),")
    s=s.replace("coalesce(length(tier2b_confirmation->>'user_confirmation_receipt_ref'),0)>0 AND", "coalesce(length(tier2b_confirmation->>'user_confirmation_receipt_ref'),0)>0 AND\n   coalesce(tier2b_confirmation->>'confirmed_at','') ~ '[0-9]T.*(Z|[+-][0-9]{2}:[0-9]{2})$' AND")
    # Finite numeric bounds also enforced in SQL; missing interval is still NULL.
    anchor=" CHECK(lab_ref_low IS NULL OR lab_ref_high IS NULL OR lab_ref_low<=lab_ref_high),"
    guard="\n".join(" CHECK("+x+" IS NULL OR "+x+"::text NOT IN ('NaN','Infinity','-Infinity'))," for x in ('lab_ref_low','lab_ref_high','functional_opt_low','functional_opt_high'))
    s=s.replace(anchor,guard+'\n'+anchor)
    # Declare plan grade before PL/pgSQL rowtype compilation, not at end.
    alter="""ALTER TABLE fm_v14.m11_plan_versions ADD COLUMN delivery_grade text NOT NULL DEFAULT 'DELIVERY_GRADE_1_STANDARD'
 CHECK(delivery_grade IN ('DELIVERY_GRADE_0_FOUNDATIONAL','DELIVERY_GRADE_1_STANDARD'));
"""
    assert alter in s;s=s.replace(alter,'')
    s=s.replace('CREATE TABLE fm_v14.m11_plan_versions (',"CREATE TABLE fm_v14.m11_plan_versions (\n delivery_grade text NOT NULL DEFAULT 'DELIVERY_GRADE_1_STANDARD' CHECK(delivery_grade IN ('DELIVERY_GRADE_0_FOUNDATIONAL','DELIVERY_GRADE_1_STANDARD')),")
    p.write_text(s,encoding='utf-8')
    # Mark the fragment as a historical builder input; canonical SQL is authoritative.
    p=S/'deep_patch_extensions.fragment.sql';t=p.read_text(encoding='utf-8')
    t=t.replace(alter,'-- delivery_grade is declared in core m11_plan_versions CREATE TABLE.\n')
    p.write_text(t,encoding='utf-8')
    print('Fixed confirmation freshness, SQL null safety, finite intervals and trigger references')

if __name__=='__main__':main()
