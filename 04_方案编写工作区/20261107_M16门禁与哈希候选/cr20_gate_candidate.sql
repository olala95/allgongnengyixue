-- Review candidate only. Apply exclusively in a disposable synthetic PG16 DB.
-- No production migration or Owner signature is implied by this test patch.
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_m16cr20_[a-z0-9_]+$' THEN
  RAISE EXCEPTION 'CR20_DISPOSABLE_DATABASE_REQUIRED';
 END IF;
END $$;

CREATE OR REPLACE FUNCTION fm_v14.m16_release_active(t uuid,r text) RETURNS boolean LANGUAGE sql STABLE
 SET search_path=pg_catalog,fm_v14 AS $$
 SELECT EXISTS(SELECT 1 FROM fm_v14.m16_knowledge_releases k
  JOIN fm_v14.m16_release_seals s USING(tenant_id,release_ref)
  WHERE k.tenant_id=t AND k.release_ref=r AND k.environment_scope='PRODUCTION'
   AND k.approval_status='APPROVED' AND k.enabled AND k.valid_from<=statement_timestamp() AND statement_timestamp()<k.valid_until
   AND NOT EXISTS(SELECT 1 FROM fm_v14.m16_release_revocations v WHERE v.tenant_id=t AND v.release_ref=r))
$$;

CREATE OR REPLACE FUNCTION fm_v14.m16_release_queryable(t uuid,r text) RETURNS boolean
LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog,fm_v14 AS $$
 SELECT t=fm_v14.ctx_tenant() AND fm_v14.ctx_actor() IS NOT NULL
 AND (pg_has_role(current_user,'fm_v14_m04','member') OR pg_has_role(current_user,'fm_v14_m16','member'))
 AND (fm_v14.m16_release_active(t,r) OR (
  current_database() ~ '^fm_v14_synthetic_[a-z0-9_]+$'
  AND current_setting('fm_v14.synthetic_path_query',true)='on'
  AND pg_current_xact_id_if_assigned() IS NOT NULL
  AND current_setting('fm_v14.synthetic_transaction',true)=pg_current_xact_id_if_assigned()::text
  AND EXISTS(SELECT 1 FROM fm_v14.m16_knowledge_releases k
   JOIN fm_v14.m16_release_seals s USING(tenant_id,release_ref)
   WHERE k.tenant_id=t AND k.release_ref=r
    AND k.environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY'
    AND k.approval_status='SYNTHETIC_TEST_FIXTURE' AND NOT k.enabled
    AND k.valid_from<=statement_timestamp() AND statement_timestamp()<k.valid_until
    AND NOT EXISTS(SELECT 1 FROM fm_v14.m16_release_revocations v WHERE v.tenant_id=t AND v.release_ref=r))
 ));
$$;
REVOKE ALL ON FUNCTION fm_v14.m16_release_queryable(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m16_release_queryable(uuid,text) TO fm_v14_m04,fm_v14_m16;
ALTER POLICY m16_nodes_published ON fm_v14.m16_kg_nodes
 USING(fm_v14.m16_release_queryable(tenant_id,release_ref));
ALTER POLICY m16_edges_published ON fm_v14.m16_kg_edges
 USING(fm_v14.m16_release_queryable(tenant_id,release_ref));
-- Chunk/RAG/embedding/legacy policies continue to use production-only active.
-- The transaction marker prevents stale session reuse; it is not authentication.
-- Roles, tenant RLS and the trusted Port remain the authorization boundary.
