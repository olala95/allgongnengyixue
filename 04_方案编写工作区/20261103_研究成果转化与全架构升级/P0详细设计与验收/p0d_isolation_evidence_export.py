"""Capture container-level P0-D role-isolation evidence for a CI artifact."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

COMPOSE=sys.argv[1]
OUT=Path("p0d-role-isolation-evidence.json")
PROBE_LOG=Path("p0d-role-probes.log")
ROLES=["ground_truth","disclosure_broker","actor","simulator","sut","judge","result_writer_client"]
SUPPORTS=["fixture_store","mock_gateway"]
DATABASES=["oracle_db","sut_db","result_writer_db"]

def run(args):
    return subprocess.check_output(args,text=True).strip()

def load_probe_results():
    if not PROBE_LOG.exists():
        raise AssertionError("role probe log missing; evidence cannot be exported")
    results={}
    for line in PROBE_LOG.read_text(encoding="utf-8").splitlines():
        if line.startswith("PASS ") and ":" in line:
            role=line.split(":",1)[0].split()[1]
            results[role]=line
    missing=set(ROLES)-set(results)
    if missing:
        raise AssertionError("missing successful role probes: "+",".join(sorted(missing)))
    return results

def inspect(service,probe_results):
    cid=run(["docker","compose","-f",COMPOSE,"ps","-q",service])
    if not cid:
        raise AssertionError("container missing: "+service)
    info=json.loads(run(["docker","inspect",cid]))[0]
    probe=probe_results.get(service)
    mounts=[
      {"type":m.get("Type"),"destination":m.get("Destination"),"read_write":m.get("RW"),
       "name":m.get("Name") if m.get("Type")=="volume" else None}
      for m in info.get("Mounts",[])
    ]
    return {
      "service":service,
      "container_id":cid[:12],
      "user":info["Config"].get("User"),
      "readonly_rootfs":info["HostConfig"].get("ReadonlyRootfs"),
      "privileged":info["HostConfig"].get("Privileged"),
      "cap_add":info["HostConfig"].get("CapAdd") or [],
      "security_options":info["HostConfig"].get("SecurityOpt") or [],
      "tmpfs":info["HostConfig"].get("Tmpfs") or {},
      "mounts":mounts,
      "networks":sorted((info["NetworkSettings"].get("Networks") or {}).keys()),
      "host_ports":info["NetworkSettings"].get("Ports") or {},
      "environment_key_names":sorted(x.split("=",1)[0] for x in (info["Config"].get("Env") or [])),
      "probe_output":probe,
    }

def main():
    services=ROLES+SUPPORTS+DATABASES
    probe_results=load_probe_results()
    database_evidence=Path('p0d-database-isolation-evidence.json')
    database_report=json.loads(database_evidence.read_text(encoding='utf-8'))
    network_policy=Path('p0d-network-policy-evidence.json')
    policy_report=json.loads(network_policy.read_text(encoding='utf-8'))
    if (len(policy_report)!=9 or {row['role'] for row in policy_report}!=set(ROLES+SUPPORTS)
        or any(row.get('role_network_admin_granted') is not False or ':OUTPUT DROP' not in row['applied_rules']
               for row in policy_report)):
        raise AssertionError('all role network namespaces require default-deny policy evidence')
    if (database_report.get('checks_passed')!=67 or len(database_report.get('checks',[]))!=67
        or not all(row.get('passed') is True for row in database_report['checks'])
        or database_report.get('private_oracle_used') is not False):
        raise AssertionError('authenticated synthetic PostgreSQL role evidence incomplete')
    report={
      "report_kind":"SYNTHETIC_ONLY_P0D_PHYSICAL_ROLE_ISOLATION",
      "github_run_id":os.getenv("GITHUB_RUN_ID"),
      "github_sha":os.getenv("GITHUB_SHA"),
      "scope":"Disposable CI containers, internal Docker networks and synthetic PostgreSQL volumes only",
      "roles_and_databases":[inspect(name,probe_results) for name in services],
      "probe_log_sha256":hashlib.sha256(PROBE_LOG.read_bytes()).hexdigest(),
      "database_evidence_sha256":hashlib.sha256(database_evidence.read_bytes()).hexdigest(),
      "authenticated_database_checks_passed":database_report['checks_passed'],
      "network_policy_evidence_sha256":hashlib.sha256(network_policy.read_bytes()).hexdigest(),
      "required_network_controls":[
        "all Python role targets listened on port 9000 before deny probes",
        "direct IP probes covered every live container interface",
        "all role probes passed allowlisted and denied endpoint checks",
        "all role probes denied external egress",
        "Python role containers use UID 65532, read-only rootfs, no-new-privileges, no capabilities",
        "only read-only test-code bind mount is shared",
        "Oracle, SUT and ResultWriter use distinct named database volumes",
        "no host-published ports and no default bridge network",
      ],
    }
    canonical=json.dumps(report,sort_keys=True,separators=(",",":"),ensure_ascii=False)
    digest=hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    report["report_sha256"]=digest
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"artifact":str(OUT),"report_sha256":digest,"services":len(services),
                      "role_probes":len(ROLES)},ensure_ascii=False))

if __name__=="__main__": main()
