-- CANDIDATE ONLY. DO NOT EXECUTE until M00-DEC-03 / M00-DEC-04 approval.
-- This is a review aid, not a production migration. Exact names/types/constraints
-- must be reconciled with the actual DEV03 ORM and Alembic heads first.

-- Example additive columns only; preserve all existing DEV03 columns.
-- Inspect the actual constraint name first. The original DEV03 model's naming
-- convention commonly yields ck_m00_outbox_events_status_allowed; do not assume
-- this exact name without checking the live disposable PG16 schema.
-- The CLAIMED state requires an approved DEC-03/DEC-04 decision.
ALTER TABLE m00_outbox_events
  DROP CONSTRAINT IF EXISTS ck_m00_outbox_events_status_allowed;
ALTER TABLE m00_outbox_events
  ADD CONSTRAINT ck_m00_outbox_events_status_allowed
  CHECK (status IN ('PENDING','CLAIMED','PUBLISHED','FAILED'));

ALTER TABLE m00_outbox_events
  ADD COLUMN producer varchar(80),
  ADD COLUMN sequence_no bigint,
  ADD COLUMN occurred_at timestamptz,
  ADD COLUMN available_at timestamptz,
  ADD COLUMN claim_owner varchar(100),
  ADD COLUMN claim_token uuid,
  ADD COLUMN claim_until timestamptz,
  ADD COLUMN last_error_code varchar(80),
  ADD COLUMN last_error_at timestamptz,
  ADD COLUMN correlation_id varchar(120),
  ADD COLUMN causation_id varchar(120),
  ADD COLUMN trace_id varchar(120),
  ADD COLUMN replay_count integer NOT NULL DEFAULT 0;

ALTER TABLE m00_outbox_events
  ADD CONSTRAINT ck_m00_outbox_sequence_nonnegative
  CHECK (sequence_no IS NULL OR sequence_no >= 1);
ALTER TABLE m00_outbox_events
  ADD CONSTRAINT ck_m00_outbox_claim_consistency CHECK (
    (status = 'CLAIMED' AND claim_owner IS NOT NULL AND claim_token IS NOT NULL AND claim_until IS NOT NULL)
    OR
    (status <> 'CLAIMED' AND claim_owner IS NULL AND claim_token IS NULL AND claim_until IS NULL)
  );

-- New inbox delivery queue; existing m00_inbox_receipts remains immutable success receipt.
CREATE TABLE m00_inbox_deliveries (
  delivery_id uuid PRIMARY KEY,
  consumer_name varchar(100) NOT NULL,
  event_id uuid NOT NULL REFERENCES m00_outbox_events(event_id) ON DELETE RESTRICT,
  status varchar(16) NOT NULL,
  attempt_count integer NOT NULL DEFAULT 0,
  available_at timestamptz NOT NULL,
  claim_owner varchar(100),
  claim_token uuid,
  claim_until timestamptz,
  last_error_code varchar(80),
  created_at timestamptz NOT NULL DEFAULT now(),
  processed_at timestamptz,
  CONSTRAINT uq_m00_inbox_delivery_consumer_event UNIQUE (consumer_name, event_id),
  CONSTRAINT ck_m00_inbox_delivery_status CHECK (status IN ('PENDING','CLAIMED','PROCESSED','FAILED')),
  CONSTRAINT ck_m00_inbox_delivery_attempts CHECK (attempt_count >= 0),
  CONSTRAINT ck_m00_inbox_delivery_claim CHECK (
    (status = 'CLAIMED' AND claim_owner IS NOT NULL AND claim_token IS NOT NULL AND claim_until IS NOT NULL)
    OR
    (status <> 'CLAIMED' AND claim_owner IS NULL AND claim_token IS NULL AND claim_until IS NULL)
  )
);

CREATE TABLE m00_inbox_cursors (
  consumer_name varchar(100) NOT NULL,
  aggregate_type varchar(80) NOT NULL,
  aggregate_id varchar(100) NOT NULL,
  last_sequence_no bigint NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (consumer_name, aggregate_type, aggregate_id),
  CONSTRAINT ck_m00_inbox_cursor_sequence CHECK (last_sequence_no >= 0)
);

CREATE TABLE m00_dead_letters (
  dead_letter_id uuid PRIMARY KEY,
  source_kind varchar(24) NOT NULL,
  source_id uuid NOT NULL,
  event_id uuid NOT NULL REFERENCES m00_outbox_events(event_id) ON DELETE RESTRICT,
  consumer_name varchar(100),
  reason_code varchar(80) NOT NULL,
  attempt_count integer NOT NULL,
  status varchar(16) NOT NULL,
  assigned_to varchar(120),
  first_failed_at timestamptz NOT NULL,
  last_failed_at timestamptz NOT NULL,
  replay_count integer NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT ck_m00_dead_letter_source CHECK (source_kind IN ('OUTBOX','INBOX_DELIVERY')),
  CONSTRAINT ck_m00_dead_letter_status CHECK (status IN ('OPEN','ASSIGNED','REPLAYED','RESOLVED')),
  CONSTRAINT ck_m00_dead_letter_attempts CHECK (attempt_count >= 0 AND replay_count >= 0)
);

CREATE TABLE m00_dead_letter_actions (
  action_id uuid PRIMARY KEY,
  dead_letter_id uuid NOT NULL REFERENCES m00_dead_letters(dead_letter_id) ON DELETE RESTRICT,
  action varchar(24) NOT NULL,
  actor_ref varchar(120) NOT NULL,
  reason varchar(500) NOT NULL,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  metadata_safe jsonb NOT NULL DEFAULT '{}'::jsonb,
  CONSTRAINT ck_m00_dead_letter_action CHECK (action IN ('ASSIGN','REPLAY','RESOLVE','REJECT_REPLAY'))
);

-- Indexes must be finalized from actual query plans and concurrency tests.
CREATE INDEX ix_m00_outbox_claimable ON m00_outbox_events(status, available_at, created_at);
CREATE INDEX ix_m00_outbox_expired_claim ON m00_outbox_events(status, claim_until);
CREATE INDEX ix_m00_inbox_delivery_claimable ON m00_inbox_deliveries(status, available_at, created_at);
CREATE INDEX ix_m00_inbox_delivery_expired_claim ON m00_inbox_deliveries(status, claim_until);
CREATE INDEX ix_m00_dead_letters_open ON m00_dead_letters(status, created_at);
CREATE UNIQUE INDEX uq_m00_outbox_aggregate_sequence
  ON m00_outbox_events(aggregate_type, aggregate_id, sequence_no)
  WHERE sequence_no IS NOT NULL;
