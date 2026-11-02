import json
import run_pack00_l0 as r
def main():
    r.records.extend(json.loads((r.OUT/'pack00_command_results.json').read_text(encoding='utf-8')))
    r.run('pytest_db_offline_subset_corrected',[r.PY,'-m','pytest','-q','backend/tests/test_dev03_database.py','-k','not health_remains and not app_lifespan',
         '-p','no:cacheprovider','--junitxml='+str(r.OUT/'offline_subset_corrected.junit.xml')],timeout=45)
    r.run('gate_config_validation',[r.PY,r.OUT/'validate_pack00_gate_config.py'])
    r.run('python_socketpair_probe',[r.PY,'-c','import faulthandler,socket; faulthandler.dump_traceback_later(2); a,b=socket.socketpair(); a.close(); b.close(); print("SOCKETPAIR_OK")'],timeout=5)
    r.run('pg16_driver_compile',[r.PY,'-m','py_compile',r.OUT/'pack00_pg16_driver.py',r.OUT/'validate_pack00_gate_config.py'])
if __name__=='__main__':main()
