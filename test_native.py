import unittest,tempfile,json
from pathlib import Path
import core
class Tests(unittest.TestCase):
 def setUp(self):self.temp=tempfile.TemporaryDirectory();self.s=core.Store(self.temp.name);self.assertEqual(len(self.s.rows()),0);self.s.save(core.blank()|{"id":"part-a","name":"Test fastener","purchased":1,"received":1,"kind":"reusable","allocations":{"General":1}},0)
 def tearDown(self):self.s.db.close();self.temp.cleanup()
 def test_seed(self):
  self.assertEqual(len(self.s.rows()),1);self.assertEqual(core.calc(self.s.records()['part-a']['data']),(1,0,1,0));self.assertEqual(sum(len(r['allocations'])>1 for r in self.s.rows()),0)
 def test_shared_and_unknown(self):
  r=core.blank()|{'name':'Bolts','allocations':{'A':10,'B':20},'received':10,'purchased':15,'used':4};self.assertEqual(core.calc(r),(30,5,6,15));r['kind']='reusable';self.assertEqual(core.calc(r),(20,5,6,5));r['allocations']['C']=None;self.assertIsNone(core.calc(r)[3]);r['kind']='consumable';r['allocations']={'A':5};r['purchased']=None;self.assertEqual(core.calc(r)[3],0)
 def test_save_and_backup(self):
  r=self.s.records()['part-a']['data'];r['notes']='PC edit';self.s.save(r,1);self.assertEqual(self.s.records()['part-a']['rev'],2);self.assertEqual(len(list((Path(self.temp.name)/'backups').glob('*.sqlite3'))),2)
  with self.assertRaises(ValueError):self.s.save(r,1)
 def test_merge(self):
  snap=self.s.snapshot();r=snap['records']['part-a']['data'];r['notes']='Phone edit';p={'schema':2,'type':'pims-changes','inventory_id':self.s.inventory_id,'changes':{'part-a':{'base':1,'data':r}}};self.assertEqual(self.s.merge(p,lambda a,b:'cancel'),(1,0,[]));self.assertEqual(self.s.merge(p,lambda a,b:'cancel'),(0,1,[]));r['notes']='another edit';self.assertIsNone(self.s.merge(p,lambda a,b:'cancel'));self.assertEqual(self.s.merge(p,lambda a,b:'pc'),(0,0,['part-a']));self.assertEqual(self.s.merge(p,lambda a,b:'phone'),(1,0,[]));self.assertEqual(self.s.records()['part-a']['rev'],3)
 def test_invalid(self):
  r=core.blank()|{'name':'bad','received':1,'used':2};self.assertRaises(ValueError,core.validate,r);self.assertRaises(ValueError,self.s.merge,{'schema':2},lambda a,b:'phone')
 def test_csv(self):
  p=Path(self.temp.name)/'inventory.csv';self.s.csv(p);self.assertIn('Test fastener',p.read_text(encoding='utf-8-sig'))
if __name__=='__main__':unittest.main()
