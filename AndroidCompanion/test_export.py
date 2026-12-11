import tempfile, unittest, sqlite3, json, zipfile, hashlib
from pathlib import Path
from contextlib import closing
from export_phone import export
class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.data=self.root/'data';self.data.mkdir();self.db=self.data/'inventory.sqlite3';self.dest=self.root/'phone.zip'
        self.record={'id':'one','name':'User edited inventory','purchased':3,'received':2,'notes':'My notes'}
        # SQLite connection context managers commit/rollback but do not close.
        # Windows requires the handle to be closed before unlink or cleanup.
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute('CREATE TABLE meta (key TEXT PRIMARY KEY,value TEXT)');c.execute('INSERT INTO meta VALUES (?,?)',('inventory_id','my-inventory'))
            c.execute('CREATE TABLE records (id TEXT PRIMARY KEY,rev INTEGER,payload TEXT)');c.execute('INSERT INTO records VALUES (?,?,?)',('one',7,json.dumps(self.record)))
        # Verify the fixture releases the handle even on platforms that allow
        # unlinking an open database. This fails if explicit closing regresses.
        with self.assertRaises(sqlite3.ProgrammingError):
            c.execute("SELECT 1")
        self.photos=self.data/'photos';self.photos.mkdir();self.brand=self.data/'branding';self.brand.mkdir()
    def tearDown(self):self.tmp.cleanup()
    def test_current_photo_precedence_and_read_only(self):
        (self.photos/'one.png').write_bytes(b'user photo');before=self.db.read_bytes();self.assertEqual(export(self.root,self.dest),(1,1));self.assertEqual(self.db.read_bytes(),before)
        with zipfile.ZipFile(self.dest) as z:
            self.assertEqual(z.read('photos/one.png'),b'user photo');s=json.loads(z.read('snapshot.json'));self.assertEqual(s['inventory_id'],'my-inventory');self.assertEqual(s['records']['one'],{'rev':7,'data':self.record})
    def test_branding(self):
        (self.brand/'logo.png').write_bytes(b'custom logo');self.assertEqual(export(self.root,self.dest),(1,0));
        with zipfile.ZipFile(self.dest) as z:self.assertEqual(z.read('branding/logo.png'),b'custom logo');self.assertEqual(json.loads(z.read('snapshot.json'))['customization']['categories'],['General'])
    def test_missing_database_no_new_database(self):
        self.db.unlink();self.assertRaises(FileNotFoundError,export,self.root,self.dest);self.assertFalse(self.db.exists());self.assertFalse(self.dest.exists())
    def test_failed_export_keeps_prior_bundle(self):
        self.dest.write_bytes(b'old');(self.photos/'one.png').write_bytes(b'x'*15_000_001);self.assertRaises(ValueError,export,self.root,self.dest);self.assertEqual(self.dest.read_bytes(),b'old')
if __name__=='__main__':unittest.main()
