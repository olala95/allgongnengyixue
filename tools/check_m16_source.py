"""Verify the approved M16 single-editable-source policy without opening private assets."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / '03_模块方案/M16_循证知识库与功能医学通路/m16_source_policy.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    policy = json.loads(POLICY.read_text(encoding='utf-8'))
    assert policy['decision']['choice'] == 'C'
    assert policy['decision']['scope'] == 'DEVELOPMENT_SYNTHETIC_ONLY'
    assert policy['decision']['production_authorized'] is False
    assert policy['decision']['clinical_signoff'] is False
    source = (ROOT / policy['editable_source']['path']).resolve()
    assert ROOT in source.parents and source.suffix == '.md'
    assert digest(source) == policy['editable_source']['sha256'], 'M16 source changed; refresh its reviewed revision manifest'
    text = source.read_text(encoding='utf-8')
    assert 'M16-SOURCE-20261106-C' in text
    assert 'PROPOSED_NOT_APPROVED' in text
    assert not list(source.parent.glob('*.docx')), 'DOCX must be generated outside the editable source directory'
    headings = re.findall(r'^## (\d+)\s', text, re.M)
    assert headings == [str(n) for n in range(1, 17)], 'M16 section inventory changed'
    assert len(policy['sections']) == 16
    for number, section in enumerate(policy['sections'], 1):
        expected = ('EXISTING_CANDIDATE_NOT_RELEASED' if number <= 14 else
                    'PROPOSED_NOT_APPROVED' if number == 15 else
                    'PARTIAL_OWNER_APPROVED_NOT_IMPLEMENTED')
        assert section == {'section': number, 'status': expected}, 'Content approvals require a separate reviewed decision'
    for document in policy['historical_documents']:
        path = (ROOT / document['path']).resolve()
        assert ROOT in path.parents and path.is_file()
        assert digest(path) == document['sha256'], 'Historical DOCX must remain immutable'
        assert document['authority'] == 'HISTORICAL_SNAPSHOT_ONLY'
    assert policy['derived_docx']['direction'] == 'MARKDOWN_TO_DOCX_ONLY'
    assert policy['derived_docx']['publish_requires_render_review'] is True
    print(json.dumps({'status': 'PASS', 'decision_id': policy['decision']['id'],
                      'sections': len(headings), 'scope': policy['decision']['scope'],
                      'content_release_approved': False}, ensure_ascii=False))


if __name__ == '__main__':
    check()
