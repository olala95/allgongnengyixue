#!/usr/bin/env bash
set -euo pipefail

: "${PGHOST:?PGHOST is required}"
: "${PGUSER:?PGUSER is required}"
: "${PGDATABASE:?PGDATABASE is required}"

tenant="00000000-0000-4000-8000-000000000099"
event_identity_id="00000000-0000-4000-8000-000000000098"
outbox_event_id="00000000-0000-4000-8000-000000000097"
inbox_event_id="00000000-0000-4000-8000-000000000096"
aggregate="00000000-0000-4000-8000-000000000095"

race_one() {
  local name="$1"
  local statement="$2"
  local log1="/tmp/issue26_${name}_1.log"
  local log2="/tmp/issue26_${name}_2.log"
  local pid1 pid2 status1=0 status2=0

  psql -X -qAt -v ON_ERROR_STOP=1 -c "BEGIN; SET LOCAL ROLE fm_v14_m00; SELECT set_config('fm_v14.tenant_id','${tenant}',true); SELECT pg_sleep(0.5); ${statement}; COMMIT;" >"${log1}" 2>&1 &
  pid1=$!
  psql -X -qAt -v ON_ERROR_STOP=1 -c "BEGIN; SET LOCAL ROLE fm_v14_m00; SELECT set_config('fm_v14.tenant_id','${tenant}',true); SELECT pg_sleep(0.5); ${statement}; COMMIT;" >"${log2}" 2>&1 &
  pid2=$!

  wait "${pid1}" || status1=$?
  wait "${pid2}" || status2=$?

  if ! { [[ "${status1}" -eq 0 && "${status2}" -ne 0 ]] || [[ "${status1}" -ne 0 && "${status2}" -eq 0 ]]; }; then
    echo "PG16_I26_CONCURRENCY_FAIL: ${name}; exit codes ${status1}/${status2}" >&2
    cat "${log1}" "${log2}" >&2
    return 1
  fi
  echo "PG16_I26_CONCURRENCY_PASS: ${name}; exactly one concurrent writer committed"
}

race_one "event_identity" "INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at) VALUES('${tenant}','${event_identity_id}','SYNTHETIC_RACE',repeat('c',64),'2026-11-06T00:00:00Z')"

count="$(psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id='${tenant}' AND event_id='${event_identity_id}'")"
[[ "${count}" == "1" ]] || { echo "event_identity winner count=${count}, expected 1" >&2; exit 1; }

psql -X -v ON_ERROR_STOP=1 -qAt -c "BEGIN; SET LOCAL ROLE fm_v14_m00; SELECT set_config('fm_v14.tenant_id','${tenant}',true); INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at) VALUES('${tenant}','${outbox_event_id}','SYNTHETIC_RACE',repeat('d',64),'2026-11-06T00:00:01Z'); COMMIT;"
race_one "outbox_primary_key" "INSERT INTO fm_v14.m00_outbox(tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,schema_version,producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload,delivery_state) VALUES('${tenant}','${outbox_event_id}','2026-11-06T00:00:01Z','${aggregate}',1,'test.concurrent',1,'SYNTHETIC_RACE','test','outbox-race',1,'synthetic-trace',jsonb_build_object('object_ref','outbox-race','aggregate_version',1,'reason_code','TEST'),'PENDING')"

count="$(psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_outbox WHERE tenant_id='${tenant}' AND event_id='${outbox_event_id}'")"
[[ "${count}" == "1" ]] || { echo "outbox winner count=${count}, expected 1" >&2; exit 1; }

psql -X -v ON_ERROR_STOP=1 -qAt -c "BEGIN; SET LOCAL ROLE fm_v14_m00; SELECT set_config('fm_v14.tenant_id','${tenant}',true); INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at) VALUES('${tenant}','${inbox_event_id}','SYNTHETIC_RACE',repeat('e',64),'2026-11-06T00:00:02Z'); COMMIT;"
race_one "inbox_consumer_key" "INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref) VALUES('${tenant}','issue26-concurrency','${inbox_event_id}',repeat('e',64),'synthetic-receipt')"

count="$(psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM fm_v14.m00_inbox WHERE tenant_id='${tenant}' AND consumer='issue26-concurrency' AND event_id='${inbox_event_id}'")"
[[ "${count}" == "1" ]] || { echo "inbox winner count=${count}, expected 1" >&2; exit 1; }

echo "PG16_I26_CONCURRENCY_PASS: event_identity=1, outbox=1, inbox=1; all three duplicate races had one winner"
