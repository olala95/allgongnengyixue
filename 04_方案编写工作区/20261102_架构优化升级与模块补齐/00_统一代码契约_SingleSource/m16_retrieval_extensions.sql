-- NEW synthetic DB only; use this M16 canonical entry point, not legacy retrieval_extensions.sql.
-- No automatic extension installation. Versions/model/dimension/tokenizer need approved profiles.
BEGIN;
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$'
 OR current_setting('fm_v14.synthetic_ddl',true) IS DISTINCT FROM 'on' THEN
  RAISE EXCEPTION 'Disposable synthetic database only'; END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_extension x JOIN pg_namespace n ON n.oid=x.extnamespace
   WHERE x.extname='vector' AND n.nspname='public' AND x.extversion=current_setting('fm_v14.m16_vector_version',true))
 OR NOT EXISTS(SELECT 1 FROM pg_extension WHERE extname='pg_search' AND extversion=current_setting('fm_v14.m16_pg_search_version',true))
 OR NOT EXISTS(SELECT 1 FROM pg_am WHERE amname='paradedb')
 OR to_regtype('pdb.jieba') IS NULL
 OR current_setting('fm_v14.m16_tokenizer_config',true) IS DISTINCT FROM 'PDB_JIEBA_T2S_DEFAULT_SEARCH' THEN
  RAISE EXCEPTION 'WAIT_EXTENSION: exact reviewed versions/namespace/access method required'; END IF;
END $$;
CREATE TABLE fm_v14.m16_embedding_profiles (
 tenant_id uuid NOT NULL, profile_ref text NOT NULL, model_release_ref text NOT NULL,
 dimensions integer NOT NULL CHECK(dimensions BETWEEN 1 AND 2000),
 tokenizer_release_ref text NOT NULL, vector_extension_version text NOT NULL, lexical_extension_version text NOT NULL,
 fusion_policy_ref text NOT NULL, approval_receipt_ref text NOT NULL,
 PRIMARY KEY(tenant_id,profile_ref),UNIQUE(tenant_id,profile_ref,model_release_ref,dimensions)
);
CREATE TABLE fm_v14.m16_chunk_embeddings (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, chunk_id uuid NOT NULL,
 profile_ref text NOT NULL, model_release_ref text NOT NULL, dimensions integer NOT NULL,
 embedding public.vector NOT NULL,
 PRIMARY KEY(tenant_id,release_ref,chunk_id,profile_ref),
 FOREIGN KEY(tenant_id,release_ref,chunk_id) REFERENCES fm_v14.m16_kb_canonical_chunks,
 FOREIGN KEY(tenant_id,profile_ref,model_release_ref,dimensions) REFERENCES fm_v14.m16_embedding_profiles(tenant_id,profile_ref,model_release_ref,dimensions),
 CHECK(public.vector_dims(embedding)=dimensions)
);
CREATE FUNCTION fm_v14.m16_embedding_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 IF NOT fm_v14.m16_release_active(NEW.tenant_id,NEW.release_ref) THEN RAISE EXCEPTION 'WAIT_RELEASE'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER m16_embedding_release BEFORE INSERT ON fm_v14.m16_chunk_embeddings FOR EACH ROW EXECUTE FUNCTION fm_v14.m16_embedding_guard();
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['m16_embedding_profiles','m16_chunk_embeddings'] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format('CREATE POLICY embedding_tenant ON fm_v14.%I USING(tenant_id=fm_v14.ctx_tenant())',t);
  EXECUTE format('CREATE TRIGGER %I BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only()',t||'_immutable',t);
  EXECUTE format('REVOKE ALL ON fm_v14.%I FROM PUBLIC',t);
  EXECUTE format('GRANT SELECT,INSERT ON fm_v14.%I TO fm_v14_m16_publisher',t);
  EXECUTE format('GRANT SELECT ON fm_v14.%I TO fm_v14_m16,fm_v14_m04',t);
 END LOOP;
END $$;
CREATE POLICY embedding_release_active ON fm_v14.m16_chunk_embeddings AS RESTRICTIVE FOR SELECT TO fm_v14_m16,fm_v14_m04
 USING(fm_v14.m16_release_active(tenant_id,release_ref));
DO $$
DECLARE d integer:=nullif(current_setting('fm_v14.m16_dimensions',true),'')::integer;
 model text:=nullif(current_setting('fm_v14.m16_model_release_ref',true),'');
BEGIN
 IF d IS NULL OR d<1 OR d>2000 OR model IS NULL THEN RAISE EXCEPTION 'WAIT_MODEL_RELEASE'; END IF;
 EXECUTE format('CREATE INDEX m16_canonical_hnsw ON fm_v14.m16_chunk_embeddings USING hnsw ((embedding::public.vector(%s)) public.vector_cosine_ops) WHERE model_release_ref=%L AND dimensions=%s',d,model,d);
END $$;
-- Pinned candidate tokenizer adapter; never silently use the default text tokenizer.
-- Official syntax: https://www.paradedb.com/docs/reference/tokenizers/available-tokenizers/jieba
CREATE INDEX m16_canonical_lexical ON fm_v14.m16_kb_canonical_chunks
 USING paradedb(search_id,(content::pdb.jieba('chinese_convert=t2s')));
REVOKE ALL ON FUNCTION fm_v14.m16_embedding_guard() FROM PUBLIC;
COMMIT;
-- Query adapter syntax/tokenizer/Chinese segmentation, RLS filtering, stale release
-- exclusion, HNSW recall and lexical scoring must pass pinned-version PG16 tests.
-- Staging is never indexed. Missing extensions return WAIT_EXTENSION, not ts_rank.
