"""Trusted synthetic test Port candidate, not an approved production Owner Port.

Verified tenant/actor context is supplied by the isolated test operator. It is
never accepted from an LLM query DTO. GUCs mark a transaction, not an identity.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import re
from uuid import UUID
from psycopg.pq import TransactionStatus


@dataclass(frozen=True)
class SyntheticOperatorContext:
    tenant_id: UUID
    actor_ref: str

    def __post_init__(self):
        if not isinstance(self.tenant_id,UUID) or not self.actor_ref or len(self.actor_ref)>128 or any(c.isspace() for c in self.actor_ref):
            raise ValueError('verified operator tenant and actor are required')


@contextmanager
def synthetic_graph_transaction(connection,*,verified_context:SyntheticOperatorContext,timeout_ms=1500):
    if not connection.autocommit or connection.info.transaction_status!=TransactionStatus.IDLE:
        raise ValueError('lease a clean autocommit connection before opening the read-only transaction')
    if not isinstance(verified_context,SyntheticOperatorContext) or type(timeout_ms) is not int or not 1<=timeout_ms<=1500:
        raise ValueError('invalid synthetic test context or timeout')
    database,current,session,elevated,member=connection.execute("""
      SELECT current_database(),current_user,session_user,
        rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb,
        pg_has_role(current_user,'fm_v14_m04','member') OR pg_has_role(current_user,'fm_v14_m16','member')
      FROM pg_roles WHERE rolname=current_user
    """).fetchone()
    if not re.fullmatch(r'fm_v14_synthetic_[a-z0-9_]+',database) or current!=session or elevated or not member:
        raise PermissionError('restricted synthetic service identity and database required')
    # RESET runs outside the transaction so an exception cannot roll it back.
    connection.execute('RESET ALL')
    connection.execute('RESET ROLE')
    try:
        with connection.transaction():
            connection.execute('SET TRANSACTION READ ONLY')
            connection.execute("SELECT set_config('fm_v14.tenant_id',%s,true),set_config('fm_v14.actor_ref',%s,true)",
                               (str(verified_context.tenant_id),verified_context.actor_ref))
            connection.execute("SELECT set_config('fm_v14.synthetic_path_query','on',true),set_config('fm_v14.synthetic_transaction',pg_current_xact_id()::text,true)")
            connection.execute("SELECT set_config('statement_timeout',%s,true)",(str(timeout_ms),))
            yield connection
    finally:
        # psycopg's transaction context commits/rolls back before this cleanup.
        if not connection.closed:
            connection.rollback()
            connection.execute('RESET ALL')
            connection.execute('RESET ROLE')
