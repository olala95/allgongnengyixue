"""CR19 per-depth BFS proposal. Only temporary, bounded mechanistic results."""
from cr19_codec_candidate import BUDGETS,VERSION,request_bytes,path_bytes,result_bytes,sha
from uuid import UUID


def reference_bfs(nodes,edges,request,sql_contract_sha256,*,release_queryable=True):
    q=dict(request)
    q['tenant_id']=str(UUID(str(q['tenant_id'])))
    q['allowed_relations']=sorted(q['allowed_relations'])
    raw_request=request_bytes(q)
    if not 1<=q['max_depth']<=6 or not 1<=q['max_rows']<=200 or not 1<=q['max_frontier']<=1000 or not 1<=q['max_expansions']<=5000 or not 1<=q['statement_timeout_ms']<=1500:
        raise ValueError('bounded query required')
    if q['include_action_constraints']:
        raise ValueError('M08_RECEIPT_BOUND_PORT_REQUIRED')
    nodes={str(UUID(str(n['node_id']))):n for n in nodes}
    status='WAIT_RELEASE' if not release_queryable else 'OK_WITHIN_BOUNDED_SCOPE'
    reason=None;discovered=0;peak=0;paths=[]
    starts=[key for key,n in nodes.items() if n['canonical_code']==q['start_node_code'] and q['pathway_code'] in n['pathway_codes']]
    if release_queryable:
        if not set(q['allowed_relations']).issubset({e['relation_type'] for e in edges}):
            raise ValueError('RELATION_NOT_IN_RELEASE')
        if not starts:
            status='NOT_FOUND'
        else:
            current=[([starts[0]],[])]
            discovered=1;peak=1
            while current and status!='TRUNCATED':
                following=[]
                for node_ids,edge_ids in current:
                    depth=len(edge_ids)
                    if depth:
                        if len(paths)>=q['max_rows']:
                            status,reason='TRUNCATED','MAX_ROWS';break
                        paths.append({'depth':depth,'node_ids':node_ids,'edge_ids':edge_ids})
                    if depth>=q['max_depth']:
                        continue
                    neighbors=[]
                    for edge in edges:
                        if edge['relation_type'] not in q['allowed_relations'] or edge['pathway_code']!=q['pathway_code'] or edge['edge_semantics'] not in ('BIOCHEMICAL','ASSOCIATION'):
                            continue
                        source,target=(edge['from_node_id'],edge['to_node_id']) if q['direction']=='DOWNSTREAM' else (edge['to_node_id'],edge['from_node_id'])
                        target=str(UUID(str(target)))
                        if str(UUID(str(source)))==node_ids[-1] and target in nodes and q['pathway_code'] in nodes[target]['pathway_codes']:
                            neighbors.append((str(UUID(str(edge['edge_id']))),target))
                    for edge_id,target in sorted(neighbors,key=lambda row:(UUID(row[0]).bytes,UUID(row[1]).bytes)):
                        if target in node_ids:
                            continue
                        discovered+=1
                        peak=max(peak,len(following)+1)
                        if len(following)+1>q['max_frontier']:
                            status,reason='TRUNCATED','MAX_FRONTIER';break
                        if discovered>q['max_expansions']:
                            status,reason='TRUNCATED','MAX_EXPANSIONS';break
                        following.append((node_ids+[target],edge_ids+[edge_id]))
                    if status=='TRUNCATED':
                        break
                current=sorted(following,key=lambda state:(tuple(UUID(e).bytes for e in state[1]),tuple(UUID(n).bytes for n in state[0])))
            if status=='TRUNCATED':
                paths=[]
            elif not paths:
                status='NOT_FOUND'
    paths.sort(key=lambda p:(p['depth'],tuple(UUID(e).bytes for e in p['edge_ids']),tuple(UUID(n).bytes for n in p['node_ids'])))
    for index,path in enumerate(paths):
        path['path_index']=index
        path['path_sha256']=sha(path_bytes(dict(path,graph_release_ref=q['graph_release_ref'],algorithm_version=VERSION)))
    result=dict(q,status=status,truncation_reason=reason,discovered_states=discovered,max_frontier_seen=peak,
                paths=paths,algorithm_version=VERSION,sql_contract_sha256=sql_contract_sha256,
                clinical_completeness_claim=False,request_sha256=sha(raw_request))
    result['result_sha256']=sha(result_bytes(result))
    return result
