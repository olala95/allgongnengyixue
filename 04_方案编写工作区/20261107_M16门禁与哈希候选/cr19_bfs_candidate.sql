-- CR19 FIFO per-depth BFS proposal; no persistent result or second receipt table.
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_m16cr20_[a-z0-9_]+$' THEN
  RAISE EXCEPTION 'CR19_DISPOSABLE_DATABASE_REQUIRED';
 END IF;
END $$;
CREATE FUNCTION fm_v14.m16_bounded_bfs_v2_candidate(
 p_tenant_id uuid,p_release_ref text,p_start_code text,p_pathway text,p_direction text,p_relations text[],
 p_max_depth integer,p_max_rows integer,p_max_frontier integer,p_max_expansions integer,
 p_include_action_constraints boolean,p_statement_timeout_ms integer
) RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY INVOKER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE
 v_start record;v_state fm_v14.m16_bfs_state;v_next record;
 v_current fm_v14.m16_bfs_state[]:='{}';v_following fm_v14.m16_bfs_state[]:='{}';
 v_paths fm_v14.m16_bfs_path[]:='{}';
 v_status text:='OK_WITHIN_BOUNDED_SCOPE';v_reason text;
 v_discovered integer:=0;v_peak integer:=0;v_relations text[];
 v_request jsonb;v_result jsonb;v_paths_json jsonb:='[]';
 v_sql_sha text:=current_setting('fm_v14.cr19_sql_contract_sha256',true);
 v_algorithm text:='M16-BFS-V2-CANDIDATE';
