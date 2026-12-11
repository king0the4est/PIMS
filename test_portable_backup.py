import hashlib,json,sqlite3,tempfile,unittest,zipfile
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from PIL import Image
import core,customization,portable_backup as pb

class PortableBackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.store=core.Store(self.root/'profile'/'data');self.out=self.root/'test.pimsbackup'
    def tearDown(self):
        self.store.db.close();self.tmp.cleanup()
    def populate(self):
        self.store.customize('Test project','Demo',['Electronics','Mechanical','Unused'])
        self.r=core.blank()|{'name':'Servo','allocations':{'Electronics':2,'Mechanical':3},'archived':True,'notes':'test note'}
        self.store.save(self.r,0)
        with self.store.db:self.store.db.execute("INSERT INTO meta VALUES ('hud_budget','75')")
        photo=self.store.folder/'photos';photo.mkdir();Image.new('RGB',(25,25),'green').save(photo/(self.r['id']+'.png'))
        image=self.root/'art.png';Image.new('RGB',(100,100),'blue').save(image)
        for role in customization.ROLES:customization.save_art(self.store.folder,role,image)
        private=self.store.folder.parent/'wifi-private';private.mkdir();(private/'secret.txt').write_text('never include me');(private/'key.pem').write_text('private key')
        (self.store.folder.parent/'wifi-ip.txt').write_text('local address')
    def rewrite(self,fn):
        with zipfile.ZipFile(self.out) as z:files={n:z.read(n) for n in z.namelist()}
        fn(files)
        with zipfile.ZipFile(self.out,'w') as z:
            for n,b in files.items():z.writestr(n,b)
    def test_empty(self):
        self.assertEqual(pb.create(self.store,self.out),pb.verify(self.out));self.assertEqual(pb.verify(self.out)['records'],0)
    def test_full_contents_and_privacy(self):
        self.populate();before=self.store.path.read_bytes();r=pb.create(self.store,self.out)
        self.assertEqual((r['records'],r['categories'],r['photos'],r['branding']),(1,3,1,4));self.assertEqual(r,pb.verify(self.out));self.assertEqual(before,self.store.path.read_bytes())
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(set(z.namelist()),{pb.DB,pb.META,'photos/'+self.r['id']+'.png'}|pb.BRANDING)
            db=self.root/'copy.db';db.write_bytes(z.read(pb.DB))
            with closing(sqlite3.connect(db)) as c:
                self.assertEqual(json.loads(c.execute('SELECT payload FROM records').fetchone()[0]),self.r)
                self.assertEqual(c.execute("SELECT value FROM meta WHERE key='hud_budget'").fetchone()[0],'75')
    def test_missing_member(self):
        self.populate();pb.create(self.store,self.out);self.rewrite(lambda f:f.pop('branding/logo.png'));self.assertRaises(ValueError,pb.verify,self.out)
    def test_tampered_member(self):
        self.populate();pb.create(self.store,self.out);self.rewrite(lambda f:f.update({'branding/logo.png':b'bad'}));self.assertRaises(ValueError,pb.verify,self.out)
    def test_path_traversal(self):
        pb.create(self.store,self.out);self.rewrite(lambda f:f.update({'../secret':b'bad'}));self.assertRaises(ValueError,pb.verify,self.out)
    def test_duplicate_member(self):
        pb.create(self.store,self.out)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with zipfile.ZipFile(self.out,'a') as z:z.writestr(pb.DB,b'bad')
        self.assertRaises(ValueError,pb.verify,self.out)
    def test_invalid_database_even_if_rehashed(self):
        pb.create(self.store,self.out)
        def mutate(f):
            # Valid ZIP and matching SHA-256, but not a PIMS database.
            f[pb.DB]=b'bad database';m=json.loads(f[pb.META]);m['files'][pb.DB]={'size':len(f[pb.DB]),'sha256':hashlib.sha256(f[pb.DB]).hexdigest()};f[pb.META]=json.dumps(m).encode()
        self.rewrite(mutate);self.assertRaises(sqlite3.DatabaseError,pb.verify,self.out)
    def test_failed_creation_preserves_existing(self):
        self.populate();pb.create(self.store,self.out);old=self.out.read_bytes();(self.store.folder/'branding'/'logo.png').write_bytes(b'bad image')
        with self.assertRaises(Exception):pb.create(self.store,self.out)
        self.assertEqual(old,self.out.read_bytes());self.assertFalse(list(self.root.glob('.pims-backup-*')))
    def test_live_folder_rejected(self):
        self.assertRaises(ValueError,pb.create,self.store,self.store.folder/'bad.pimsbackup')
    def test_unknown_metadata_rejected(self):
        with self.store.db:self.store.db.execute("INSERT INTO meta VALUES ('unknown_secret','secret')")
        self.assertRaises(ValueError,pb.create,self.store,self.out);self.assertFalse(self.out.exists())
    def test_bad_zip(self):
        self.out.write_bytes(b'not zip');self.assertRaises(zipfile.BadZipFile,pb.verify,self.out)
    def test_size_limit(self):
        self.populate()
        with patch.object(pb,'MAX_IMAGE',10):self.assertRaises(ValueError,pb.create,self.store,self.out)
        self.assertFalse(self.out.exists())

    def test_unsupported_compression_rejected_before_read(self):
        pb.create(self.store,self.out)
        with zipfile.ZipFile(self.out) as z:files={n:z.read(n) for n in z.namelist()}
        for method in (zipfile.ZIP_BZIP2,zipfile.ZIP_LZMA):
            with self.subTest(method=method):
                with zipfile.ZipFile(self.out,'w',compression=method) as z:
                    for n,b in files.items():z.writestr(n,b)
                with patch.object(zipfile.ZipFile,'open',side_effect=AssertionError('Must reject before reading')):
                    with self.assertRaisesRegex(ValueError,'Unsupported backup compression method'):
                        pb.verify(self.out)
    def test_stored_backups_still_supported(self):
        pb.create(self.store,self.out);self.rewrite(lambda f:None)
        self.assertEqual(pb.verify(self.out)['records'],0)
