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

def _m16_sha256_json(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False,
                   separators=(',', ':'), allow_nan=False).encode('utf-8')
    ).hexdigest()


def _m16_sha256_json(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False,
                   separators=(',', ':'), allow_nan=False).encode('utf-8')
    ).hexdigest()


def graph_paths(pack, query:M16PathQuery, *, synthetic_switch=False,
                runtime_scope='PRODUCTION', tenant_ref=None, timeout_occurred=False):
    """Deterministic bounded FIFO BFS reference; synthetic fixture only.

    This is a pure reference implementation, not an authenticated Port.
    SQLSTATE 57014 is represented by timeout_occurred=True and never returns
    partially discovered paths as usable evidence.
    """
    def blocked(status, reason=None):
        return dict(status=status, complete=False, truncation_reason=reason,
                    paths=(), expansions=0, frontier_peak=0,
                    candidate_path_count_lower_bound=0,
                    returned_path_count=0)

    if runtime_scope != 'SYNTHETIC_DEV_SANDBOX_ONLY' or not synthetic_switch:
        return blocked('WAIT_RELEASE', 'SYNTHETIC_SCOPE_REQUIRED')
    if timeout_occurred:
        return blocked('TIMEOUT', 'STATEMENT_TIMEOUT_57014')
    if query.include_action_constraints:
        return blocked('REJECTED', 'M08_RECEIPT_BOUND_PORT_REQUIRED')

    raw = {k: v for k, v in pack.items() if k != 'manifest_sha256'}
    manifest_sha = hashlib.sha256(
        json.dumps(raw, sort_keys=True, ensure_ascii=False,
                   separators=(',', ':'), allow_nan=False).encode('utf-8')
    ).hexdigest()
    if (manifest_sha != pack.get('manifest_sha256')
        or pack.get('enabled') is not False
        or pack.get('approval_status') != 'SYNTHETIC_TEST_FIXTURE'
        or pack.get('environment_scope') != 'SYNTHETIC_DEV_SANDBOX_ONLY'
        or query.release_ref != pack.get('release_ref')):
        return blocked('WAIT_RELEASE', 'RELEASE_MANIFEST_OR_SCOPE_MISMATCH')

    relations = tuple(sorted(set(query.allowed_relations)))
    if len(relations) != len(query.allowed_relations):
        return blocked('REJECTED', 'DUPLICATE_RELATION_CODE')
    if any(not r or not r.isascii() or not r.replace('_', '').isalnum()
           or r.upper() != r for r in relations):
        return blocked('REJECTED', 'INVALID_RELATION_CODE')
    available_relations = {edge['relation_type'] for edge in pack['edges']}
    if not set(relations).issubset(available_relations):
        return blocked('REJECTED', 'RELATION_NOT_IN_RELEASE')

    query_payload = {
        'domain': 'M16-PATH-QUERY-V1',
        'tenant_ref': tenant_ref,
        'release_ref': query.release_ref,
        'manifest_sha256': manifest_sha,
        'start_node_code': query.start_node_code,
        'pathway_code': query.pathway_code,
        'direction': query.direction,
        'allowed_relations': list(relations),
        'max_depth': query.max_depth,
        'max_rows': query.max_rows,
        'max_frontier': query.max_frontier,
        'max_expansions': query.max_expansions,
        'statement_timeout_ms': query.statement_timeout_ms,
        'include_action_constraints': query.include_action_constraints
    }
    query_sha = _m16_sha256_json(query_payload)

    def not_found():
        result_payload = {
            'domain': 'M16-PATH-RESULT-V1',
            'query_sha256': query_sha,
            'status': 'NOT_FOUND',
            'complete': True,
            'truncation_reason': None,
            'expansions': 0,
            'frontier_peak': 0,
            'path_sha256': []
        }
        return dict(status='NOT_FOUND', complete=True, truncation_reason=None,
                    release_ref=query.release_ref, manifest_sha256=manifest_sha,
                    query_sha256=query_sha,
                    result_sha256=_m16_sha256_json(result_payload),
                    paths=(), expansions=0, frontier_peak=0,
                    candidate_path_count_lower_bound=0, returned_path_count=0)

    nodes = {n['canonical_code']: n for n in pack['nodes']}
    if query.start_node_code not in nodes:
        return not_found()
    start_node = nodes[query.start_node_code]
    if query.pathway_code not in start_node['pathway_codes']:
        return not_found()
    if any(ch in query.start_node_code for ch in ('\x1e', '\x1f')):
        return blocked('WAIT_RELEASE', 'NONCANONICAL_NODE_CODE')

    links = {}
    for edge in pack['edges']:
        if edge['pathway_code'] != query.pathway_code:
            continue
        if edge['relation_type'] not in relations:
            continue
        if edge['edge_semantics'] not in ('BIOCHEMICAL', 'ASSOCIATION'):
            continue
        if query.direction == 'DOWNSTREAM':
            source_code, next_code = edge['from_code'], edge['to_code']
        else:
            source_code, next_code = edge['to_code'], edge['from_code']
        if source_code not in nodes or next_code not in nodes:
            return blocked('WAIT_RELEASE', 'GRAPH_REFERENCE_INTEGRITY')
        if query.pathway_code not in nodes[next_code]['pathway_codes']:
            continue
        if any(ch in next_code for ch in ('\x1e', '\x1f')):
            return blocked('WAIT_RELEASE', 'NONCANONICAL_NODE_CODE')
        edge_id = edge['edge_id'].lower()
        if not edge_id.isascii():
            return blocked('WAIT_RELEASE', 'NONCANONICAL_EDGE_ID')
        links.setdefault(source_code, []).append((next_code, edge_id, edge))

    for source_code in links:
        links[source_code].sort(
            key=lambda item: (item[0].encode('utf-8'), item[1].encode('ascii'))
        )

    queue = [{
        'node_ids': (start_node['node_id'],),
        'node_codes': (query.start_node_code,),
        'edge_ids': (),
        'depth': 0
    }]
    head = 0
    paths = []
    expanded = 0
    frontier_peak = 1
    truncation_reason = None
    candidate_path_count_lower_bound = 0

    while head < len(queue):
        if expanded >= query.max_expansions:
            truncation_reason = 'MAX_EXPANSIONS'
            break

        state = queue[head]
        head += 1
        expanded += 1

        if state['depth'] > 0:
            if len(paths) >= query.max_rows:
                truncation_reason = 'MAX_ROWS'
                candidate_path_count_lower_bound = query.max_rows + 1
                break
            paths.append(state)
            candidate_path_count_lower_bound += 1

        if state['depth'] >= query.max_depth:
            continue

        for next_code, edge_id, edge in links.get(state['node_codes'][-1], ()):
            next_node = nodes[next_code]
            if next_node['node_id'] in state['node_ids']:
                continue
            pending = len(queue) - head
            if pending >= query.max_frontier:
                truncation_reason = 'MAX_FRONTIER'
                break
            queue.append({
                'node_ids': state['node_ids'] + (next_node['node_id'],),
                'node_codes': state['node_codes'] + (next_code,),
                'edge_ids': state['edge_ids'] + (edge_id,),
                'depth': state['depth'] + 1
            })
            frontier_peak = max(frontier_peak, len(queue) - head)

        if truncation_reason:
            break

    def path_sort_key(path):
        return (
            '\x1f'.join(path['node_codes']) + '\x1e' +
            '\x1f'.join(path['edge_ids'])
        ).encode('utf-8')

    paths.sort(key=lambda p: (p['depth'], path_sort_key(p)))
    status = 'TRUNCATED' if truncation_reason else 'OK_WITHIN_BOUNDED_SCOPE'

    rendered = []
    path_hashes = []
    for path in paths[:query.max_rows]:
        payload = {
            'domain': 'M16-PATH-V1',
            'release_ref': query.release_ref,
            'manifest_sha256': manifest_sha,
            'pathway_code': query.pathway_code,
            'direction': query.direction,
            'depth': path['depth'],
            'node_codes': list(path['node_codes']),
            'edge_ids': list(path['edge_ids'])
        }
        path_sha = _m16_sha256_json(payload)
        path_hashes.append(path_sha)
        rendered.append({
            'depth': path['depth'],
            'node_ids': tuple(path['node_ids']),
            'node_codes': tuple(path['node_codes']),
            'edge_ids': tuple(path['edge_ids']),
            'path_sha256': path_sha
        })

    result_payload = {
        'domain': 'M16-PATH-RESULT-V1',
        'query_sha256': query_sha,
        'status': status,
        'complete': truncation_reason is None,
        'truncation_reason': truncation_reason,
        'expansions': expanded,
        'frontier_peak': frontier_peak,
        'path_sha256': path_hashes
    }
    return dict(
        status=status,
        complete=truncation_reason is None,
        truncation_reason=truncation_reason,
        release_ref=query.release_ref,
        manifest_sha256=manifest_sha,
        query_sha256=query_sha,
        result_sha256=_m16_sha256_json(result_payload),
        expansions=expanded,
        frontier_peak=frontier_peak,
        candidate_path_count_lower_bound=candidate_path_count_lower_bound,
        returned_path_count=len(rendered),
        paths=tuple(rendered),
        scope='WITHIN_REQUESTED_HOP_AND_RELATION_SCOPE_NOT_CLINICAL_COMPLETENESS'
    )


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
