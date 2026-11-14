"""MODULE_INTERNAL DTO proposal; never a Receipt Archive or clinical approval."""
from typing import Literal
from uuid import UUID
from pydantic import AwareDatetime,BaseModel,ConfigDict,Field,model_validator
from cr19_codec_candidate import VERSION,request_bytes,path_bytes,result_bytes,sha


class CandidatePath(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,strict=True)
    path_index:int=Field(ge=0)
    depth:int=Field(ge=1,le=6)
    node_ids:list[UUID]=Field(min_length=2,max_length=7)
    edge_ids:list[UUID]=Field(min_length=1,max_length=6)
    path_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    @model_validator(mode='after')
    def continuous_shape(self):
        if len(self.edge_ids)!=self.depth or len(self.node_ids)!=self.depth+1 or len(set(self.node_ids))!=len(self.node_ids):
            raise ValueError('non-root acyclic path shape required')
        return self


class M16PathQueryResultCandidate(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,strict=True)
    tenant_id:UUID
    graph_release_ref:str=Field(min_length=1)
    start_node_code:str=Field(min_length=1)
    pathway_code:Literal['ONE_CARBON','TCA_ENERGY','BIOTRANSFORMATION','TRYPTOPHAN','GUT_BRAIN','ENDOCRINE']
    direction:Literal['UPSTREAM','DOWNSTREAM']
    allowed_relations:list[str]=Field(min_length=1)
    max_depth:int=Field(ge=1,le=6)
    max_rows:int=Field(ge=1,le=200)
    max_frontier:int=Field(ge=1,le=1000)
    max_expansions:int=Field(ge=1,le=5000)
    statement_timeout_ms:int=Field(ge=1,le=1500)
    include_action_constraints:Literal[False]
    status:Literal['OK_WITHIN_BOUNDED_SCOPE','TRUNCATED','NOT_FOUND','WAIT_RELEASE','ERROR','TIMEOUT']
    truncation_reason:str|None
    discovered_states:int=Field(ge=0,le=5001)
    max_frontier_seen:int=Field(ge=0,le=1001)
    paths:list[CandidatePath]=Field(max_length=200)
    algorithm_version:Literal['M16-BFS-V2-CANDIDATE']
    sql_contract_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    request_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    result_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    clinical_completeness_claim:Literal[False]
    executed_at:AwareDatetime
    @model_validator(mode='after')
    def bounded_replay(self):
        data=self.model_dump(mode='json')
        if self.status!='OK_WITHIN_BOUNDED_SCOPE' and self.paths:
            raise ValueError('non-success result cannot publish usable partial paths')
        if self.status=='OK_WITHIN_BOUNDED_SCOPE' and not self.paths:
            raise ValueError('zero paths must be NOT_FOUND')
        if self.status=='TRUNCATED' and self.truncation_reason not in ('MAX_FRONTIER','MAX_EXPANSIONS','MAX_ROWS'):
            raise ValueError('explicit truncation reason required')
        if len(self.paths)>self.max_rows or self.discovered_states>self.max_expansions+1 or self.max_frontier_seen>self.max_frontier+1:
            raise ValueError('bounded counters including at most one sentinel required')
        if sha(request_bytes(data))!=self.request_sha256:
            raise ValueError('request hash mismatch')
        for index,path in enumerate(data['paths']):
            if path['path_index']!=index or sha(path_bytes(dict(path,graph_release_ref=self.graph_release_ref,algorithm_version=VERSION)))!=path['path_sha256']:
                raise ValueError('path identity/order/hash mismatch')
        if sha(result_bytes(data))!=self.result_sha256:
            raise ValueError('result hash mismatch')
        return self
