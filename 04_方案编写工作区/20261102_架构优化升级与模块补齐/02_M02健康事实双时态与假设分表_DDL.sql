-- psql entry point, not a second DDL authority.
-- NEW fm_v14_synthetic_* DB only. No production connection is authorized.
\set ON_ERROR_STOP on
SET fm_v14.synthetic_ddl = 'on';
\ir ../../00_权威合同_SingleSource/core_contracts.sql