BEGIN
 IF p_tenant_id IS DISTINCT FROM fm_v14.ctx_tenant() OR fm_v14.ctx_actor() IS NULL
 OR NOT(pg_has_role(current_user,'fm_v14_m04','member') OR pg_has_role(current_user,'fm_v14_m16','member')) THEN
  RAISE EXCEPTION 'M16_READ_SCOPE_DENIED';
 END IF;
 IF p_max_depth IS NULL OR p_max_depth NOT BETWEEN 1 AND 6
 OR p_max_rows IS NULL OR p_max_rows NOT BETWEEN 1 AND 200
 OR p_max_frontier IS NULL OR p_max_frontier NOT BETWEEN 1 AND 1000
 OR p_max_expansions IS NULL OR p_max_expansions NOT BETWEEN 1 AND 5000
 OR p_statement_timeout_ms IS NULL OR p_statement_timeout_ms NOT BETWEEN 1 AND 1500
 OR p_direction IS NULL OR p_direction NOT IN ('UPSTREAM','DOWNSTREAM')
 OR p_pathway IS NULL OR p_pathway NOT IN ('ONE_CARBON','TCA_ENERGY','BIOTRANSFORMATION','TRYPTOPHAN','GUT_BRAIN','ENDOCRINE')
 OR p_release_ref IS NULL OR p_start_code IS NULL OR p_include_action_constraints IS NULL THEN
  RAISE EXCEPTION 'M16_INVALID_PATH_QUERY';
 END IF;
 IF p_include_action_constraints THEN RAISE EXCEPTION 'M08_RECEIPT_BOUND_PORT_REQUIRED';END IF;
 IF extract(epoch FROM current_setting('statement_timeout')::interval)*1000<>p_statement_timeout_ms THEN
  RAISE EXCEPTION 'TRUSTED_TIMEOUT_CONTEXT_REQUIRED';
 END IF;
 IF v_sql_sha IS NULL OR v_sql_sha !~ '^[0-9a-f]{64}$' THEN RAISE EXCEPTION 'SQL_ARTIFACT_BINDING_REQUIRED';END IF;
 SELECT array_agg(r ORDER BY r COLLATE "C") INTO v_relations FROM unnest(p_relations) r;
 v_request:=jsonb_build_object('tenant_id',p_tenant_id,'graph_release_ref',p_release_ref,'start_node_code',p_start_code,
  'pathway_code',p_pathway,'direction',p_direction,'allowed_relations',v_relations,
  'max_depth',p_max_depth,'max_rows',p_max_rows,'max_frontier',p_max_frontier,'max_expansions',p_max_expansions,
  'statement_timeout_ms',p_statement_timeout_ms,'include_action_constraints',p_include_action_constraints);
 -- Validate the same versioned byte contract even on a WAIT result.
 PERFORM fm_v14.m16_candidate_request_bytes(v_request);
 IF NOT fm_v14.m16_release_queryable(p_tenant_id,p_release_ref) THEN
  v_status:='WAIT_RELEASE';
 ELSE
  IF EXISTS(SELECT 1 FROM unnest(v_relations) r WHERE NOT EXISTS(SELECT 1 FROM fm_v14.m16_kg_edges e
     WHERE e.tenant_id=p_tenant_id AND e.release_ref=p_release_ref AND e.relation_type=r)) THEN
   RAISE EXCEPTION 'RELATION_NOT_IN_RELEASE';
  END IF;
  SELECT node_id,canonical_code INTO v_start FROM fm_v14.m16_kg_nodes
   WHERE tenant_id=p_tenant_id AND release_ref=p_release_ref AND canonical_code=p_start_code AND p_pathway=ANY(pathway_codes);
  IF NOT FOUND THEN v_status:='NOT_FOUND';
  ELSE
   v_current:=ARRAY[ROW(v_start.node_id,v_start.canonical_code,ARRAY[v_start.node_id],ARRAY[v_start.canonical_code],ARRAY[]::uuid[],0)::fm_v14.m16_bfs_state];
   v_discovered:=1;v_peak:=1;
   <<bfs>>
   WHILE cardinality(v_current)>0 LOOP
    v_following:='{}';
    FOREACH v_state IN ARRAY v_current LOOP
     IF v_state.depth>0 THEN
      IF cardinality(v_paths)>=p_max_rows THEN v_status:='TRUNCATED';v_reason:='MAX_ROWS';EXIT bfs;END IF;
      v_paths:=array_append(v_paths,ROW(v_state.depth,v_state.node_ids,v_state.node_codes,v_state.edge_ids,NULL)::fm_v14.m16_bfs_path);
     END IF;
     IF v_state.depth>=p_max_depth THEN CONTINUE;END IF;
     FOR v_next IN
      SELECT e.edge_id,n.node_id,n.canonical_code
      FROM fm_v14.m16_kg_edges e JOIN fm_v14.m16_kg_nodes n ON n.tenant_id=e.tenant_id AND n.release_ref=e.release_ref
       AND n.node_id=CASE WHEN p_direction='DOWNSTREAM' THEN e.to_node_id ELSE e.from_node_id END
      WHERE e.tenant_id=p_tenant_id AND e.release_ref=p_release_ref AND e.pathway_code=p_pathway
       AND e.relation_type=ANY(v_relations) AND e.edge_semantics IN ('BIOCHEMICAL','ASSOCIATION') AND p_pathway=ANY(n.pathway_codes)
       AND ((p_direction='DOWNSTREAM' AND e.from_node_id=v_state.node_id) OR (p_direction='UPSTREAM' AND e.to_node_id=v_state.node_id))
      ORDER BY e.edge_id,n.node_id
     LOOP
      IF v_next.node_id=ANY(v_state.node_ids) THEN CONTINUE;END IF;
      v_discovered:=v_discovered+1;v_peak:=greatest(v_peak,cardinality(v_following)+1);
      IF cardinality(v_following)+1>p_max_frontier THEN v_status:='TRUNCATED';v_reason:='MAX_FRONTIER';EXIT bfs;END IF;
      IF v_discovered>p_max_expansions THEN v_status:='TRUNCATED';v_reason:='MAX_EXPANSIONS';EXIT bfs;END IF;
      v_following:=array_append(v_following,ROW(v_next.node_id,v_next.canonical_code,
       v_state.node_ids||v_next.node_id,v_state.node_codes||v_next.canonical_code,
       v_state.edge_ids||v_next.edge_id,v_state.depth+1)::fm_v14.m16_bfs_state);
     END LOOP;
    END LOOP;
    SELECT coalesce(array_agg(s ORDER BY s.edge_ids,s.node_ids),'{}') INTO v_current FROM unnest(v_following) s;
   END LOOP bfs;
   IF v_status<>'TRUNCATED' AND cardinality(v_paths)=0 THEN v_status:='NOT_FOUND';END IF;
  END IF;
 END IF;
 IF v_status<>'TRUNCATED' THEN
  SELECT coalesce(jsonb_agg(item ORDER BY idx),'[]') INTO v_paths_json FROM (
   SELECT idx,jsonb_build_object('path_index',idx,'depth',depth,'node_ids',node_ids,'edge_ids',edge_ids,
    'path_sha256',encode(sha256(fm_v14.m16_candidate_path_bytes(jsonb_build_object(
      'graph_release_ref',p_release_ref,'path_index',idx,'depth',depth,'node_ids',node_ids,
      'edge_ids',edge_ids,'algorithm_version',v_algorithm))),'hex')) AS item
   FROM (SELECT p.depth,p.node_ids,p.edge_ids,(row_number() OVER(ORDER BY p.depth,p.edge_ids,p.node_ids)-1)::integer AS idx FROM unnest(v_paths) p) ordered
  ) hashed;
 END IF;
 v_result:=v_request||jsonb_build_object('status',v_status,'truncation_reason',v_reason,
  'discovered_states',v_discovered,'max_frontier_seen',v_peak,'paths',v_paths_json,
  'algorithm_version',v_algorithm,'sql_contract_sha256',v_sql_sha,'clinical_completeness_claim',false,
  'request_sha256',encode(sha256(fm_v14.m16_candidate_request_bytes(v_request)),'hex'));
 RETURN v_result||jsonb_build_object('result_sha256',encode(sha256(fm_v14.m16_candidate_result_bytes(v_result)),'hex'),
  'executed_at',statement_timestamp());
END $$;
REVOKE ALL ON FUNCTION fm_v14.m16_bounded_bfs_v2_candidate(uuid,text,text,text,text,text[],integer,integer,integer,integer,boolean,integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m16_bounded_bfs_v2_candidate(uuid,text,text,text,text,text[],integer,integer,integer,integer,boolean,integer) TO fm_v14_m04,fm_v14_m16;
