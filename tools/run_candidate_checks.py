"""Run candidate checks and retain raw logs outside the Git source tree.

Usage: python -B tools/run_candidate_checks.py --base-ref <reviewed-base-sha>
Database/desktop/identity checks remain separate and are never inferred here.
"""
from pathlib import Path
import argparse
import json
import os
import re
import subprocess
import sys
import textwrap

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
WORKSPACE='04_方案编写工作区/20261102_架构优化升级与模块补齐'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-ref',required=True)
    parser.add_argument('--evidence-dir',type=Path,default=ROOT.parent/'candidate-check-evidence')
    args=parser.parse_args()
    output=args.evidence_dir.resolve()
    if output==ROOT or ROOT in output.parents:
        parser.error('Evidence output must be outside the source tree to preserve its index.')
    output.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,BASE_SHA=args.base_ref,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    env['PYTHONPATH']=os.pathsep.join([str(ROOT/'00_权威合同_SingleSource'),str(ROOT/WORKSPACE/'m17_eval_交付支持'),env.get('PYTHONPATH','')])
    results=[]
    groups=[('contracts',f'{WORKSPACE}/tests'),
        ('gdec04','04_方案编写工作区/20261104_全局架构总审查/GDEC-04_工程规格与验收包/tests'),
        ('runtime','00_权威合同_SingleSource/runtime_candidate/tests'),
        ('synthetic-package-isolation',f'{WORKSPACE}/m17_eval_交付支持/tests')]
    def run(name,command):
        log=output/f'{name}.log'
        with log.open('w',encoding='utf-8') as stream:
            process=subprocess.run(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
        text=log.read_text('utf-8')
        count=re.search(r'Ran (\d+) tests?',text)
        row={'check':name,'exit_code':process.returncode,'status':'PASS' if process.returncode==0 else 'FAIL',
            'test_count':int(count.group(1)) if count else None,'log':log.name}
        results.append(row)
        print(json.dumps(row,ensure_ascii=False),flush=True)
        return process.returncode
    for name,folder in groups:
        run(name,[sys.executable,'-B','-m','unittest','discover','-s',folder,'-p','test_*.py','-v'])
    workflow=(ROOT/'.github/workflows/singlesource-layout-check.yml').read_text('utf-8')
    blocks=list(re.finditer(r"(?m)^(?P<indent> +)python - <<'PY'\n(?P<code>[\s\S]*?)^(?P=indent)PY\s*$",workflow))
    if len(blocks)!=2:
        raise RuntimeError('Expected both canonical workflow checks; refusing partial validation.')
    for name,block in zip(['layout-manifest-safety','m16-base-invariant'],blocks):
        run(name,[sys.executable,'-B','-c',textwrap.dedent(block.group('code'))])
    run('m16-source-governance',[sys.executable,'-B',str(ROOT/'tools/check_m16_source.py')])
    summary={'status':'PASS' if all(x['status']=='PASS' for x in results) else 'FAIL','checks':results,
        'base_ref':args.base_ref,'database_desktop_history_and_real_identity_checks':'SEPARATE_EVIDENCE_REQUIRED'}
    (output/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n','utf-8')
    return 0 if summary['status']=='PASS' else 1

if __name__=='__main__': raise SystemExit(main())
