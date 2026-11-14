-- CR19 byte contract proposal, applied only by the synthetic review harness.
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_m16cr20_[a-z0-9_]+$' THEN
  RAISE EXCEPTION 'CR19_DISPOSABLE_DATABASE_REQUIRED';
 END IF;
END $$;
CREATE FUNCTION fm_v14.m16_candidate_text(p text) RETURNS bytea
LANGUAGE sql IMMUTABLE STRICT SET search_path=pg_catalog AS $$
 SELECT int4send(octet_length(convert_to(p,'UTF8')))||convert_to(p,'UTF8')
$$;
CREATE FUNCTION fm_v14.m16_candidate_strings(p text[]) RETURNS bytea
LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog,fm_v14 AS $$
DECLARE result bytea:=int4send(cardinality(p));item text;
BEGIN
 IF array_position(p,NULL) IS NOT NULL THEN RAISE EXCEPTION 'NULL_ARRAY_MEMBER';END IF;
 FOREACH item IN ARRAY p LOOP result:=result||fm_v14.m16_candidate_text(item);END LOOP;
 RETURN result;
END $$;
CREATE FUNCTION fm_v14.m16_candidate_uuids(p uuid[]) RETURNS bytea
LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog AS $$
DECLARE result bytea:=int4send(cardinality(p));item uuid;
BEGIN
 IF array_position(p,NULL) IS NOT NULL THEN RAISE EXCEPTION 'NULL_ARRAY_MEMBER';END IF;
 FOREACH item IN ARRAY p LOOP result:=result||uuid_send(item);END LOOP;
 RETURN result;
END $$;
CREATE FUNCTION fm_v14.m16_candidate_request_bytes(p jsonb) RETURNS bytea
LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog,fm_v14 AS $$
DECLARE rels text[];result bytea;key text;
BEGIN
 IF NOT p ?& ARRAY['tenant_id','graph_release_ref','start_node_code','pathway_code','direction','allowed_relations','max_depth','max_rows','max_frontier','max_expansions','statement_timeout_ms','include_action_constraints']
 OR jsonb_typeof(p->'include_action_constraints')<>'boolean'
 OR EXISTS(SELECT 1 FROM jsonb_array_elements(p->'allowed_relations') value WHERE jsonb_typeof(value)<>'string') THEN
  RAISE EXCEPTION 'REQUEST_CONTRACT_REQUIRED';
 END IF;
 SELECT array_agg(value ORDER BY value COLLATE "C") INTO rels FROM jsonb_array_elements_text(p->'allowed_relations');
 IF cardinality(rels) IS NULL OR cardinality(rels)=0
 OR cardinality(rels)<>(SELECT count(DISTINCT value) FROM unnest(rels) value)
 OR EXISTS(SELECT 1 FROM unnest(rels) value WHERE value !~ '^[A-Z0-9_]+$') THEN
  RAISE EXCEPTION 'CANONICAL_RELATIONS_REQUIRED';
 END IF;
 result:=convert_to('M16CR19:REQUEST:1','UTF8')||decode('00','hex')||uuid_send((p->>'tenant_id')::uuid);
 FOREACH key IN ARRAY ARRAY['graph_release_ref','start_node_code','pathway_code','direction'] LOOP
  IF jsonb_typeof(p->key)<>'string' THEN RAISE EXCEPTION 'TEXT_REQUIRED';END IF;
  result:=result||fm_v14.m16_candidate_text(p->>key);
 END LOOP;
 result:=result||fm_v14.m16_candidate_strings(rels);
 FOREACH key IN ARRAY ARRAY['max_depth','max_rows','max_frontier','max_expansions','statement_timeout_ms'] LOOP
  IF (p->>key)::integer<0 THEN RAISE EXCEPTION 'NONNEGATIVE_INT32_REQUIRED';END IF;
  result:=result||int4send((p->>key)::integer);
 END LOOP;
 result:=result||CASE WHEN (p->>'include_action_constraints')::boolean THEN decode('01','hex') ELSE decode('00','hex') END;
 RETURN result;
