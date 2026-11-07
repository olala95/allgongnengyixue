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
outbox_event_id="00000000-0000-4000-8000-000000000029"
inbox_event_id="00000000-0000-4000-8000-000000000030"
aggregate_id="00000000-0000-4000-8000-000000000099"
event_time="2026-11-06T00:00:00Z"
outbox_time="2026-11-06T00:00:01Z"
inbox_time="2026-11-06T00:00:02Z"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

run_session() {
  local tenant="$1"
  local app_name="$2"
  local statement="$3"
  local log="$4"
  {
    printf "BEGIN;\\n"
    printf "SELECT set_config('fm_v14.tenant_id','%s',true);\\n" "$tenant"
    printf "SET LOCAL ROLE fm_v14_m00;\\n"
    printf "%s\\n" "$statement"
    printf "SELECT 'I26_SESSION_READY';\\nSELECT pg_sleep(3);\\nCOMMIT;\\n"
  } | PGAPPNAME="$app_name" psql -X -qAt -v ON_ERROR_STOP=1 >"$log" 2>&1
}

race_idempotent() {
  local name="$1"
  local tenant="$2"
  local statement="$3"
  local log_a="$tmp/$name-a.log"
  local log_b="$tmp/$name-b.log"
  local app_a="i26_${name}_a"
  local app_b="i26_${name}_b"
  local pid_a pid_b status_a=0 status_b=0 blocked=0
  local waiters result_a result_b

  run_session "$tenant" "$app_a" "$statement" "$log_a" &
  pid_a=$!
  local ready=0
  for attempt in $(seq 1 100); do
    if grep -q '^I26_SESSION_READY$' "$log_a"; then ready=1; break; fi
    if ! kill -0 "$pid_a" 2>/dev/null; then break; fi
    sleep 0.05
  done
  if [[ "$ready" -ne 1 ]]; then
    wait "$pid_a" || true
    cat "$log_a" >&2
    echo "I26 first session never reached its uncommitted insert: $name" >&2
    return 1
  fi
  run_session "$tenant" "$app_b" "$statement" "$log_b" &
  pid_b=$!

  for attempt in $(seq 1 40); do
    waiters="$(psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM pg_stat_activity WHERE application_name='$app_b' AND wait_event_type='Lock'")"
    if [[ "$waiters" -ge 1 ]]; then blocked=1; break; fi
    sleep 0.1
  done

  set +e
  wait "$pid_a"; status_a=$?
  wait "$pid_b"; status_b=$?
  set -e

  if [[ "$status_a" -ne 0 || "$status_b" -ne 0 || "$blocked" -ne 1 ]]; then
    echo "I26 concurrency failure: $name (status_a=$status_a status_b=$status_b lock_wait_seen=$blocked)" >&2
    cat "$log_a" "$log_b" >&2
    return 1
  fi

  result_a="$(grep -E '^[01]$' "$log_a" | tail -n 1 || true)"
  result_b="$(grep -E '^[01]$' "$log_b" | tail -n 1 || true)"
  if ! { [[ "$result_a" == "1" && "$result_b" == "0" ]] || [[ "$result_a" == "0" && "$result_b" == "1" ]]; }; then
    echo "I26 concurrency failure: $name expected one insert and one idempotent no-op" >&2
    cat "$log_a" "$log_b" >&2
    return 1
  fi
  echo "I26 concurrency PASS: $name; lock wait observed; winner=1 loser=0"
}

seed_identity() {
  local tenant="$1"
  local id="$2"
  local occurred="$3"
  psql -X -qAt -v ON_ERROR_STOP=1 <<SQL
BEGIN;
SELECT set_config('fm_v14.tenant_id','$tenant',true);
SET LOCAL ROLE fm_v14_m00;
INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
VALUES('$tenant','$id','I26_CONCURRENCY',repeat('c',64),'$occurred');
COMMIT;
SQL
}

identity_statement="WITH inserted AS (
  INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
  VALUES('$tenant_a','$event_id','I26_CONCURRENCY',repeat('c',64),'$event_time')
  ON CONFLICT(tenant_id,event_id) DO NOTHING
  RETURNING 1
)
SELECT count(*) FROM inserted;"
race_idempotent "event_identity" "$tenant_a" "$identity_statement"

seed_identity "$tenant_b" "$event_id" "$event_time"

seed_identity "$tenant_a" "$outbox_event_id" "$outbox_time"
outbox_statement="WITH inserted AS (
  INSERT INTO fm_v14.m00_outbox(
    tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,
    schema_version,producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload,delivery_state
  ) VALUES(
    '$tenant_a','$outbox_event_id','$outbox_time','$aggregate_id',1,'m00.i26.concurrent',1,
    'I26_CONCURRENCY','issue26','outbox-race',1,'i26-concurrency-trace',
    jsonb_build_object('object_ref','outbox-race','aggregate_version',1,'reason_code','I26'),'PENDING'
  )
  ON CONFLICT(tenant_id,occurred_at,event_id) DO NOTHING
  RETURNING 1
)
SELECT count(*) FROM inserted;"
race_idempotent "outbox" "$tenant_a" "$outbox_statement"

seed_identity "$tenant_a" "$inbox_event_id" "$inbox_time"
inbox_statement="WITH inserted AS (
  INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
  VALUES('$tenant_a','i26-concurrency','$inbox_event_id',repeat('e',64),'i26-inbox-receipt')
  ON CONFLICT(tenant_id,consumer,event_id) DO NOTHING
  RETURNING 1
)
SELECT count(*) FROM inserted;"
race_idempotent "inbox" "$tenant_a" "$inbox_statement"

identity_count="$(psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id='$tenant_a' AND event_id='$event_id'")"
tenant_b_count="$(psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id='$tenant_b' AND event_id='$event_id'")"
outbox_count="$(psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_outbox WHERE tenant_id='$tenant_a' AND event_id='$outbox_event_id'")"
inbox_count="$(psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_inbox WHERE tenant_id='$tenant_a' AND consumer='i26-concurrency' AND event_id='$inbox_event_id'")"

[[ "$identity_count" == "1" && "$tenant_b_count" == "1" && "$outbox_count" == "1" && "$inbox_count" == "1" ]] || {
  echo "I26 concurrency final counts invalid: identity=$identity_count tenant_b=$tenant_b_count outbox=$outbox_count inbox=$inbox_count" >&2
  exit 1
}

echo "I26_CONCURRENCY_PASS: concurrent EventIdentity, Outbox and Inbox idempotency verified; lock waits observed; tenant-scoped event UUID uniqueness verified."
