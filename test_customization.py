import tempfile,unittest,zipfile,json
from pathlib import Path
from PIL import Image
import core,customization
from AndroidCompanion.export_phone import export
class CustomizationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.s=core.Store(self.root/'data')
 def tearDown(self):self.s.db.close();self.tmp.cleanup()
 def test_empty_and_isolation(self):
  self.assertEqual(self.s.rows(),[]);self.assertEqual(self.s.categories(),['General']);other=core.Store(self.root/'other');self.assertNotEqual(other.inventory_id,self.s.inventory_id);other.db.close()
 def test_category_rename_and_remove(self):
  self.s.customize('Maker','Workshop',['General','Electronics']);r=core.blank()|{'name':'Test part','allocations':{'General':2,'Electronics':3}};self.s.save(r,0)
  self.s.customize('Maker','Workshop',['Assembly','Electronics'],('General','Assembly'));record=self.s.records()[r['id']];self.assertEqual(record['rev'],2);self.assertEqual(record['data']['allocations'],{'Assembly':2,'Electronics':3})
  before=self.s.records();self.assertRaises(ValueError,self.s.customize,'Maker','Workshop',['Electronics']);self.assertEqual(before,self.s.records());self.assertEqual(self.s.categories(),['Assembly','Electronics'])
 def test_invalid_categories(self):
  for cats in ([],['A','a'],['All divisions'],['x=y'],['a\nb']):self.assertRaises(ValueError,self.s.customize,'Project','',cats)
 def test_brand_export(self):
  self.s.customize('Custom project','Test tagline',['Unused category']);im=self.root/'sample.jpg';Image.new('RGB',(300,120),'blue').save(im);customization.save_art(self.s.folder,'logo',im)
  out=self.root/'phone.zip';self.assertEqual(export(self.root,out),(0,0));
  with zipfile.ZipFile(out) as z:
   snap=json.loads(z.read('snapshot.json'));self.assertEqual(snap['customization']['name'],'Custom project');self.assertEqual(snap['customization']['categories'],['Unused category']);self.assertEqual(snap['type'],'pims-snapshot');self.assertIn('branding/logo.png',z.namelist())
 def test_private_format_rejected(self):
  with self.assertRaises(ValueError):self.s.read_changes({'schema':2,'type':'other-changes','inventory_id':self.s.inventory_id,'changes':{}})
