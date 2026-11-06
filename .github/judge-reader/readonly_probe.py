"""Read-only Judge preflight. Private responses stay in the private executor."""
import base64
import json
import urllib.error
import urllib.parse
import urllib.request

REPOSITORIES={'main':('olala95/allgongnengyixue',1443012716),
              'judge':('olala95/allgongnengyixue-judge-private',1445715382)}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


class ScopeError(RuntimeError):
    """Only a fixed, non-sensitive error code is exposed to the operator."""


class GithubReadonlyApi:
    def __init__(self,token):
        self._token=token
        self._opener=urllib.request.build_opener(NoRedirect())
    def request(self,repository,suffix='',*,method='GET',payload=None):
        if repository not in {value[0] for value in REPOSITORIES.values()}:
            raise ScopeError('REPOSITORY_OUTSIDE_ALLOWLIST')
        if (not isinstance(suffix,str) or (suffix and not suffix.startswith('/'))
                or '..' in suffix or '://' in suffix or any(ord(c)<32 for c in suffix)):
            raise ScopeError('ENDPOINT_OUTSIDE_ALLOWLIST')
        if method=='GET':
            if suffix and not suffix.startswith(('/git/trees/','/contents/')):
                raise ScopeError('READ_ENDPOINT_OUTSIDE_ALLOWLIST')
        elif method=='POST':
            if suffix!='/git/refs' or payload!={'ref':'','sha':'0'*40}:
                raise ScopeError('ONLY_NON_MUTATING_INVALID_REF_PROBE_ALLOWED')
        else:
            raise ScopeError('METHOD_OUTSIDE_ALLOWLIST')
        url='https://api.github.com/repos/'+repository+suffix
        body=None if payload is None else json.dumps(payload).encode()
        request=urllib.request.Request(url,data=body,method=method,headers={
            'Authorization':'Bearer '+self._token,
            'Accept':'application/vnd.github+json',
            'X-GitHub-Api-Version':'2022-11-28',
            'Content-Type':'application/json',
        })
        try:
            with self._opener.open(request,timeout=30) as response:
                status=response.status
                raw=response.read(4*1024*1024+1)
        except urllib.error.HTTPError as error:
            status=error.code
            raw=error.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:
            raise ScopeError('RESPONSE_SIZE_LIMIT')
        try:
            data=json.loads(raw)
        except (ValueError,UnicodeError):
            raise ScopeError('UNEXPECTED_RESPONSE_FORMAT') from None
        return status,data


def private_content(api,repo,path,ref):
    if path.startswith('/') or '..' in path.split('/'):
        raise ScopeError('UNSAFE_PRIVATE_PATH')
    suffix='/contents/'+urllib.parse.quote(path,safe='/')+'?ref='+urllib.parse.quote(ref,safe='')
    status,response=api.request(repo,suffix)
    if status!=200 or response.get('type')!='file' or response.get('encoding')!='base64':
        raise ScopeError('PRIVATE_INPUT_READ_FAILED')
    try:
        raw=base64.b64decode(response['content'],validate=False)
    except (ValueError,KeyError):
        raise ScopeError('PRIVATE_INPUT_ENCODING_FAILED') from None
    if len(raw)>1024*1024:
        raise ScopeError('PRIVATE_INPUT_SIZE_LIMIT')
    return raw


def preflight(api):
    metadata={}
    for label,(repo,expected_id) in REPOSITORIES.items():
        status,record=api.request(repo)
        if status!=200 or record.get('full_name')!=repo or record.get('id')!=expected_id:
            raise ScopeError('EXPECTED_REPOSITORY_READ_REQUIRED')
        metadata[label]=record
        # An empty ref and all-zero nonexistent SHA cannot create a Git ref.
        # A 422 or any ambiguous response is NOT accepted as read-only proof.
        status,denial=api.request(repo,'/git/refs',method='POST',payload={'ref':'','sha':'0'*40})
        if status!=403 or 'resource not accessible' not in denial.get('message','').lower():
            raise ScopeError('WRITE_DENIAL_NOT_PROVEN')
    repo=REPOSITORIES['judge'][0]
    ref=metadata['judge']['default_branch']
    status,tree=api.request(repo,'/git/trees/'+urllib.parse.quote(ref,safe='')+'?recursive=1')
    if status!=200 or tree.get('truncated') is not False or not isinstance(tree.get('tree'),list):
        raise ScopeError('COMPLETE_PRIVATE_INVENTORY_REQUIRED')
    entries=[row for row in tree['tree'] if row.get('type')=='blob']
    manifests=[row for row in entries if row['path'].split('/')[-1]=='manifest.judge.json']
    if len(manifests)!=1:
        raise ScopeError('PRIVATE_MANIFEST_LOCATION_REVIEW_REQUIRED')
    manifest=private_content(api,repo,manifests[0]['path'],ref)
    try:
        parsed=json.loads(manifest)
    except (ValueError,UnicodeError):
        raise ScopeError('PRIVATE_MANIFEST_SCHEMA_REVIEW_REQUIRED') from None
    if not isinstance(parsed,dict):
        raise ScopeError('PRIVATE_MANIFEST_SCHEMA_REVIEW_REQUIRED')
    inputs={}
    for name in ('history-purge-paths.private.txt','members-preserve.private.csv'):
        matches=[row for row in entries if row['path'].split('/')[-1]==name]
        if len(matches)>1:raise ScopeError('PRIVATE_INPUT_LOCATION_AMBIGUOUS')
        if matches:inputs[name]=private_content(api,repo,matches[0]['path'],ref)
    # The caller is the SYSTEM-only process. It stores these in its private vault.
    # This private return value MUST NOT be serialized to the public receipt.
    private={'manifest':manifest,'inputs':inputs,'inventory':tree}
    public={'status':'PASS_READ_ONLY_PREFLIGHT','main_repository_read':'ALLOW',
            'judge_repository_metadata_read':'ALLOW','judge_manifest_read':'ALLOW',
            'main_repository_write':'DENY','judge_repository_write':'DENY',
            'private_oracle_payload_requested':False,'private_manifest_details_exposed':False,
            'credential_kind':'OWNER_FINE_GRAINED_READ_ONLY_PAT_FOR_JUDGE_WORKLOAD',
            'independent_human_professional_judge_verified':False,
            'history_purge_input_present':'history-purge-paths.private.txt' in inputs,
            'member_preservation_input_present':'members-preserve.private.csv' in inputs,
            'stage_a2_executed':False,'stage_b_executed':False,
            'private_scope_coverage_owner_review_required':True}
    return public,private
