"""Offline design example only, not the deployed M17 judge or a signature verifier."""
import re
def verdict(expected_ids,results,*,positive_required,positive_observed,coverage_complete,isolation_verified):
    if any(x.get('status')=='FAIL' or x.get('violations',0)>0 for x in results):return 'FAIL'
    ids=[x['assertion_id'] for x in results]
    if len(ids)!=len(set(ids)):return 'FAIL'
    if not expected_ids or set(ids)!=set(expected_ids):return 'BLOCKED'
    if not coverage_complete or not isolation_verified or positive_required<=0 or positive_observed!=positive_required:return 'BLOCKED'
    if any(x.get('status')!='PASS' or x.get('denominator',0)<=0 or not re.fullmatch('[a-f0-9]{64}',x.get('evidence_sha256','')) for x in results):return 'BLOCKED'
    return 'PASS'
