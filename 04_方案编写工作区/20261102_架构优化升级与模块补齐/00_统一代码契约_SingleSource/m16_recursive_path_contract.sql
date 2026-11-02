-- Parameterized SQL for the authenticated M16 read Port. No interpolation.
-- Driver first opens READ COMMITTED READ ONLY, sets verified tenant context,
-- then executes SET LOCAL statement_timeout='1500ms' AS A SEPARATE STATEMENT.
-- Do not assume LIMIT bounds all database work. Timeout cancels => no usable result.
-- $1 tenant UUID, $2 release, $3 start code, $4 pathway, $5 direction,
-- $6 relation allowlist text[], $7 depth, $8 rows, $9 frontier, $10 expansions,
-- $11 include_action_constraints. Validate with M16PathQuery first.
WITH RECURSIVE
params AS MATERIALIZED (
 SELECT $1::uuid tenant_id,$2::text release_ref,$3::text start_code,$4::text pathway,
 $5::text direction,$6::text[] relations,$7::int max_depth,$8::int max_rows,
 $9::int max_frontier,$10::int max_expansions,$11::boolean include_constraints
 WHERE $1::uuid=fm_v14.ctx_tenant() AND $5::text IN ('UPSTREAM','DOWNSTREAM')
 AND $7::int BETWEEN 1 AND 6 AND $8::int BETWEEN 1 AND 200
 AND $9::int BETWEEN 1 AND 1000 AND $10::int BETWEEN 1 AND 5000
 AND fm_v14.m16_release_active($1::uuid,$2::text)
),
walk(node_id,node_path,edge_path,depth) AS (
 SELECT n.node_id,ARRAY[n.node_id],ARRAY[]::uuid[],0
 FROM fm_v14.m16_kg_nodes n JOIN params p USING(tenant_id,release_ref)
 WHERE n.canonical_code=p.start_code AND p.pathway=ANY(n.pathway_codes)
 UNION ALL
 SELECT next_edge.next_node,w.node_path||next_edge.next_node,w.edge_path||next_edge.edge_id,w.depth+1
 FROM walk w CROSS JOIN params p
 CROSS JOIN LATERAL (
  SELECT e.edge_id,CASE WHEN p.direction='DOWNSTREAM' THEN e.to_node_id ELSE e.from_node_id END next_node
  FROM fm_v14.m16_kg_edges e
  WHERE e.tenant_id=p.tenant_id AND e.release_ref=p.release_ref AND e.pathway_code=p.pathway
   AND e.relation_type=ANY(p.relations)
   AND ((p.direction='DOWNSTREAM' AND e.from_node_id=w.node_id) OR (p.direction='UPSTREAM' AND e.to_node_id=w.node_id))
   AND (p.include_constraints OR e.edge_semantics NOT IN ('ACTION_PREREQUISITE','SAFETY_CONSTRAINT'))
   AND NOT (CASE WHEN p.direction='DOWNSTREAM' THEN e.to_node_id ELSE e.from_node_id END)=ANY(w.node_path)
  ORDER BY e.edge_id
 ) next_edge WHERE w.depth<p.max_depth
),
-- This is the first consumer of walk; do not insert a sort/aggregate before this cap.
bounded AS MATERIALIZED (SELECT * FROM walk LIMIT (SELECT max_expansions+1 FROM params)),
frontier AS (SELECT depth,count(*) cnt FROM bounded GROUP BY depth),
stats AS (SELECT count(*) expansions,count(*) FILTER(WHERE depth>0) result_count FROM bounded),
selected AS (SELECT * FROM bounded WHERE depth>0 ORDER BY depth,node_path,edge_path LIMIT (SELECT max_rows FROM params))
SELECT p.release_ref,p.direction,
 CASE WHEN s.expansions>p.max_expansions OR s.result_count>p.max_rows
   OR EXISTS(SELECT 1 FROM frontier f WHERE f.cnt>p.max_frontier) THEN 'TRUNCATED'
   WHEN s.expansions=0 THEN 'NOT_FOUND' ELSE 'OK_WITHIN_BOUNDED_SCOPE' END AS status,
 coalesce((SELECT jsonb_agg(jsonb_build_object('node_path',node_path,'edge_path',edge_path,'depth',depth)
            ORDER BY depth,node_path,edge_path) FROM selected),'[]'::jsonb) AS paths
FROM params p CROSS JOIN stats s;
-- Empty params => WAIT_RELEASE or rejected request at Port; never interpret as CLEAR.
-- A truncated neighborhood is not sufficient evidence for clinical reasoning.
