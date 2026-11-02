"""No connection is made: validate exact local target checks of prepared runner."""
import unittest
from pack00_pg16_driver import target_url
class LauncherTargetTests(unittest.TestCase):
    def test_exact_disposable_target(self):
        self.assertEqual(target_url('postgresql+psycopg://dev03:synthetic@127.0.0.1:55432/nutrition_dev03').database,'nutrition_dev03')
    def test_other_host(self):
        with self.assertRaises(RuntimeError):target_url('postgresql+psycopg://dev03:synthetic@192.0.2.1:55432/nutrition_dev03')
    def test_other_port(self):
        with self.assertRaises(RuntimeError):target_url('postgresql+psycopg://dev03:synthetic@127.0.0.1:5432/nutrition_dev03')
    def test_other_database(self):
        with self.assertRaises(RuntimeError):target_url('postgresql+psycopg://dev03:synthetic@127.0.0.1:55432/retained_database')
    def test_other_user(self):
        with self.assertRaises(RuntimeError):target_url('postgresql+psycopg://postgres:synthetic@127.0.0.1:55432/nutrition_dev03')
    def test_sqlite_not_pg(self):
        with self.assertRaises(RuntimeError):target_url('sqlite:///synthetic.db')
if __name__=='__main__':unittest.main(verbosity=2)
