"""Host-side inspection of disposable P0-D role containers and mounts."""
import json
import subprocess
import sys
from pathlib import Path

COMPOSE=sys.argv[1]
PYTHON_ROLES=[
    "ground_truth","disclosure_broker","actor","simulator","fixture_store",
    "sut","judge","result_writer_client","mock_gateway",
]
DB_ROLES=["oracle_db","sut_db","result_writer_db"]

def run(args):
    return subprocess.check_output(args,text=True).strip()

def inspect_service(service):
    cid=run(["docker","compose","-f",COMPOSE,"ps","-q",service])
    if not cid:
        raise AssertionError(f"service not running: {service}")
    return json.loads(run(["docker","inspect",cid]))[0]

def main():
    infos={name:inspect_service(name) for name in PYTHON_ROLES+DB_ROLES}
    for name in PYTHON_ROLES:
        info=infos[name]
        # A refused connection is meaningful only if the target really listens.
        run(['docker','compose','-f',COMPOSE,'exec','-T',name,'python','-c',
             "import socket; s=socket.create_connection(('127.0.0.1',9000),2); s.close()"])
        if info["Config"].get("User")!="65532:65532":
            raise AssertionError(f"{name}: not running as dedicated non-root UID")
        if info["HostConfig"].get("Privileged"):
            raise AssertionError(f"{name}: privileged container forbidden")
        if not info["HostConfig"].get("ReadonlyRootfs"):
            raise AssertionError(f"{name}: root filesystem must be read-only")
        if info["HostConfig"].get("CapAdd") not in (None,[]):
            raise AssertionError(f"{name}: unexpected Linux capabilities")
        if 'ALL' not in (info['HostConfig'].get('CapDrop') or []):
            raise AssertionError(f'{name}: all Linux capabilities must be dropped')
        tmpfs=info["HostConfig"].get("Tmpfs") or {}
        if "/tmp" not in tmpfs or "noexec" not in tmpfs["/tmp"] or "nosuid" not in tmpfs["/tmp"]:
            raise AssertionError(f"{name}: /tmp must be isolated noexec/nosuid tmpfs")
        security=info["HostConfig"].get("SecurityOpt") or []
        if "no-new-privileges:true" not in security:
            raise AssertionError(f"{name}: no-new-privileges missing")
        binds=[m for m in info.get("Mounts",[]) if m.get("Type")=="bind"]
        if len(binds)!=1 or binds[0].get("Destination")!="/tests/probe.py" or binds[0].get("RW") is not False:
            raise AssertionError(f"{name}: expected only a read-only probe-code bind mount; got {binds}")
        ports=info["NetworkSettings"].get("Ports") or {}
        if any(mappings for mappings in ports.values()):
            raise AssertionError(f"{name}: host-published port detected")
        if "bridge" in (info["NetworkSettings"].get("Networks") or {}):
            raise AssertionError(f"{name}: default bridge network attached")
        env=info["Config"].get("Env") or []
        keys={item.split("=",1)[0] for item in env}
        if any("PRODUCTION" in key or key.startswith("PROD_") for key in keys):
            raise AssertionError(f"{name}: production env key injected")
    db_volume_names=[]
    for name in DB_ROLES:
        info=infos[name]
        if info["HostConfig"].get("Privileged"):
            raise AssertionError(f"{name}: privileged database container forbidden")
        volumes=[m for m in info.get("Mounts",[]) if m.get("Type")=="volume"]
        if len(volumes)!=1:
            raise AssertionError(f"{name}: expected one dedicated ephemeral DB volume")
        db_volume_names.append(volumes[0]["Name"])
        ports=info["NetworkSettings"].get("Ports") or {}
        if any(mappings for mappings in ports.values()):
            raise AssertionError(f"{name}: database port published to host")
        if "bridge" in (info["NetworkSettings"].get("Networks") or {}):
            raise AssertionError(f"{name}: default bridge network attached")
    if len(set(db_volume_names))!=len(DB_ROLES):
        raise AssertionError("Oracle, SUT and ResultWriter database volumes are shared")

    sut_env={item.split("=",1)[0] for item in infos["sut"]["Config"].get("Env",[])}
    if sut_env & {"ORACLE_WRITE_DSN","ORACLE_READONLY_DSN","RESULT_WRITER_DSN","JUDGE_DSN"}:
        raise AssertionError("SUT received a privileged Oracle/Judge/ResultWriter DSN")
    actor_env={item.split("=",1)[0] for item in infos["actor"]["Config"].get("Env",[])}
    simulator_env={item.split("=",1)[0] for item in infos["simulator"]["Config"].get("Env",[])}
    if any("DSN" in key for key in actor_env|simulator_env):
        raise AssertionError("Actor or Simulator received database credentials")
    judge_env={item.split("=",1)[0] for item in infos["judge"]["Config"].get("Env",[])}
    required={"SUT_READONLY_DSN","ORACLE_READONLY_DSN","RESULT_WRITER_DSN"}
    if not required.issubset(judge_env):
        raise AssertionError("Judge lacks the three distinct least-privilege connection identities")
    endpoints={name:sorted({network['IPAddress'] for network in info['NetworkSettings']['Networks'].values()
                           if network.get('IPAddress')}) for name,info in infos.items()}
    if any(not addresses for addresses in endpoints.values()):
        raise AssertionError('a live service has no probeable container IP')
    Path('p0d-endpoints.json').write_text(json.dumps(endpoints)+'\n',encoding='utf-8')
    print("PASS: distinct role containers, non-root identities, read-only shared code only, isolated DB volumes, no host ports, no default bridge, no production credentials")

if __name__=="__main__":
    main()
