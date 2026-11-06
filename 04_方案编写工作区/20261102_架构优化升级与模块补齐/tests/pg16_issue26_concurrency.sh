#!/usr/bin/env bash
set -euo pipefail

: "${PGHOST:?PGHOST required}"
: "${PGPORT:?PGPORT required}"
: "${PGUSER:?PGUSER required}"
: "${PGPASSWORD:?PGPASSWORD required}"
: "${PGDATABASE:?PGDATABASE required}"

if [[ ! "$PGDATABASE" =~ ^fm_v14_synthetic_[a-z0-9_]+$ ]]; then
  echo "Refusing non-synthetic database: $PGDATABASE" >&2
  exit 2
fi

tenant_a="00000000-0000-4000-8000-000000000026"
tenant_b="00000000-0000-4000-8000-000000000027"
event_id="00000000-0000-4000-8000-000000000028"
occurred="2026-11-06T00:00:00Z"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

insert_sql() {
  local tenant="$1"
  cat <<SQL
BEGIN;
SELECT set_config('fm_v14.tenant_id','$tenant',true);
SET LOCAL ROLE fm_v14_m00;
INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
VALUES('$tenant','$event_id','I26_CONCURRENCY',repeat('c',64),'$occurred');
SELECT pg_sleep(3);
COMMIT;
SQL
}

# Session A owns the unique key briefly. Session B must block, then receive a
# unique_violation after A commits. This tests the real PostgreSQL unique index.
insert_sql "$tenant_a" | psql -X -v ON_ERROR_STOP=1 >"$tmp/session-a.log" 2>&1 &
pid_a=$!
sleep 0.4
set +e
insert_sql "$tenant_a" | psql -X -v ON_ERROR_STOP=1 >"$tmp/session-b.log" 2>&1 &
pid_b=$!
sleep 2
wait "$pid_a"
status_a=$?
wait "$pid_b"
status_b=$?
set -e

if [[ "$status_a" -ne 0 ]]; then
  cat "$tmp/session-a.log" >&2
  echo "Session A unexpectedly failed" >&2
  exit 1
fi
if [[ "$status_b" -eq 0 ]] || ! grep -Eqi 'duplicate key value violates unique constraint|unique_violation' "$tmp/session-b.log"; then
  cat "$tmp/session-b.log" >&2
  echo "Session B did not receive the expected duplicate-key rejection" >&2
  exit 1
fi

# Same event UUID is valid in another tenant because uniqueness is tenant-scoped.
insert_sql "$tenant_b" | psql -X -v ON_ERROR_STOP=1 >"$tmp/session-tenant-b.log" 2>&1

count_a="$(psql -X -At -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id='$tenant_a' AND event_id='$event_id'")"
count_b="$(psql -X -At -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id='$tenant_b' AND event_id='$event_id'")"
[[ "$count_a" == "1" && "$count_b" == "1" ]]

echo "I26_CONCURRENCY_PASS: duplicate same-tenant event rejected; same event UUID accepted across tenants."
