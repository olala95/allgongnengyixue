import json
import run_pack00_l0 as r

def main():
    previous=json.loads((r.OUT/'pack00_command_results.json').read_text(encoding='utf-8'))
    (r.OUT/'earlier_command_results.json').write_text(json.dumps(previous,ensure_ascii=False,indent=2),encoding='utf-8')
    r.records.extend(previous)
    r.run('collect_pg_nodeids',[r.PY,'-m','pytest','--collect-only','-o','addopts=','-q','-m','pg','-p','no:cacheprovider'])
    r.run('collect_all_nodeids',[r.PY,'-m','pytest','--collect-only','-o','addopts=','-q','-p','no:cacheprovider'])
    r.run('pytest_non_pg_local',[r.PY,'-m','pytest','-vv','-m','not pg','-o','addopts=','-o','faulthandler_timeout=10','-p','no:cacheprovider'],timeout=25)
    r.run('pytest_db_offline_subset',[r.PY,'-m','pytest','-q','backend/tests/test_dev03_database.py','-k','not health_remains and not app_lifespan',
         '-p','no:cacheprovider','--junitxml='+str(r.OUT/'offline_subset.junit.xml')],timeout=45)
    r.run('ruff_machine',[r.PY,'-m','ruff','check','--no-cache','--output-format','json','backend/src','backend/tests','scripts','migrations'])
    r.run('ruff_migrations_checked',[r.PY,'-m','ruff','check','--no-cache','--config','include = ["**/*.py"]','migrations'])

if __name__=='__main__':main()
