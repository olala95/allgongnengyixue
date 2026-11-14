import sys
import unittest
from pathlib import Path

PACKAGE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PACKAGE))
from audit_gdec04_field_crosswalk import expected_type,parse_tables,actual_type
from prepare_gdec04_pg16_candidate import canonical_copy,GUARD


class GDECImportCompatibilityTests(unittest.TestCase):
    def test_union_types_keep_each_declared_branch(self):
        self.assertEqual(expected_type('text/decimal/json'),{'text','numeric','json'})
        self.assertEqual(expected_type('decimal | json'),{'numeric','json'})
        self.assertEqual(expected_type('ActorRef'),{'json'})

    def test_column_constraints_do_not_hide_physical_type(self):
        tables=parse_tables('CREATE TABLE sample(id uuid NOT NULL, quantity numeric(12,2) CHECK(quantity>=0), at timestamptz NOT NULL DEFAULT now());')
        self.assertEqual(tables['sample']['id'],'uuid')
        self.assertEqual(actual_type(tables['sample']['quantity']),'numeric')
        self.assertEqual(actual_type(tables['sample']['at']),'timestamp')

    def test_export_preserves_canonical_source_without_table_replacement(self):
        source=(PACKAGE.parents[2]/'00_权威合同_SingleSource/core_contracts.sql').read_text(encoding='utf-8')
        self.assertEqual(canonical_copy(source),GUARD+source)
        with self.assertRaises(ValueError):
            canonical_copy(source.replace('CREATE TABLE m00_outbox (','CREATE TABLE m00_outbox (\n metric_code text,'))

    def test_export_rejects_missing_strict_array_guard(self):
        source=(PACKAGE.parents[2]/'00_权威合同_SingleSource/core_contracts.sql').read_text(encoding='utf-8')
        with self.assertRaises(ValueError):
            canonical_copy(source.replace('strict $.*','$.*'))


if __name__=='__main__':
    unittest.main()