END $$;
CREATE FUNCTION fm_v14.m16_candidate_path_bytes(p jsonb) RETURNS bytea
LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog,fm_v14 AS $$
DECLARE nodes uuid[];edges uuid[];depth integer:=(p->>'depth')::integer;idx integer:=(p->>'path_index')::integer;
BEGIN
 IF NOT p ?& ARRAY['graph_release_ref','path_index','depth','node_ids','edge_ids','algorithm_version'] THEN RAISE EXCEPTION 'PATH_CONTRACT_REQUIRED';END IF;
 SELECT coalesce(array_agg(value::uuid ORDER BY ord),'{}') INTO nodes FROM jsonb_array_elements_text(p->'node_ids') WITH ORDINALITY AS a(value,ord);
 SELECT coalesce(array_agg(value::uuid ORDER BY ord),'{}') INTO edges FROM jsonb_array_elements_text(p->'edge_ids') WITH ORDINALITY AS a(value,ord);
 IF idx<0 OR depth<1 OR cardinality(edges)<>depth OR cardinality(nodes)<>depth+1 THEN
  RAISE EXCEPTION 'NON_ROOT_PATH_SHAPE_REQUIRED';
 END IF;
 RETURN convert_to('M16CR19:PATH:1','UTF8')||decode('00','hex')
 ||fm_v14.m16_candidate_text(p->>'graph_release_ref')||int4send(idx)||int4send(depth)
 ||fm_v14.m16_candidate_uuids(nodes)||fm_v14.m16_candidate_uuids(edges)
 ||fm_v14.m16_candidate_text(p->>'algorithm_version');
END $$;
CREATE FUNCTION fm_v14.m16_candidate_result_bytes(p jsonb) RETURNS bytea
LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog,fm_v14 AS $$
DECLARE result bytea;key text;item jsonb;raw bytea;idx integer:=0;
BEGIN
 IF p->>'request_sha256' !~ '^[0-9a-f]{64}$' OR p->>'sql_contract_sha256' !~ '^[0-9a-f]{64}$' THEN
  RAISE EXCEPTION 'LOWERCASE_SHA256_REQUIRED';
 END IF;
 result:=convert_to('M16CR19:RESULT:1','UTF8')||decode('00','hex')||decode(p->>'request_sha256','hex')
 ||fm_v14.m16_candidate_text(p->>'status');
 FOREACH key IN ARRAY ARRAY['max_depth','max_rows','max_frontier','max_expansions','statement_timeout_ms','discovered_states','max_frontier_seen'] LOOP
  IF (p->>key)::integer<0 THEN RAISE EXCEPTION 'NONNEGATIVE_INT32_REQUIRED';END IF;
  result:=result||int4send((p->>key)::integer);
 END LOOP;
 result:=result||CASE WHEN p->>'truncation_reason' IS NULL THEN decode('00','hex')
  ELSE decode('01','hex')||fm_v14.m16_candidate_text(p->>'truncation_reason') END;
 result:=result||fm_v14.m16_candidate_text(p->>'algorithm_version')||decode(p->>'sql_contract_sha256','hex')
 ||int4send(jsonb_array_length(p->'paths'));
 FOR item IN SELECT value FROM jsonb_array_elements(p->'paths') WITH ORDINALITY AS a(value,ord) ORDER BY ord LOOP
  IF (item->>'path_index')::integer<>idx THEN RAISE EXCEPTION 'STABLE_PATH_INDEX_REQUIRED';END IF;
  raw:=fm_v14.m16_candidate_path_bytes(item||jsonb_build_object('graph_release_ref',p->>'graph_release_ref','algorithm_version',p->>'algorithm_version'));
  result:=result||int4send(octet_length(raw))||raw;idx:=idx+1;
 END LOOP;
 RETURN result;
END $$;
DO $$ DECLARE f text; BEGIN
 FOREACH f IN ARRAY ARRAY['m16_candidate_text(text)','m16_candidate_strings(text[])','m16_candidate_uuids(uuid[])',
 'm16_candidate_request_bytes(jsonb)','m16_candidate_path_bytes(jsonb)','m16_candidate_result_bytes(jsonb)'] LOOP
  EXECUTE 'REVOKE ALL ON FUNCTION fm_v14.'||f||' FROM PUBLIC';
  EXECUTE 'GRANT EXECUTE ON FUNCTION fm_v14.'||f||' TO fm_v14_m04,fm_v14_m16';
 END LOOP;
END $$;
