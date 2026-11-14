"""Install egress allowlists inside disposable role network namespaces only.

The short-lived setup helper has NET_ADMIN in the target container namespace;
it never uses host networking, privileged mode, host mounts or the Docker socket.
Application roles keep zero capabilities and cannot change these rules.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


compose=sys.argv[1]
directory=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('p0d_probe',directory/'p0d_network_probe.py')
probe=importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
endpoints=json.loads(Path('p0d-endpoints.json').read_text(encoding='utf-8'))
dockerfile=(directory/'p0d_network_guard.Dockerfile').read_text(encoding='utf-8')
subprocess.run(['docker','build','--tag','fm-p0d-netguard:synthetic','-'],input=dockerfile,text=True,check=True)
policies=[]
for role in ['ground_truth','disclosure_broker','actor','simulator','fixture_store',
             'sut','judge','result_writer_client','mock_gateway']:
    cid=subprocess.check_output(['docker','compose','-f',compose,'ps','-q',role],text=True).strip()
    assert cid
    lines=['*filter',':INPUT ACCEPT [0:0]',':FORWARD DROP [0:0]',':OUTPUT DROP [0:0]',
           '-A OUTPUT -o lo -j ACCEPT',
           '-A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT']
    allowed=probe.EXPECT.get(role,{})
    for target,port in allowed.items():
        for address in endpoints[target]:
            lines.append(f'-A OUTPUT -d {address} -p tcp --dport {port} -j ACCEPT')
    lines+=['-A OUTPUT -j REJECT','COMMIT']
    rules='\n'.join(lines)+'\n'
    helper=['docker','run','--rm','-i','--network','container:'+cid,
            '--read-only','--cap-drop','ALL','--cap-add','NET_ADMIN',
            '--security-opt','no-new-privileges:true',
            '--entrypoint','sh','fm-p0d-netguard:synthetic','-ec',
            "iptables-restore; printf '*filter\\n:INPUT ACCEPT [0:0]\\n:FORWARD DROP [0:0]\\n:OUTPUT DROP [0:0]\\n-A OUTPUT -o lo -j ACCEPT\\nCOMMIT\\n' | ip6tables-restore; iptables-save; ip6tables-save"]
    result=subprocess.run(helper,input=rules,text=True,capture_output=True,check=True)
    assert ':OUTPUT DROP' in result.stdout
    policies.append({'role':role,'ipv4_rules':rules,'applied_rules':result.stdout,
                     'helper_scope':'target container network namespace only',
                     'role_network_admin_granted':False})
Path('p0d-network-policy-evidence.json').write_text(json.dumps(policies,indent=2)+'\n',encoding='utf-8')
print(f'PASS default-deny network policies applied to {len(policies)} isolated role namespaces')
