import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'desktop'))
from database import Database

class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT/'tests')
        self.db = Database(Path(self.temp.name)/'test.db')
    def tearDown(self):
        self.db.close(); self.temp.cleanup()
    def test_schema(self):
        names = {r[0] for r in self.db.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertEqual(names, {'users','clients','masters','services','orders','order_services'})
        self.assertEqual(self.db.conn.execute('PRAGMA foreign_keys').fetchone()[0],1)
        self.assertEqual(self.db.conn.execute('PRAGMA integrity_check').fetchone()[0],'ok')
    def test_authentication(self):
        self.assertEqual(self.db.authenticate('admin','Repair2026!')['role'],'admin')
        self.assertIsNone(self.db.authenticate('admin','wrong'))
        self.assertIsNone(self.db.authenticate("' OR 1=1 --",'Repair2026!'))
    def test_registration(self):
        uid=self.db.register('tester','Password123')
        self.assertEqual(self.db.authenticate('tester','Password123')['role'],'employee')
        with self.assertRaises(sqlite3.IntegrityError): self.db.register('tester','Password123')
        self.db.delete_user(uid,1)
        self.assertIsNone(self.db.authenticate('tester','Password123'))
        with self.assertRaises(ValueError): self.db.delete_user(1,1)
    def test_catalog_crud(self):
        i=self.db.save_catalog('clients',None,dict(full_name='Тест',phone='79000001234',email='test@example.com'))
        self.assertEqual(self.db.catalog('clients','Тест')[0]['client_id'],i)
        self.db.save_catalog('clients',i,dict(full_name='Тест 2',phone='79000001235',email=''))
        self.assertEqual(self.db.catalog_item('clients',i)['full_name'],'Тест 2')
        self.db.delete_catalog('clients',i)
        self.assertIsNone(self.db.catalog_item('clients',i))
    def test_validation(self):
        with self.assertRaises(ValueError): self.db.save_catalog('clients',None,dict(full_name='',phone='123',email=''))
        with self.assertRaises(ValueError): self.db.save_catalog('services',None,dict(name='X',description='',price='-5'))
        with self.assertRaises(ValueError): self.db.save_order(None,1,1,'X','Y','2026-12-22','2026-12-21','Принят',[(1,1)])
    def test_fk(self):
        with self.assertRaises(sqlite3.IntegrityError): self.db.delete_catalog('clients',1)
        with self.assertRaises(sqlite3.IntegrityError): self.db.delete_catalog('services',1)
    def test_order_and_price_snapshot(self):
        i=self.db.save_order(None,1,1,'X','Y','2026-12-22',None,'Принят',[(1,2),(2,1)])
        self.assertEqual(self.db.orders('X')[0]['total'],2500)
        self.db.save_catalog('services',1,dict(name='Диагностика',description='',price=800))
        self.db.save_order(i,1,1,'X','Y','2026-12-22',None,'В ремонте',[(1,2),(2,1)])
        self.assertEqual(self.db.orders('X')[0]['total'],2500)
        self.db.set_status(i,'Выдан')
        self.assertEqual(self.db.order(i)[0]['status'],'Выдан')
        self.assertEqual(self.db.statistics()['completed_sum'],2500)
        path=self.db.receipt(i,Path(self.temp.name))
        self.assertIn('Итого: 2500 руб.',path.read_text(encoding='utf-8'))
        self.db.delete_order(i)
        self.assertEqual(self.db.conn.execute('SELECT COUNT(*) FROM order_services WHERE order_id=?',(i,)).fetchone()[0],0)
    def test_transaction_rollback(self):
        count=len(self.db.orders())
        with self.assertRaises(ValueError): self.db.save_order(None,1,None,'X','Y','2026-12-22',None,'Принят',[(999,1)])
        self.assertEqual(len(self.db.orders()),count)
        with self.assertRaises(ValueError): self.db.save_order(None,1,None,'X','Y','2026-12-22',None,'Принят',[(1,1),(1,2)])
    def test_statistics(self):
        s=self.db.statistics()
        self.assertEqual((s['all_orders'],s['done'],s['minimum'],s['maximum'],s['average']),(3,1,500,3500,2000))
    def test_persistence(self):
        path=self.db.path
        self.db.set_status(1,'Готов')
        self.db.close();self.db=Database(path)
        self.assertEqual(self.db.order(1)[0]['status'],'Готов')

if __name__=='__main__':unittest.main(verbosity=2)
