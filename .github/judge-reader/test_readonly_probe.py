"""Synthetic mocks only; these tests are not real permission proof."""
import base64
import json
import unittest
from readonly_probe import REPOSITORIES,ScopeError,preflight

SECRET='SYNTHETIC_PRIVATE_METADATA_MUST_NOT_LEAK'


class FakeApi:
    def __init__(self,*,write=403,private_read=200,wrong_id=False,manifest_missing=False):
        self.write=write;self.private_read=private_read;self.wrong_id=wrong_id
        self.manifest_missing=manifest_missing;self.calls=[]
    def request(self,repo,suffix='',*,method='GET',payload=None):
        self.calls.append((repo,suffix,method))
        if method=='POST':return self.write,{'message':'Resource not accessible by personal access token'}
        if not suffix:
            record=next((label,value) for label,value in REPOSITORIES.items() if value[0]==repo)
            return (self.private_read if record[0]=='judge' else 200),{'full_name':repo,'id':0 if self.wrong_id else record[1][1],'default_branch':'main'}
        if suffix.startswith('/git/trees/'):
            return 200,{'truncated':False,'tree':[] if self.manifest_missing else [{'path':'private/manifest.judge.json','type':'blob'}]}
        if suffix.startswith('/contents/'):
            return 200,{'type':'file','encoding':'base64','content':base64.b64encode(json.dumps({'source_archive_sha256':SECRET}).encode()).decode()}
        raise AssertionError('unexpected request')


class ReadonlyProbeTests(unittest.TestCase):
    def test_synthetic_success_has_public_private_separation(self):
        public,private=preflight(FakeApi())
        self.assertEqual(public['status'],'PASS_READ_ONLY_PREFLIGHT')
        self.assertNotIn(SECRET,json.dumps(public))
        self.assertIn(SECRET,private['manifest'].decode())
    def test_write_response_must_be_actual_permission_denial(self):
        for code in (200,201,302,401,422,429,500):
            with self.subTest(status=code),self.assertRaises(ScopeError):
                preflight(FakeApi(write=code))
    def test_missing_private_access_stops_before_content(self):
        api=FakeApi(private_read=404)
        with self.assertRaises(ScopeError):preflight(api)
        self.assertFalse(any(s.startswith('/contents/') for _,s,_ in api.calls))
    def test_wrong_repository_identity_stops(self):
        with self.assertRaises(ScopeError):preflight(FakeApi(wrong_id=True))
    def test_missing_manifest_is_not_pretend_permission_completion(self):
        with self.assertRaises(ScopeError):preflight(FakeApi(manifest_missing=True))
    def test_history_and_human_judge_remain_unverified(self):
        public,_=preflight(FakeApi())
        self.assertFalse(public['stage_a2_executed'])
        self.assertFalse(public['stage_b_executed'])
        self.assertFalse(public['independent_human_professional_judge_verified'])


if __name__=='__main__':unittest.main()
