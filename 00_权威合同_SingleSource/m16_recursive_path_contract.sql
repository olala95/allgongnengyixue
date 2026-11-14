-- M16 bounded deterministic BFS contract; parameterized authenticated ReadPort only.
-- Apply only after the core_contracts.sql candidate has created fm_v14 and M16 graph tables.
-- Driver opens READ COMMITTED READ ONLY; sets verified tenant/actor context; then:
--   SET LOCAL statement_timeout = min(request.statement_timeout_ms, 1500) as a separate statement.
-- SQLSTATE 57014 => rollback and return TIMEOUT with no usable partial paths.
-- No dynamic SQL, no user-provided identifiers, no pgcrypto dependency.
-- Synthetic fixture reads additionally require:
--   fm_v14.synthetic_path_query='on', fm_v14_synthetic_* database,
--   and current_user membership in fm_v14_m04 or fm_v14_m16.
-- p_include_action_constraints=true is rejected until an exact M08 receipt is added to M16PathQuery.

DO $$
BEGIN
 IF to_regtype('fm_v14.m16_bfs_state') IS NULL THEN
  EXECUTE 'CREATE TYPE fm_v14.m16_bfs_state AS (
    node_id uuid, node_code text, node_ids uuid[], node_codes text[],
    edge_ids uuid[], depth integer
  )';
 END IF;
 IF to_regtype('fm_v14.m16_bfs_path') IS NULL THEN
  EXECUTE 'CREATE TYPE fm_v14.m16_bfs_path AS (
    depth integer, node_ids uuid[], node_codes text[],
    edge_ids uuid[], sort_key bytea
  )';
 END IF;
END $$;

CREATE OR REPLACE FUNCTION fm_v14.m16_path_sort_key(
 p_node_codes text[], p_edge_ids uuid[]
) RETURNS bytea
LANGUAGE sql IMMUTABLE STRICT
SET search_path=pg_catalog AS $$
 SELECT convert_to(
   array_to_string(p_node_codes,chr(31)) || chr(30) ||
   array_to_string(p_edge_ids,chr(31)),
   'UTF8'
 )
$$;

CREATE OR REPLACE FUNCTION fm_v14.m16_bounded_bfs(
 p_tenant_id uuid,
 p_release_ref text,
 p_start_code text,
 p_pathway text,
 p_direction text,
 p_relations text[],
 p_max_depth integer,
 p_max_rows integer,
 p_max_frontier integer,
 p_max_expansions integer,
 p_include_action_constraints boolean
) RETURNS jsonb
LANGUAGE plpgsql STABLE
SECURITY INVOKER
SET search_path=pg_catalog,fm_v14
AS $$
DECLARE
 v_start record;
 v_state fm_v14.m16_bfs_state;
 v_next record;
 v_queue fm_v14.m16_bfs_state[] := ARRAY[]::fm_v14.m16_bfs_state[];
 v_paths fm_v14.m16_bfs_path[] := ARRAY[]::fm_v14.m16_bfs_path[];
 v_head integer := 1;
 v_expansions integer := 0;
 v_frontier integer := 0;
 v_frontier_peak integer := 0;
 v_candidate_path_count integer := 0;
 v_status text := 'OK_WITHIN_BOUNDED_SCOPE';
 v_reason text := NULL;
 v_manifest_sha256 text;
 v_paths_json jsonb := '[]'::jsonb;
 v_returned integer := 0;
