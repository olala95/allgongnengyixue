"""Acceptance runner for a NEW, disposable, task-owned local PG16 container.

The PowerShell launcher verifies container identity and supplies a private URL.
This runner never changes source, triggers, roles, production data or CI branches.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,re,subprocess,sys,time
import xml.etree.ElementTree as ET

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def target_url(value):
    from sqlalchemy.engine import make_url
    u=make_url(value)
    if (u.drivername,u.host,u.port,u.database,u.username)!=('postgresql+psycopg','127.0.0.1',55432,'nutrition_dev03','dev03'):
        raise RuntimeError('Refuse non-approved PG16 target')
    return u

def junit_counts(path):
    if not path.is_file():return None
    cases=ET.parse(path).getroot().findall('.//testcase')
    return dict(collected=len(cases),passed=sum(not any(c.find(x) is not None for x in ('failure','error','skipped')) for c in cases),
                failed=sum(c.find('failure') is not None for c in cases),errors=sum(c.find('error') is not None for c in cases),
                skipped=sum(c.find('skipped') is not None for c in cases),
                xfailed=sum(c.find('skipped') is not None and c.find('skipped').get('type')=='pytest.xfail' for c in cases))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--code-root',type=Path,required=True)
    parser.add_argument('--evidence-root',type=Path,required=True);parser.add_argument('--run-id',required=True)
    args=parser.parse_args();root=args.code_root.resolve();out=args.evidence_root.resolve();out.mkdir(parents=True,exist_ok=True)
    if not re.fullmatch(r'p00_[a-z0-9_]+',args.run_id):raise RuntimeError('Invalid owned run ID')
    if os.getenv('PACK00_DISPOSABLE_RUN_ID')!=args.run_id:raise RuntimeError('Disposable launcher receipt missing')
    target_url(os.environ['PN_DATABASE_URL'])
    from sqlalchemy import create_engine,inspect,text
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    sys.path.insert(0,str(root/'backend/src'))
    from nutrition_agent.models import Base
    expected_tables=set(Base.metadata.tables);expected_heads=ScriptDirectory.from_config(Config(str(root/'alembic.ini'))).get_heads()
    if expected_heads!=['m00_0001']:raise RuntimeError('This frozen script targets DEV03 original; re-inventory other heads')
    source=json.loads((Path(__file__).parent/'dev03_source_manifest.json').read_text(encoding='utf-8'))
    for f in source['files']:
        if digest(root/f['path'])!=f['sha256']:raise RuntimeError('Source changed; re-inventory before acceptance')
    env=os.environ.copy();env.update(PN_ENVIRONMENT='local',PN_DB_ENABLED='true',PYTHONPATH=str(root/'backend/src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    env['PATH']=str(Path(sys.executable).parent)+os.pathsep+env.get('PATH','')
    records=[];failures=[]
    def write_receipt():
        (out/'local_pg16_execution_receipt.json').write_text(json.dumps(dict(run_id=args.run_id,environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY',production_usable=False,
          commands=records,local_failure_ids=failures,ci='NOT_RUN',independent_release='NOT_APPROVED',pack1_release='HOLD'),ensure_ascii=False,indent=2),encoding='utf-8')
    def scrub(value):
        password=target_url(env['PN_DATABASE_URL']).password
        if password:value=value.replace(password,'[REDACTED]')
        return re.sub(r'postgresql\+psycopg://\S+','[REDACTED_DATABASE_URL]',value)
    def command(id,arguments,db=True,timeout=120):
        runenv=env.copy();runenv['PN_DB_ENABLED']='true' if db else 'false'
        if not db:runenv.pop('PN_DATABASE_URL',None)
        start=datetime.now(timezone.utc).isoformat()
        try:
            p=subprocess.run([sys.executable,*arguments],cwd=root,env=runenv,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
            code=p.returncode;output=p.stdout+'\n'+p.stderr
        except subprocess.TimeoutExpired as exc:
            val=lambda x:x.decode('utf-8',errors='replace') if isinstance(x,bytes) else (x or '')
            code=124;output=val(exc.stdout)+'\n'+val(exc.stderr)+'\nTIMEOUT_SECONDS='+str(timeout)
        log=out/(id+'.log');log.write_text(scrub(output),encoding='utf-8')
        rec=dict(id=id,command=['python',*arguments],started_at=start,exit_code=code,status='PASS' if code==0 else 'FAIL',log=log.name,sha256=digest(log))
        records.append(rec)
        if code:failures.append(id)
        write_receipt();print(id+' '+rec['status'],flush=True);return code,output
    def snapshot(name,require_empty=False):
        target_url(env['PN_DATABASE_URL'])
        engine=create_engine(env['PN_DATABASE_URL'],connect_args={'connect_timeout':5,'options':'-c statement_timeout=15000'},hide_parameters=True)
        try:
            with engine.connect() as conn:
                version=int(conn.execute(text('SHOW server_version_num')).scalar_one())
                database,user=conn.execute(text('SELECT current_database(), current_user')).one()
                if not 160000<=version<170000 or (database,user)!=('nutrition_dev03','dev03'):raise RuntimeError('Actual server identity/version mismatch')
                i=inspect(conn);tables=i.get_table_names(schema='public')
                if require_empty and tables:raise RuntimeError('Disposable acceptance requires a completely empty database')
                if not set(tables)<=expected_tables|{'alembic_version'}:raise RuntimeError('Unexpected tables; refuse downgrade')
                heads=conn.execute(text('SELECT version_num FROM alembic_version')).scalars().all() if 'alembic_version' in tables else []
                obj=dict(server_version_num=version,database=database,user=user,heads=sorted(heads),tables=sorted(tables),
                         columns={t:[dict(name=c['name'],type=str(c['type']),nullable=c['nullable']) for c in i.get_columns(t)] for t in sorted(tables)})
        finally:engine.dispose()
        p=out/(name+'.json');p.write_text(json.dumps(obj,indent=2),encoding='utf-8');return obj
    snapshot('before',require_empty=True)
    command('compileall',['-m','compileall','-q','backend/src','scripts','migrations'],db=False)
    command('contract',['scripts/check_contract.py'],db=False)
    command('ruff',['-m','ruff','check','--no-cache','backend/src','backend/tests','scripts','migrations'],db=False)
    command('ruff_migrations',['-m','ruff','check','--no-cache','--config','include = ["**/*.py"]','migrations'],db=False)
    command('collect_pg',['-m','pytest','--collect-only','-o','addopts=','-q','-m','pg','-p','no:cacheprovider'],db=False)
    if command('upgrade',['scripts/db_migrate.py','upgrade'])[0]:raise RuntimeError('Upgrade failed; no downgrade attempted')
    command('db_check',['scripts/db_check.py']);up=snapshot('after_upgrade')
    if up['heads']!=expected_heads or set(up['tables'])!=expected_tables|{'alembic_version'}:raise RuntimeError('Migrated schema/head mismatch')
    command('pytest_non_pg',['-m','pytest','-q','-m','not pg','-p','no:cacheprovider','--junitxml='+str(out/'non_pg.xml')],db=False)
    code,collect=command('collect_pg_exact',['-m','pytest','--collect-only','-o','addopts=','-q','-m','pg','-p','no:cacheprovider'])
    collected=[line for line in collect.splitlines() if re.match(r'^backend[/\\]tests[/\\].*::',line)]
    if code or not collected:raise RuntimeError('PG collection failed or empty')
    command('pytest_pg',['-m','pytest','-q','-m','pg','-p','no:cacheprovider','--junitxml='+str(out/'pg.xml')])
    counts=junit_counts(out/'pg.xml')
    pg_pass=bool(counts and counts['collected']==len(collected) and counts['passed']==len(collected) and not any(counts[k] for k in ('failed','errors','skipped','xfailed')))
    if not pg_pass:failures.append('PG_NOT_ALL_COLLECTED_PASSED_ZERO_SKIP')
    command('alembic_check',['-m','alembic','check'])
    command('pytest_all',['-m','pytest','-q','-p','no:cacheprovider','--junitxml='+str(out/'all.xml')])
    # Only the newly created, empty-at-start, task-owned container reaches here.
    snapshot('before_roundtrip')
    if command('downgrade_base',['-m','alembic','downgrade','base'])[0]:raise RuntimeError('Downgrade failed')
    down=snapshot('after_downgrade')
    if set(down['tables'])-{'alembic_version'} or down['heads']:raise RuntimeError('Downgrade left application tables/head')
    if command('reupgrade',['scripts/db_migrate.py','upgrade'])[0]:raise RuntimeError('Re-upgrade failed')
    command('recheck',['scripts/db_check.py']);command('redrift',['-m','alembic','check'])
    again=snapshot('after_reupgrade')
    if up!=again:failures.append('ROUNDTRIP_SCHEMA_CHANGED')
    (out/'pg_test_counts.json').write_text(json.dumps(dict(collected=len(collected),actual=counts,all_passed_zero_skip=pg_pass),indent=2),encoding='utf-8')
    write_receipt()
    return 1 if failures else 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        # No exception text/connection URL is printed; detailed command logs scrub secrets.
        print('PACK00_ACCEPTANCE_STOPPED='+type(exc).__name__);sys.exit(2)
