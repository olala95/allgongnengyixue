CREATE TABLE m00_outbox (
 tenant_id uuid NOT NULL, event_id uuid NOT NULL, occurred_at timestamptz NOT NULL,
 aggregate_ref uuid NOT NULL, aggregate_version bigint NOT NULL CHECK(aggregate_version>0),
 event_type text NOT NULL CHECK(event_type~'^[a-z][a-z0-9_.-]+$'),
 schema_version integer NOT NULL CHECK(schema_version>0),
 producer text NOT NULL, aggregate_type text NOT NULL, aggregate_id text NOT NULL,
 sequence_no bigint NOT NULL CHECK(sequence_no>0), trace_id text NOT NULL,
 correlation_id text, causation_id text,
 payload jsonb NOT NULL,
 delivery_state text NOT NULL DEFAULT 'PENDING'
  CHECK(delivery_state IN ('PENDING','IN_FLIGHT','DELIVERED','RETRY_WAIT','DEAD_LETTER')),
 PRIMARY KEY(tenant_id,occurred_at,event_id),
 FOREIGN KEY(tenant_id,event_id,occurred_at)
  REFERENCES m00_event_identity(tenant_id,event_id,occurred_at),
 CHECK(jsonb_typeof(payload)='object'),
 CHECK((payload - ARRAY['object_ref','aggregate_version','cancellation_epoch','reason_code','authorization_epoch'])='{}'::jsonb),
 CHECK(NOT jsonb_path_exists(payload,'$.* ? (@.type() == "object" || @.type() == "array")'))
) PARTITION BY RANGE(occurred_at);
