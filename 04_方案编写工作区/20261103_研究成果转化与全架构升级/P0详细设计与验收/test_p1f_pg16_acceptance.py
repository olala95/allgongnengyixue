"""Synthetic-only PG16 reference checks for P1-F tenant/subject/epoch boundaries.

These tests do NOT implement or approve AUTH03/AUTH04, M02 ReadPorts, or the
official P1-F M17 scenarios. They verify a disposable reference policy model.
"""
import os
import unittest

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.errors import InsufficientPrivilege


DB = os.environ["DATABASE_URL"]
PASSWORDS = {
    "p1f_synth_a": "p1f-synthetic-a",
    "p1f_synth_b": "p1f-synthetic-b",
    "p1f_synth_stale": "p1f-synthetic-stale",
    "p1f_synth_unmapped": "p1f-synthetic-unmapped",
}


def connect_as(role: str):
    info = conninfo_to_dict(DB)
    info.update(user=role, password=PASSWORDS[role])
    return psycopg.connect(**info, autocommit=True)


class P1FSyntheticPg16ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin = psycopg.connect(DB, autocommit=True)

    @classmethod
    def tearDownClass(cls):
        cls.admin.close()

    def test_authorized_subject_reads_only_own_synthetic_facts(self):
        with connect_as("p1f_synth_a") as conn:
            rows = conn.execute(
                "SELECT fact_ref,fact_code FROM fm_release_gate.p1f_personal_fact_fixture ORDER BY fact_ref"
            ).fetchall()
            self.assertEqual(rows, [("fact-a-1", "FERRITIN"), ("fact-a-2", "HS_CRP")])

        with connect_as("p1f_synth_b") as conn:
            rows = conn.execute(
                "SELECT fact_ref,fact_code FROM fm_release_gate.p1f_personal_fact_fixture ORDER BY fact_ref"
            ).fetchall()
            self.assertEqual(rows, [("fact-b-1", "FERRITIN")])

    def test_cross_subject_and_cross_tenant_queries_return_zero_rows(self):
        with connect_as("p1f_synth_a") as conn:
            cross_subject = conn.execute(
                "SELECT count(*) FROM fm_release_gate.p1f_personal_fact_fixture WHERE subject_ref='subject-b'"
            ).fetchone()[0]
            cross_tenant = conn.execute(
                "SELECT count(*) FROM fm_release_gate.p1f_personal_fact_fixture WHERE tenant_ref='tenant-b'"
            ).fetchone()[0]
            self.assertEqual(cross_subject, 0)
            self.assertEqual(cross_tenant, 0)

    def test_unmapped_and_stale_epoch_principals_fail_closed(self):
        for role in ("p1f_synth_unmapped", "p1f_synth_stale"):
            with self.subTest(role=role), connect_as(role) as conn:
                count = conn.execute(
                    "SELECT count(*) FROM fm_release_gate.p1f_personal_fact_fixture"
                ).fetchone()[0]
                self.assertEqual(count, 0)

    def test_epoch_barrier_revocation_blocks_next_read_and_last_sink_check(self):
        with connect_as("p1f_synth_a") as conn:
            before = conn.execute(
                "SELECT count(*) FROM fm_release_gate.p1f_personal_fact_fixture"
            ).fetchone()[0]
            self.assertEqual(before, 2)

        try:
            self.admin.execute(
                """UPDATE fm_release_gate.p1f_epoch_barrier
                   SET current_epoch=8
                   WHERE tenant_ref='tenant-a' AND subject_ref='subject-a'"""
            )
            with connect_as("p1f_synth_a") as conn:
                after = conn.execute(
                    "SELECT count(*) FROM fm_release_gate.p1f_personal_fact_fixture"
                ).fetchone()[0]
                last_sink_allowed = conn.execute(
                    "SELECT fm_release_gate.p1f_context_allows('tenant-a','subject-a')"
                ).fetchone()[0]
                self.assertEqual(after, 0)
                self.assertIs(last_sink_allowed, False)
        finally:
            self.admin.execute(
                """UPDATE fm_release_gate.p1f_epoch_barrier
                   SET current_epoch=7
                   WHERE tenant_ref='tenant-a' AND subject_ref='subject-a'"""
            )

    def test_synthetic_read_port_role_cannot_write_or_read_principal_map(self):
        with connect_as("p1f_synth_a") as conn:
            with self.assertRaises(InsufficientPrivilege):
                conn.execute(
                    """INSERT INTO fm_release_gate.p1f_personal_fact_fixture
                       (tenant_ref,subject_ref,fact_ref,fact_code,value_numeric,unit,source_ref,source_span)
                       VALUES ('tenant-a','subject-a','forged','FERRITIN',1,'ng/mL','forged','{}'::jsonb)"""
                )
            with self.assertRaises(InsufficientPrivilege):
                conn.execute("SELECT * FROM fm_release_gate.p1f_principal_map")

    def test_principal_context_is_bound_to_database_session_user(self):
        with connect_as("p1f_synth_a") as conn:
            session_user = conn.execute("SELECT session_user").fetchone()[0]
            allowed_own = conn.execute(
                "SELECT fm_release_gate.p1f_context_allows('tenant-a','subject-a')"
            ).fetchone()[0]
            allowed_other = conn.execute(
                "SELECT fm_release_gate.p1f_context_allows('tenant-b','subject-b')"
            ).fetchone()[0]
            self.assertEqual(session_user, "p1f_synth_a")
            self.assertIs(allowed_own, True)
            self.assertIs(allowed_other, False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
