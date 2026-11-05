"""Synthetic deterministic helpers; no external calls, clinical decisions or writes."""
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from urllib.parse import urlsplit,parse_qs
import hashlib,json
from core_schemas import M16PathQuery, M03TrendRequest, M03TrendPoint

OUT_OF_KB_EDGES={
 'RECEIVED':{'RISK_SCREENED','HOLD_FOR_M17'},
 'RISK_SCREENED':{'QUERY_NORMALIZED','HOLD_FOR_M17'},
 'QUERY_NORMALIZED':{'INTERNAL_SEARCHED','WAIT_EXTENSION'},
 'INTERNAL_SEARCHED':{'COVERAGE_ASSESSED'},
 'COVERAGE_ASSESSED':{'COMPLETED_INTERNAL','EXTERNAL_SOURCE_AUTHORIZED','HOLD_FOR_M17'},
 'EXTERNAL_SOURCE_AUTHORIZED':{'FETCHED_BOUNDED','REJECTED'},
 'FETCHED_BOUNDED':{'PENDING_EXPERT_CURATION','REJECTED'},
 'PENDING_EXPERT_CURATION':{'PROVENANCE_VALIDATED','REJECTED'},
 'PROVENANCE_VALIDATED':{'EXPERT_APPROVED','REJECTED','PENDING_EXPERT_CURATION'},
 'EXPERT_APPROVED':{'PUBLISHED_NEW_RELEASE','REJECTED'},
 'PUBLISHED_NEW_RELEASE':{'COMPLETED_REQUERY'},
 'COMPLETED_INTERNAL':set(),'COMPLETED_REQUERY':set(),'HOLD_FOR_M17':set(),
 'WAIT_EXTENSION':set(),'REJECTED':set(),
}
def assert_kb_transition(old,new,*,verified_expert_decision=False,verified_publication=False):
    if new not in OUT_OF_KB_EDGES.get(old,set()):raise ValueError('ILLEGAL_KB_STATE_EDGE')
    if new=='EXPERT_APPROVED' and not verified_expert_decision:raise ValueError('M17_VERIFIED_DECISION_REQUIRED')
    if new=='PUBLISHED_NEW_RELEASE' and not verified_publication:raise ValueError('SEALED_NEW_RELEASE_REQUIRED')

def external_source_allowed(url,source_kind):
    """Exact registered source families, no suffix matching or caller-chosen hosts."""
    try:
        p=urlsplit(url)
        if p.scheme!='https' or p.username or p.password or p.port not in (None,443) or p.fragment:return False
        host=p.hostname;path=p.path
        if '%' in path or '..' in path or '\\' in path:return False
        query=parse_qs(p.query,keep_blank_values=True)
        return bool(
          source_kind=='PUBMED_ENTREZ' and host=='eutils.ncbi.nlm.nih.gov' and path in (
           '/entrez/eutils/esearch.fcgi','/entrez/eutils/efetch.fcgi','/entrez/eutils/esummary.fcgi') and query.get('db')==['pubmed'] or
          source_kind=='NIH_ODS' and host=='ods.od.nih.gov' and path.startswith('/factsheets/') or
          source_kind=='LIVERTOX' and host=='www.ncbi.nlm.nih.gov' and path.rstrip('/') in ('/books/NBK548441','/books/NBK548196') or
          source_kind=='SOCIETY_GUIDELINE' and ((host=='www.thyroid.org' and path.startswith('/')) or
           (host=='webfiles.gi.org' and path.startswith('/links/PCC/'))))
    except ValueError:return False

def out_of_kb_next_action(*,risk_class,internal_hit,version_covered,extensions_ready,export_scrubbed):
    if risk_class not in ('MEDIUM','LOW'):return 'HOLD_FOR_M17'
    if not extensions_ready:return 'WAIT_EXTENSION'
    if internal_hit and version_covered:return 'COMPLETED_INTERNAL'
    return 'EXTERNAL_SOURCE_AUTHORIZED' if export_scrubbed else 'HOLD_FOR_M17'