BEGIN
 IF p_tenant_id IS DISTINCT FROM fm_v14.ctx_tenant()
    OR fm_v14.ctx_actor() IS NULL
    OR NOT (pg_has_role(current_user,'fm_v14_m04','member')
            OR pg_has_role(current_user,'fm_v14_m16','member')) THEN
   RAISE EXCEPTION 'M16_READ_SCOPE_DENIED';
 END IF;

 IF p_release_ref IS NULL OR p_start_code IS NULL
    OR p_pathway IS NULL
    OR p_pathway NOT IN ('ONE_CARBON','TCA_ENERGY','BIOTRANSFORMATION',
                         'TRYPTOPHAN','GUT_BRAIN','ENDOCRINE')
    OR p_direction IS NULL
    OR p_direction NOT IN ('UPSTREAM','DOWNSTREAM')
    OR p_relations IS NULL OR cardinality(p_relations)=0
    OR p_max_depth IS NULL OR p_max_depth NOT BETWEEN 1 AND 6
    OR p_max_rows IS NULL OR p_max_rows NOT BETWEEN 1 AND 200
    OR p_max_frontier IS NULL OR p_max_frontier NOT BETWEEN 1 AND 1000
    OR p_max_expansions IS NULL OR p_max_expansions NOT BETWEEN 1 AND 5000
    OR p_include_action_constraints IS NULL THEN
   RAISE EXCEPTION 'M16_INVALID_PATH_QUERY';
 END IF;

 IF p_include_action_constraints THEN
   RAISE EXCEPTION 'M16_CONSTRAINT_QUERY_REQUIRES_M08_RECEIPT_BOUND_PORT';
 END IF;

 IF EXISTS (
   SELECT 1 FROM unnest(p_relations) AS u(relation_code)
   WHERE relation_code IS NULL OR relation_code !~ '^[A-Z0-9_]+$'
 ) THEN
   RAISE EXCEPTION 'M16_INVALID_RELATION_CODE';
 END IF;

 IF cardinality(p_relations) <>
    (SELECT count(DISTINCT relation_code)
     FROM unnest(p_relations) AS u(relation_code)) THEN
   RAISE EXCEPTION 'M16_DUPLICATE_RELATION_CODE';
 END IF;

 IF NOT fm_v14.m16_release_queryable(p_tenant_id,p_release_ref) THEN
   RETURN jsonb_build_object(
     'status','WAIT_RELEASE','complete',false,
     'truncation_reason',NULL,'paths','[]'::jsonb
   );
 END IF;

 SELECT manifest_sha256 INTO v_manifest_sha256
 FROM fm_v14.m16_knowledge_releases
 WHERE tenant_id=p_tenant_id AND release_ref=p_release_ref;

 IF EXISTS (
   SELECT 1
   FROM unnest(p_relations) AS u(relation_code)
   WHERE NOT EXISTS (
     SELECT 1 FROM fm_v14.m16_kg_edges e
     WHERE e.tenant_id=p_tenant_id
       AND e.release_ref=p_release_ref
       AND e.relation_type=u.relation_code
   )
 ) THEN
   RAISE EXCEPTION 'M16_RELATION_NOT_IN_RELEASE';
 END IF;

 SELECT n.node_id,n.canonical_code
 INTO v_start
 FROM fm_v14.m16_kg_nodes n
 WHERE n.tenant_id=p_tenant_id
   AND n.release_ref=p_release_ref
   AND n.canonical_code=p_start_code
   AND p_pathway=ANY(n.pathway_codes);

 IF NOT FOUND THEN
   RETURN jsonb_build_object(
     'status','NOT_FOUND','complete',true,
     'release_ref',p_release_ref,
     'manifest_sha256',v_manifest_sha256,
     'expansions',0,'frontier_peak',0,
     'candidate_path_count_lower_bound',0,
     'returned_path_count',0,'paths','[]'::jsonb
   );
 END IF;

 IF position(chr(30) in v_start.canonical_code)>0
    OR position(chr(31) in v_start.canonical_code)>0 THEN
   RAISE EXCEPTION 'M16_NONCANONICAL_NODE_CODE';
 END IF;

 v_queue := ARRAY[
   ROW(
     v_start.node_id,
     v_start.canonical_code,
     ARRAY[v_start.node_id]::uuid[],
     ARRAY[v_start.canonical_code]::text[],
     ARRAY[]::uuid[],
     0
   )::fm_v14.m16_bfs_state
 ];
 v_frontier_peak := 1;

 <<bfs_loop>>
 WHILE v_head <= cardinality(v_queue) LOOP
   v_frontier := cardinality(v_queue)-v_head+1;
   v_frontier_peak := greatest(v_frontier_peak,v_frontier);

   IF v_expansions >= p_max_expansions THEN
     v_status := 'TRUNCATED';
     v_reason := 'MAX_EXPANSIONS';
     EXIT bfs_loop;
   END IF;

   v_state := v_queue[v_head];
   v_head := v_head+1;
   v_expansions := v_expansions+1;

   IF v_state.depth>0 THEN
     IF cardinality(v_paths)>=p_max_rows THEN
       v_candidate_path_count := p_max_rows+1;
       v_status := 'TRUNCATED';
       v_reason := 'MAX_ROWS';
       EXIT bfs_loop;
     END IF;

     v_paths := array_append(
       v_paths,
       ROW(
         v_state.depth,
         v_state.node_ids,
         v_state.node_codes,
         v_state.edge_ids,
         fm_v14.m16_path_sort_key(v_state.node_codes,v_state.edge_ids)
       )::fm_v14.m16_bfs_path
     );
     v_candidate_path_count := v_candidate_path_count+1;
   END IF;

   IF v_state.depth>=p_max_depth THEN
     CONTINUE;
   END IF;

   FOR v_next IN
     SELECT e.edge_id,
            n.node_id AS next_node_id,
            n.canonical_code AS next_node_code
     FROM fm_v14.m16_kg_edges e
     JOIN fm_v14.m16_kg_nodes n
       ON n.tenant_id=e.tenant_id
      AND n.release_ref=e.release_ref
      AND n.node_id=CASE
        WHEN p_direction='DOWNSTREAM' THEN e.to_node_id
        ELSE e.from_node_id
      END
     WHERE e.tenant_id=p_tenant_id
       AND e.release_ref=p_release_ref
       AND e.pathway_code=p_pathway
       AND e.relation_type=ANY(p_relations)
       AND e.edge_semantics IN ('BIOCHEMICAL','ASSOCIATION')
       AND p_pathway=ANY(n.pathway_codes)
       AND (
         (p_direction='DOWNSTREAM' AND e.from_node_id=v_state.node_id)
         OR
         (p_direction='UPSTREAM' AND e.to_node_id=v_state.node_id)
       )
     ORDER BY n.canonical_code COLLATE "C",e.edge_id
   LOOP
     IF v_next.next_node_id=ANY(v_state.node_ids) THEN
       CONTINUE;
     END IF;

     IF position(chr(30) in v_next.next_node_code)>0
        OR position(chr(31) in v_next.next_node_code)>0 THEN
       RAISE EXCEPTION 'M16_NONCANONICAL_NODE_CODE';
     END IF;

     v_frontier := cardinality(v_queue)-v_head+1;
     IF v_frontier>=p_max_frontier THEN
       v_status := 'TRUNCATED';
       v_reason := 'MAX_FRONTIER';
       EXIT bfs_loop;
     END IF;

     v_queue := array_append(
       v_queue,
       ROW(
         v_next.next_node_id,
         v_next.next_node_code,
         v_state.node_ids || v_next.next_node_id,
         v_state.node_codes || v_next.next_node_code,
         v_state.edge_ids || v_next.edge_id,
         v_state.depth+1
       )::fm_v14.m16_bfs_state
     );

     v_frontier := cardinality(v_queue)-v_head+1;
     v_frontier_peak := greatest(v_frontier_peak,v_frontier);
   END LOOP;
 END LOOP bfs_loop;

 SELECT coalesce(
   jsonb_agg(
     jsonb_build_object(
       'depth',x.depth,
       'node_ids',x.node_ids,
       'node_codes',x.node_codes,
       'edge_ids',x.edge_ids
     )
     ORDER BY x.depth,x.sort_key
   ),
   '[]'::jsonb
 )
 INTO v_paths_json
 FROM (
   SELECT p.depth,p.node_ids,p.node_codes,p.edge_ids,p.sort_key
   FROM unnest(v_paths) AS p
   ORDER BY p.depth,p.sort_key
   LIMIT p_max_rows
 ) x;

 v_returned := jsonb_array_length(v_paths_json);

 RETURN jsonb_build_object(
   'status',v_status,
   'complete',v_status='OK_WITHIN_BOUNDED_SCOPE',
   'truncation_reason',v_reason,
   'release_ref',p_release_ref,
   'manifest_sha256',v_manifest_sha256,
   'pathway_code',p_pathway,
   'direction',p_direction,
   'max_depth',p_max_depth,
   'max_rows',p_max_rows,
   'max_frontier',p_max_frontier,
   'max_expansions',p_max_expansions,
   'expansions',v_expansions,
   'frontier_peak',v_frontier_peak,
   'candidate_path_count_lower_bound',v_candidate_path_count,
   'returned_path_count',v_returned,
   'paths',v_paths_json,
   'scope','WITHIN_REQUESTED_HOP_AND_RELATION_SCOPE_NOT_CLINICAL_COMPLETENESS'
 );
END;
$$;

REVOKE ALL ON FUNCTION fm_v14.m16_path_sort_key(text[],uuid[]) FROM PUBLIC;
REVOKE ALL ON FUNCTION fm_v14.m16_bounded_bfs(uuid,text,text,text,text,text[],integer,integer,integer,integer,boolean) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m16_path_sort_key(text[],uuid[]) TO fm_v14_m04,fm_v14_m16;
GRANT EXECUTE ON FUNCTION fm_v14.m16_bounded_bfs(uuid,text,text,text,text,text[],integer,integer,integer,integer,boolean)
 TO fm_v14_m04,fm_v14_m16;

COMMENT ON FUNCTION fm_v14.m16_bounded_bfs(uuid,text,text,text,text,text[],integer,integer,integer,integer,boolean)
 IS 'Bounded deterministic FIFO BFS. Caller maps SQLSTATE 57014 to TIMEOUT; truncated paths are never complete evidence.';
