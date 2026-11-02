"""Run actual DEV03 offline commands without changing its 46 archive source files."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import ast,hashlib,json,os,re,subprocess,sys,time
ROOT=Path('D:/功能医学agent');B=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐'
OUT=B/'pack00_执行回执_20261102';CODE=ROOT/'99_审阅缓存/code_workspace_dev03/M00_DEV03_project'
PY=ROOT/'99_审阅缓存/code_workspace_dev03/.venv-pack00/Scripts/python.exe'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
env={k:v for k,v in os.environ.items() if not k.startswith(('PN_','PG','DATABASE_','TEST_DATABASE_'))}
env.update(PN_ENVIRONMENT='local',PN_DB_ENABLED='false',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(CODE/'backend/src'),
           PYTHONPYCACHEPREFIX=str(ROOT/'99_审阅缓存/code_workspace_dev03/pycache'),PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
env['PATH']=str(PY.parent)+os.pathsep+env.get('PATH','')
records=[]
def run(id,args,expected=0,extra=None,timeout=120):
    started=datetime.now(timezone(timedelta(hours=8))).isoformat();beg=time.monotonic()
    task_env=env.copy();task_env.update(extra or {})
    try:
        p=subprocess.run([str(x) for x in args],cwd=CODE,env=task_env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        def decode(x):return x.decode('utf-8',errors='replace') if isinstance(x,bytes) else (x or '')
        p=subprocess.CompletedProcess(args,124,decode(exc.stdout),decode(exc.stderr)+'\nTIMEOUT_SECONDS='+str(timeout))
    log=OUT/(id+'.log');log.write_text(p.stdout+'\n'+p.stderr,encoding='utf-8')
    rec=dict(id=id,command=[str(x) for x in args],cwd=str(CODE),started_at=started,seconds=round(time.monotonic()-beg,3),
       exit_code=p.returncode,expected_exit_code=expected,status='PASS' if p.returncode==expected else 'FAIL',log=log.name,log_sha256=sha(log))
    records.append(rec)
    (OUT/'pack00_command_results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(id=id,exit_code=p.returncode,status=rec['status'],log=log.name),ensure_ascii=False),flush=True);return p,rec

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    for id,args in [('python_version',[PY,'--version']),('dependency_check',[PY,'-m','pip','check']),
        ('dependency_freeze',[PY,'-m','pip','freeze','--all']),
        ('alembic_heads',[PY,'-m','alembic','heads']),('alembic_history',[PY,'-m','alembic','history']),
        ('collect_pg',[PY,'-m','pytest','--collect-only','-q','-m','pg','-o','cache_dir='+str(OUT/'pytest_cache')]),
        ('collect_all',[PY,'-m','pytest','--collect-only','-q','-o','cache_dir='+str(OUT/'pytest_cache')]),
        ('compileall',[PY,'-m','compileall','-q','backend/src','scripts','migrations']),
        ('check_contract',[PY,'scripts/check_contract.py']),
        ('pytest_non_pg',[PY,'-m','pytest','-q','-m','not pg','-o','cache_dir='+str(OUT/'pytest_cache'),'--junitxml='+str(OUT/'non_pg.junit.xml')]),
        ('ruff',[PY,'-m','ruff','check','--no-cache','backend/src','backend/tests','scripts','migrations']),
        ('ruff_migrations_explicit',[PY,'-m','ruff','check','--no-cache','--include','*.py','migrations'])]:
        run(id,args)
    # All-tests run records PG skips honestly and must never be used as PG PASS.
    run('pytest_all_db_disabled',[PY,'-m','pytest','-q','-o','cache_dir='+str(OUT/'pytest_cache'),'--junitxml='+str(OUT/'all_db_disabled.junit.xml')])
    # Only generate SQL text; the synthetic URL is never contacted in offline mode.
    run('alembic_offline_ddl',[PY,'-m','alembic','upgrade','head','--sql'],extra=dict(PN_DB_ENABLED='true',
       PN_DATABASE_URL='postgresql+psycopg://dev03:OFFLINE_SYNTHETIC_ONLY@127.0.0.1:55432/nutrition_dev03'))
    run('db_disabled_negative',[PY,'scripts/db_check.py'],expected=2)
    run('migration_disabled_negative',[PY,'scripts/db_migrate.py','upgrade'],expected=2)
    git='git'
    for id,args in [('git_top',[git,'--no-optional-locks','rev-parse','--show-toplevel']),
                    ('git_branch',[git,'--no-optional-locks','branch','--show-current']),
                    ('git_head',[git,'--no-optional-locks','rev-parse','HEAD']),
                    ('git_status',[git,'--no-optional-locks','status','--short'])]:run(id,args)
    source=json.loads((OUT/'dev03_source_manifest.json').read_text(encoding='utf-8'))
    changed=[x['path'] for x in source['files'] if sha(CODE/x['path'])!=x['sha256']]
    assert not changed,changed
    assert sha(Path(source['archive']))==source['archive_sha256']
    (OUT/'pack00_command_results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('SOURCE_HASH_UNCHANGED',len(source['files']))

if __name__=='__main__':main()
