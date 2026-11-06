"""Authenticate synthetic DB roles from each role's actual network namespace.

No private Judge assets or GitHub credentials are used. Temporary psql clients
share the target role's network namespace, without mounting its filesystem.
"""
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit


COMPOSE = sys.argv[1]
RESULTS = []


def compose(*args, **kwargs):
    return subprocess.run(
        ["docker", "compose", "-f", COMPOSE, *args],
        text=True, capture_output=True, check=True, **kwargs,
    ).stdout.strip()


def initialize(service, owner, database, roles):
    statements = [
        f'REVOKE ALL ON DATABASE {database} FROM PUBLIC;',
        'REVOKE CREATE ON SCHEMA public FROM PUBLIC;',
        'CREATE TABLE public.synthetic_record(id text PRIMARY KEY, value text NOT NULL);',
        "INSERT INTO public.synthetic_record VALUES ('baseline','synthetic-only');",
    ]
    for role, password, grants in roles:
        statements.extend([
            f"CREATE ROLE {role} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD '{password}';",
            f'GRANT CONNECT ON DATABASE {database} TO {role};',
            f'GRANT USAGE ON SCHEMA public TO {role};',
            f'GRANT {grants} ON public.synthetic_record TO {role};',
        ])
    compose('exec', '-T', service, 'psql', '-X', '-v', 'ON_ERROR_STOP=1',
            '-U', owner, '-d', database, input='\n'.join(statements))


def connection(service, key):
    cid = compose('ps', '-q', service)
    info = json.loads(subprocess.check_output(['docker', 'inspect', cid], text=True))[0]
    env = dict(value.split('=', 1) for value in info['Config']['Env'])
    dsn = urlsplit(env[key])
    assert dsn.scheme == 'postgresql' and dsn.hostname in {'oracle_db', 'sut_db', 'result_writer_db'}
    assert dsn.username and dsn.password and dsn.path
    return cid, dsn


def query(service, key, sql, *, denial=False, bad_password=False):
    cid, dsn = connection(service, key)
    command = [
        'docker', 'run', '--rm', '-i', '--network', 'container:' + cid,
        '--user', '65532:65532', '--read-only', '--cap-drop', 'ALL',
        '--security-opt', 'no-new-privileges:true',
        '-e', 'PGPASSWORD=' + ('invalid-synthetic-password' if bad_password else dsn.password),
        '-e', 'PGCONNECT_TIMEOUT=5', '--entrypoint', 'psql', 'postgres:16',
        '-X', '-qAt', '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=verbose',
        '-h', dsn.hostname, '-p', str(dsn.port or 5432),
        '-U', dsn.username, '-d', dsn.path[1:],
    ]
    result = subprocess.run(command, input=sql, text=True, capture_output=True, timeout=20)
    expected = 'password authentication failed for user' if bad_password else '42501'
    if denial or bad_password:
        if result.returncode == 0 or expected not in result.stderr:
            raise AssertionError(f'{service}/{key}: expected {expected}; got {result.returncode}: {result.stderr}')
    elif result.returncode:
        raise AssertionError(f'{service}/{key}: authenticated query failed: {result.stderr}')
    RESULTS.append({'role': service, 'database': dsn.hostname, 'user': dsn.username,
                    'expected': expected if denial or bad_password else 'ALLOW', 'passed': True})
    return result.stdout.strip()


def main():
    initialize('oracle_db', 'oracle_owner', 'oracle_synthetic', [
        ('oracle_writer', 'synthetic-only', 'SELECT, INSERT, UPDATE'),
        ('oracle_reader', 'synthetic-readonly', 'SELECT'),
        ('judge_ro', 'synthetic-readonly', 'SELECT'),
    ])
    initialize('sut_db', 'sut_owner', 'sut_synthetic', [
        ('sut_app', 'synthetic-sut-only', 'SELECT, INSERT, UPDATE'),
        ('judge_ro', 'synthetic-readonly', 'SELECT'),
    ])
    initialize('result_writer_db', 'result_owner', 'eval_results', [
        ('result_writer', 'synthetic-insert-only', 'INSERT'),
    ])
    readers = [('disclosure_broker', 'ORACLE_READONLY_DSN'),
               ('judge', 'ORACLE_READONLY_DSN'), ('judge', 'SUT_READONLY_DSN')]
    writers = [('ground_truth', 'ORACLE_WRITE_DSN'), ('sut', 'SUT_DATABASE_DSN')]
    result_writers = [('judge', 'RESULT_WRITER_DSN'), ('result_writer_client', 'RESULT_WRITER_DSN')]
    for service, key in readers + writers + result_writers:
        assert query(service, key, 'SELECT current_user;') == connection(service, key)[1].username
        query(service, key, 'SELECT 1;', bad_password=True)
        query(service, key, 'CREATE ROLE unauthorized_role;', denial=True)
        query(service, key, 'CREATE TABLE public.unauthorized_table(id int);', denial=True)
        flags = query(service, key, "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user;")
        assert flags == 'f', f'{service}: elevated PostgreSQL role'
    for service, key in readers:
        assert query(service, key, "SELECT value FROM public.synthetic_record WHERE id='baseline';") == 'synthetic-only'
        for sql in ["INSERT INTO public.synthetic_record VALUES ('forbidden','x');",
                    "UPDATE public.synthetic_record SET value='x';",
                    'DELETE FROM public.synthetic_record;', 'TRUNCATE public.synthetic_record;',
                    'DROP TABLE public.synthetic_record;']:
            query(service, key, sql, denial=True)
    for service, key in writers:
        query(service, key, f"INSERT INTO public.synthetic_record VALUES ('{service}','synthetic-write');")
        query(service, key, f"UPDATE public.synthetic_record SET value='synthetic-updated' WHERE id='{service}';")
    for service, key in result_writers:
        query(service, key, f"INSERT INTO public.synthetic_record VALUES ('{service}','synthetic-result');")
        for sql in ['SELECT * FROM public.synthetic_record;',
                    "UPDATE public.synthetic_record SET value='x';",
                    'DELETE FROM public.synthetic_record;', 'TRUNCATE public.synthetic_record;']:
            query(service, key, sql, denial=True)
    report = {'report_kind': 'SYNTHETIC_ONLY_AUTHENTICATED_POSTGRESQL_ROLE_ISOLATION',
              'private_oracle_used': False, 'github_identity_acl_tested': False,
              'network_namespace': 'same as the named live role container',
              'checks_passed': len(RESULTS), 'checks': RESULTS}
    Path('p0d-database-isolation-evidence.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'PASS authenticated synthetic PostgreSQL role isolation: {len(RESULTS)} checks')


if __name__ == '__main__':
    main()
