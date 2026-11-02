-- Run only AFTER core_contracts.sql, in the same explicitly enabled synthetic DB.
-- Separately install and approve compatible pgvector + pg_search packages first.
-- Do not silently replace BM25 with PostgreSQL ts_rank: these are not equivalent.
BEGIN;
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$'
 OR current_setting('fm_v14.synthetic_ddl',true) IS DISTINCT FROM 'on' THEN
 RAISE EXCEPTION 'Synthetic isolated database only'; END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_available_extensions WHERE name='vector')
 OR NOT EXISTS(SELECT 1 FROM pg_available_extensions WHERE name='pg_search') THEN
 RAISE EXCEPTION 'WAIT_EXTENSION: approve and install vector and pg_search packages'; END IF;
END $$;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_search;
ALTER TABLE fm_v14.m16_knowledge_chunks ADD COLUMN embedding public.vector;
ALTER TABLE fm_v14.m16_knowledge_chunks ADD COLUMN embedding_model_release_ref text;
-- HNSW dimension and model namespace must come from a released model registry.
-- No default dimension is invented from a provider name.
DO $$
DECLARE d integer:=nullif(current_setting('fm_v14.embedding_dimensions',true),'')::integer;
 model_ref text:=nullif(current_setting('fm_v14.embedding_model_release_ref',true),'');
BEGIN
 IF d IS NULL OR d<1 OR d>2000 OR model_ref IS NULL THEN
   RAISE EXCEPTION 'WAIT_MODEL_RELEASE: supply reviewed dimension (1..2000 for this vector index) and release ref';
 END IF;
 EXECUTE format('CREATE INDEX fm_v14_knowledge_hnsw ON fm_v14.m16_knowledge_chunks USING hnsw ((embedding::public.vector(%s)) public.vector_cosine_ops) WHERE embedding_model_release_ref=%L',d,model_ref);
 -- USING bm25 is the compatibility alias documented by ParadeDB; the newer
 -- paradedb access method must be checked against the pinned installed version.
 IF EXISTS(SELECT 1 FROM pg_am WHERE amname='bm25') THEN
   EXECUTE 'CREATE INDEX fm_v14_knowledge_bm25 ON fm_v14.m16_knowledge_chunks USING bm25 (search_id,content) WITH (key_field=''search_id'')';
 ELSIF EXISTS(SELECT 1 FROM pg_am WHERE amname='paradedb') THEN
   EXECUTE 'CREATE INDEX fm_v14_knowledge_bm25 ON fm_v14.m16_knowledge_chunks USING paradedb (search_id,content)';
 ELSE
   RAISE EXCEPTION 'WAIT_EXTENSION: approved pg_search access method unavailable';
 END IF;
END $$;
COMMIT;
