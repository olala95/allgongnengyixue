"""Synthetic-only M16 path Port proposal with replay binding and timeout mapping."""
from datetime import datetime,timezone
import json
import re
import psycopg
from core_schemas import M16PathQuery
from synthetic_graph_port import SyntheticOperatorContext,synthetic_graph_transaction
from cr19_codec_candidate import VERSION,request_bytes,result_bytes,sha
from cr19_result_candidate import M16PathQueryResultCandidate


class SyntheticM16GraphPort:
    def __init__(self,connection,*,sql_contract_sha256):
        if not re.fullmatch('[0-9a-f]{64}',sql_contract_sha256):
            raise ValueError('trusted build artifact digest required')
        self.connection=connection
        self.sql_contract_sha256=sql_contract_sha256

    def query(self,request:M16PathQuery,*,verified_context:SyntheticOperatorContext):
        if not isinstance(request,M16PathQuery) or not isinstance(verified_context,SyntheticOperatorContext):
            raise TypeError('canonical typed query and verified operator context required')
        if request.include_action_constraints:
            raise ValueError('M08_RECEIPT_BOUND_PORT_REQUIRED')
        payload=dict(request.model_dump(mode='json'))
        payload.pop('contract_kind')
        payload['graph_release_ref']=payload.pop('release_ref')
        payload['tenant_id']=str(verified_context.tenant_id)
        payload['allowed_relations']=sorted(payload['allowed_relations'])
        expected_request=sha(request_bytes(payload))
        try:
            with synthetic_graph_transaction(self.connection,verified_context=verified_context,
                                             timeout_ms=request.statement_timeout_ms):
                row=self.connection.execute("""SELECT fm_v14.m16_bounded_bfs_v2_candidate
                  (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                  tuple(payload[k] for k in ('tenant_id','graph_release_ref','start_node_code','pathway_code',
                    'direction','allowed_relations','max_depth','max_rows','max_frontier','max_expansions',
                    'include_action_constraints','statement_timeout_ms'))).fetchone()[0]
        except psycopg.errors.QueryCanceled:
            row=dict(payload,status='TIMEOUT',truncation_reason='STATEMENT_TIMEOUT_57014',paths=[],
                     discovered_states=0,max_frontier_seen=0,clinical_completeness_claim=False,
                     algorithm_version=VERSION,sql_contract_sha256=self.sql_contract_sha256,
                     request_sha256=expected_request,executed_at=datetime.now(timezone.utc).isoformat())
            row['result_sha256']=sha(result_bytes(row))
        result=M16PathQueryResultCandidate.model_validate_json(json.dumps(row))
        if result.request_sha256!=expected_request or result.sql_contract_sha256!=self.sql_contract_sha256:
            raise ValueError('query or SQL artifact replay binding mismatch')
        return result
