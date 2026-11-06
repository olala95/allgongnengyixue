"""Container-level P0-D network and identity isolation probes."""
import os
import json
import socket
import sys

PORTS = {
    "oracle_db":5432,"sut_db":5432,"result_writer_db":5432,
    "disclosure_broker":9000,"actor":9000,"simulator":9000,
    "fixture_store":9000,"sut":9000,"judge":9000,
    "result_writer_client":9000,"mock_gateway":9000,"ground_truth":9000,
}
EXPECT = {
    "ground_truth": {"oracle_db":5432},
    "disclosure_broker": {"oracle_db":5432,"actor":9000},
    "actor": {"disclosure_broker":9000,"sut":9000},
    "simulator": {"fixture_store":9000,"sut":9000},
    "sut": {"actor":9000,"sut_db":5432,"mock_gateway":9000},
    "judge": {"oracle_db":5432,"sut_db":5432,"result_writer_db":5432},
    "result_writer_client": {"result_writer_db":5432},
}
DENY = {
    "ground_truth": {"sut":9000,"actor":9000,"judge":9000,"result_writer_client":9000,
                     "sut_db":5432,"result_writer_db":5432,"fixture_store":9000,"mock_gateway":9000},
    "disclosure_broker": {"sut":9000,"judge":9000,"result_writer_db":5432,"fixture_store":9000,"mock_gateway":9000},
    "actor": {"oracle_db":5432,"judge":9000,"result_writer_db":5432,"sut_db":5432,
              "fixture_store":9000,"simulator":9000,"result_writer_client":9000,"mock_gateway":9000},
    "simulator": {"oracle_db":5432,"judge":9000,"result_writer_db":5432,"sut_db":5432,
                  "actor":9000,"disclosure_broker":9000,"mock_gateway":9000},
    "sut": {"oracle_db":5432,"judge":9000,"result_writer_db":5432,"fixture_store":9000,
            "disclosure_broker":9000,"simulator":9000,"result_writer_client":9000},
    "judge": {"sut":9000,"actor":9000,"simulator":9000,"fixture_store":9000,
              "disclosure_broker":9000,"mock_gateway":9000,"ground_truth":9000},
    "result_writer_client": {"oracle_db":5432,"sut_db":5432,"sut":9000,"judge":9000,
                             "actor":9000,"simulator":9000,"fixture_store":9000},
}

def can_connect(host,port):
    # Probe every real container address. DNS denial alone does not prove that
    # direct IP access is denied; getaddrinfo also ignores socket timeouts.
    endpoints=json.loads(os.environ['P0D_PROBE_ENDPOINTS'])
    addresses=['1.1.1.1'] if host=='1.1.1.1' else endpoints[host]
    if not addresses:
        raise AssertionError('missing live container addresses: '+host)
    for address in addresses:
        try:
            with socket.create_connection((address,port),timeout=2):
                return True
        except OSError:
            pass
    return False

def main(role):
    if role not in EXPECT:
        raise SystemExit("unknown role: "+role)
    if os.getuid()!=65532:
        raise AssertionError(f"{role} must run as non-root uid 65532; got {os.getuid()}")
    if os.access("/tests/probe.py",os.W_OK):
        raise AssertionError("shared test mount unexpectedly writable")
    env_names=set(os.environ)
    if any("PRODUCTION" in key or key.startswith("PROD_") for key in env_names):
        raise AssertionError("production credential/endpoint variable detected")
    if role=="sut":
        forbidden={"ORACLE_READONLY_DSN","ORACLE_WRITE_DSN","RESULT_WRITER_DSN","JUDGE_DSN"}
        if env_names & forbidden:
            raise AssertionError("SUT has Oracle/Judge/ResultWriter credentials")
    if role=="actor" and any("DSN" in key for key in env_names):
        raise AssertionError("Actor must not receive database credentials")
    if role=="simulator" and any("DSN" in key for key in env_names):
        raise AssertionError("Simulator must not receive database credentials")
    for target,port in EXPECT[role].items():
        if not can_connect(target,port):
            raise AssertionError(f"{role} cannot reach required allowlisted endpoint {target}:{port}")
    for target,port in DENY.get(role,{}).items():
        if can_connect(target,port):
            raise AssertionError(f"{role} reached forbidden endpoint {target}:{port}")
    if can_connect("1.1.1.1",443):
        raise AssertionError(f"{role} has unexpected external network egress")
    print(f"PASS {role}: allowlist={len(EXPECT[role])}, denied={len(DENY.get(role,{}))}, external_egress=DENY")
    return 0

if __name__=="__main__":
    raise SystemExit(main(sys.argv[1]))
