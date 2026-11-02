BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> m00_0001

CREATE TABLE m00_outbox_events (
    event_id UUID NOT NULL, 
    event_type VARCHAR(120) NOT NULL, 
    schema_version INTEGER NOT NULL, 
    aggregate_type VARCHAR(80) NOT NULL, 
    aggregate_id VARCHAR(100) NOT NULL, 
    aggregate_version BIGINT NOT NULL, 
    payload JSONB NOT NULL, 
    status VARCHAR(16) NOT NULL, 
    attempt_count INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    published_at TIMESTAMP WITH TIME ZONE, 
    CONSTRAINT pk_m00_outbox_events PRIMARY KEY (event_id), 
    CONSTRAINT ck_m00_outbox_events_schema_version_positive CHECK (schema_version >= 1), 
    CONSTRAINT ck_m00_outbox_events_aggregate_version_nonnegative CHECK (aggregate_version >= 0), 
    CONSTRAINT ck_m00_outbox_events_attempt_count_nonnegative CHECK (attempt_count >= 0), 
    CONSTRAINT ck_m00_outbox_events_status_allowed CHECK (status IN ('PENDING','PUBLISHED','FAILED')), 
    CONSTRAINT uq_m00_outbox_aggregate_event UNIQUE (aggregate_type, aggregate_id, aggregate_version, event_type)
);

CREATE INDEX ix_m00_outbox_pending ON m00_outbox_events (status, created_at);

CREATE TABLE m00_inbox_receipts (
    consumer_name VARCHAR(100) NOT NULL, 
    event_id UUID NOT NULL, 
    processed_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_m00_inbox_receipts PRIMARY KEY (consumer_name, event_id)
);

CREATE TABLE m00_idempotency_records (
    scope VARCHAR(80) NOT NULL, 
    key VARCHAR(120) NOT NULL, 
    request_hash VARCHAR(64) NOT NULL, 
    state VARCHAR(16) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_m00_idempotency_records PRIMARY KEY (scope, key), 
    CONSTRAINT ck_m00_idempotency_records_state_allowed CHECK (state IN ('STARTED','COMPLETED','FAILED'))
);

INSERT INTO alembic_version (version_num) VALUES ('m00_0001') RETURNING alembic_version.version_num;

COMMIT;

