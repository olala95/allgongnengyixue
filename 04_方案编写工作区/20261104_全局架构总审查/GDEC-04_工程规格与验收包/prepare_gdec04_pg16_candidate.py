"""Export canonical DDL for a disposable GDEC-04 database.

Issue #26 is fixed in the canonical source. Do not replace it with the wider
historical candidate Outbox table or silently alter its payload whitelist.
"""
from __future__ import annotations
import argparse
import hashlib
import os
import re
from pathlib import Path

DATABASE_PATTERN=r'^fm_v14_synthetic_gdec04_[a-z0-9_]+$'
GUARD="""DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_gdec04_[a-z0-9_]+$' THEN
  RAISE EXCEPTION 'GDEC04_DISPOSABLE_DATABASE_REQUIRED';
 END IF;
END $$;
SET fm_v14.synthetic_ddl = 'on';
"""


def find_repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate/'00_权威合同_SingleSource').is_dir():
            return candidate
    raise ValueError('canonical repository root not found')


def canonical_copy(source: str) -> str:
    pattern=r'CREATE TABLE m00_outbox\s*\([\s\S]*?\)\s*PARTITION BY RANGE\(occurred_at\);'
    blocks=re.findall(pattern,source)
    if len(blocks)!=1:
        raise ValueError('expected exactly one canonical Outbox table')
    block=blocks[0]
    if any(token in block for token in ('metric_code','ingestion_method','tier2b_confirmation','structured_payload_json')):
        raise ValueError('unreviewed M02 constraints remain in canonical Outbox')
    if "jsonb_typeof(payload)='object'" not in block or 'strict $.*' not in block:
        raise ValueError('canonical payload object/array guards are required')
    return GUARD+source


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    repo=find_repo_root(Path(__file__).resolve().parent)
    output=args.output.resolve()
    if output.is_relative_to(repo):
        raise SystemExit('output must remain outside the source repository')
    database=os.environ.get('PGDATABASE','')
    if database and not re.fullmatch(DATABASE_PATTERN,database):
        raise SystemExit('refusing non-GDEC04 synthetic database name')
    source=(repo/'00_权威合同_SingleSource/core_contracts.sql').read_text(encoding='utf-8')
    prepared=canonical_copy(source)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8',newline='\n') as stream:
        stream.write(prepared)
    print('canonical_source_sha256='+hashlib.sha256(source.encode()).hexdigest())
    print('output_sha256='+hashlib.sha256(output.read_bytes()).hexdigest())


if __name__=='__main__':
    main()

