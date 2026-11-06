"""CR19 versioned byte encoding proposal; no JSON-text hashing or storage."""
import hashlib
import struct
import re
from uuid import UUID

VERSION='M16-BFS-V2-CANDIDATE'
BUDGETS=('max_depth','max_rows','max_frontier','max_expansions','statement_timeout_ms')


def integer(value):
    if type(value) is not int or not 0<=value<=2147483647:
        raise ValueError('nonnegative int32 required')
    return struct.pack('>i',value)


def text(value):
    if not isinstance(value,str) or '\0' in value:
        raise ValueError('UTF-8 text without NUL required')
    encoded=value.encode('utf-8')
    return integer(len(encoded))+encoded


def strings(values):
    if not isinstance(values,(tuple,list)):
        raise ValueError('array required')
    return integer(len(values))+b''.join(text(v) for v in values)


def uuids(values):
    return integer(len(values))+b''.join(UUID(str(v)).bytes for v in values)


def nullable_text(value):
    return b'\0' if value is None else b'\1'+text(value)


def digest(value):
    if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{64}',value):
        raise ValueError('lowercase SHA256 required')
    return bytes.fromhex(value)


def request_bytes(value):
    relations=value['allowed_relations']
    if len(set(relations))!=len(relations):
        raise ValueError('duplicate relation')
    if not relations or any(not isinstance(r,str) or not r.isascii() or not r or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_' for c in r) for r in relations):
        raise ValueError('canonical relation codes required')
    flag=value['include_action_constraints']
    if type(flag) is not bool:
        raise ValueError('boolean required')
    return (b'M16CR19:REQUEST:1\0'+UUID(str(value['tenant_id'])).bytes
        +b''.join(text(value[k]) for k in ('graph_release_ref','start_node_code','pathway_code','direction'))
        +strings(sorted(relations))
        +b''.join(integer(value[k]) for k in BUDGETS)
        +bytes([flag]))


def path_bytes(value):
    depth=value['depth']
    if depth<1 or len(value['edge_ids'])!=depth or len(value['node_ids'])!=depth+1:
        raise ValueError('a non-root continuous path shape is required')
    return (b'M16CR19:PATH:1\0'+text(value['graph_release_ref'])
        +integer(value['path_index'])+integer(depth)
        +uuids(value['node_ids'])+uuids(value['edge_ids'])+text(value['algorithm_version']))


def result_bytes(value):
    paths=value['paths']
    encoded=[]
    for index,path in enumerate(paths):
        if path['path_index']!=index:
            raise ValueError('stable zero-based path order required')
        item=dict(path,graph_release_ref=value['graph_release_ref'],algorithm_version=value['algorithm_version'])
        raw=path_bytes(item)
        encoded.append(integer(len(raw))+raw)
    return (b'M16CR19:RESULT:1\0'+digest(value['request_sha256'])
        +text(value['status'])+b''.join(integer(value[k]) for k in BUDGETS)
        +integer(value['discovered_states'])+integer(value['max_frontier_seen'])
        +nullable_text(value.get('truncation_reason'))
        +text(value['algorithm_version'])+digest(value['sql_contract_sha256'])
        +integer(len(paths))+b''.join(encoded))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()