def graph_paths(pack,query:M16PathQuery,*,synthetic_switch=False,runtime_scope='PRODUCTION'):
    if runtime_scope!='SYNTHETIC_DEV_SANDBOX_ONLY' or not synthetic_switch:
        return dict(status='WAIT_RELEASE',paths=(),complete=False)
    raw={k:v for k,v in pack.items() if k!='manifest_sha256'}
    sha=hashlib.sha256(json.dumps(raw,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    if (sha!=pack['manifest_sha256'] or pack['enabled'] is not False or pack['approval_status']!='SYNTHETIC_TEST_FIXTURE'
        or pack['environment_scope']!='SYNTHETIC_DEV_SANDBOX_ONLY' or query.release_ref!=pack['release_ref']):
        return dict(status='WAIT_RELEASE',paths=(),complete=False)
    nodes={n['canonical_code']:n for n in pack['nodes']}
    if query.start_node_code not in nodes or query.pathway_code not in nodes[query.start_node_code]['pathway_codes']:
        return dict(status='NOT_FOUND',paths=(),complete=True)
    links={}
    for e in sorted(pack['edges'],key=lambda e:e['edge_id']):
        if e['pathway_code']!=query.pathway_code or e['relation_type'] not in query.allowed_relations:continue
        if e['edge_semantics'] in ('ACTION_PREREQUISITE','SAFETY_CONSTRAINT') and not query.include_action_constraints:continue
        a,b=(e['from_code'],e['to_code']) if query.direction=='DOWNSTREAM' else (e['to_code'],e['from_code'])
        links.setdefault(a,[]).append((b,e))
    queue=[dict(node_codes=(query.start_node_code,),edge_ids=(),depth=0)]
    paths=[];expanded=0;truncated=False
    while queue:
        if expanded>=query.max_expansions or len(queue)>query.max_frontier:truncated=True;break
        row=queue.pop(0);expanded+=1
        if row['depth']:
            paths.append(row)
            if len(paths)>query.max_rows:truncated=True;break
        if row['depth']>=query.max_depth:continue
        for b,e in links.get(row['node_codes'][-1],[]):
            if b in row['node_codes']:continue
            queue.append(dict(node_codes=row['node_codes']+(b,),edge_ids=row['edge_ids']+(e['edge_id'],),depth=row['depth']+1))
    return dict(status='TRUNCATED' if truncated else 'OK',complete=not truncated,
      paths=tuple(sorted(paths,key=lambda p:(p['depth'],p['node_codes'],p['edge_ids']))[:query.max_rows]),
      expansions=expanded,scope='WITHIN_REQUESTED_HOP_AND_RELATION_SCOPE_NOT_CLINICAL_COMPLETENESS')

def reciprocal_rank_fusion(lexical,vector,*,k=60,top_k=10):
    """Rank fusion, never evidence strength or disease probability."""
    if not 1<=top_k<=50 or k<1:raise ValueError('BAD_RRF_BOUND')
    scores={}
    with localcontext() as dc:
        dc.prec=50
        for result in [lexical,vector]:
            for rank,item in enumerate(dict.fromkeys(result),1):
                scores[item]=scores.get(item,Decimal(0))+Decimal(1)/Decimal(k+rank)
        return tuple(sorted(scores,key=lambda x:(-scores[x],str(x)))[:top_k])

def normalized_ratio(numerator,denominator,*,same_molar_unit,same_sampling_context,decision_eligible):
    """M07 arithmetic fixture; input normalization/eligibility must be authenticated."""
    if not (same_molar_unit and same_sampling_context and decision_eligible):return None,'NOT_COMPARABLE'
    if not isinstance(numerator,(str,Decimal)) or not isinstance(denominator,(str,Decimal)):return None,'INVALID_VALUE'
    try:a,b=Decimal(numerator),Decimal(denominator)
    except Exception:return None,'INVALID_VALUE'
    if not a.is_finite() or not b.is_finite() or a<0 or b<0:return None,'INVALID_VALUE'
    if b==0:return None,'ZERO_DENOMINATOR'
    with localcontext() as dc:
        dc.prec=50
        return format(a/b,'f'),'EXACT_DECIMAL_OPERATOR_CONTEXT_50'

def trend_summary(request:M03TrendRequest,points:tuple[M03TrendPoint,...]):
    """Known-at selection is independent from current authority to display/use."""
    heads={}
    for p in points:
        if p.metric_code!=request.metric_code or p.recorded_time>request.known_at:continue
        prior=heads.get(p.fact_id)
        if prior is None or (p.recorded_time,p.version_no)>(prior.recorded_time,prior.version_no):heads[p.fact_id]=p
    chosen=[];excluded=[]
    for p in heads.values():
        allowed=p.historical_display_allowed if request.mode=='HISTORICAL_DISPLAY' else p.decision_eligible
        if (not allowed or p.current_lifecycle_state in ('WITHDRAWN','CONFLICT_PENDING') or
            (request.mode=='CURRENT_DECISION' and p.current_lifecycle_state=='SUPERSEDED')):
            excluded.append(str(p.fact_version_ref));continue
        if p.effective_time is None or p.time_precision not in ('SECOND','MINUTE'):
            excluded.append(str(p.fact_version_ref));continue
        if request.effective_from<=p.effective_time<request.effective_until and p.effective_time<=request.as_of:chosen.append(p)
    chosen.sort(key=lambda p:(p.effective_time,str(p.fact_version_ref)))
    if len(chosen)>request.max_points:return dict(status='TRUNCATED',change_rate=None,reason='POINT_BUDGET_EXCEEDED',fact_version_refs=())
    refs=tuple(str(p.fact_version_ref) for p in chosen)
    if len(chosen)<2:return dict(status='INSUFFICIENT',change_rate=None,reason='FEWER_THAN_TWO_COMPARABLE_POINTS',fact_version_refs=refs)
    if any(p.value is None or not p.value.is_finite() for p in chosen) or len({(p.unit,p.sample_context) for p in chosen})!=1 or chosen[0].unit is None:
        return dict(status='NOT_COMPARABLE',change_rate=None,reason='UNIT_METHOD_OR_VALUE_MISMATCH',fact_version_refs=refs)
    if chosen[-1].effective_time<=chosen[0].effective_time or chosen[0].value==0:
        return dict(status='NOT_COMPARABLE',change_rate=None,reason='ZERO_BASE_OR_SAME_TIME',fact_version_refs=refs)
    with localcontext() as dc:
        dc.prec=50;rate=(chosen[-1].value-chosen[0].value)/abs(chosen[0].value)
    return dict(status='DESCRIPTIVE_ONLY',change_rate=format(rate,'f'),fact_version_refs=refs,excluded_refs=tuple(excluded),
       clinical_significance='REQUIRES_M08_RULE_EVAL',causal_inference=False)
