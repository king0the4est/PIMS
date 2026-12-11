import tempfile, unittest, os
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import core,portable_backup as pb,portable_restore as pr

class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.profile=self.root/'profile';self.store=core.Store(self.profile/'data');self.backup=self.root/'test.pimsbackup';self.recovery=self.root/'recovery'
        self.store.customize('Original','Project',['Electronics','Unused']);self.r=core.blank()|{'name':'Servo','allocations':{'Electronics':2},'notes':'old note'};self.store.save(self.r,0)
        for folder,name in [('photos',self.r['id']+'.png'),('branding','logo.png')]:
            d=self.store.folder/folder;d.mkdir(exist_ok=True);Image.new('RGB',(20,20),'green').save(d/name)
        with self.store.db:self.store.db.execute("INSERT INTO meta VALUES ('hud_budget','20')")
        pb.create(self.store,self.backup);self.old_id=self.store.inventory_id
        self.store.customize('Changed','Later',['Electronics','Unused']);self.store.save(self.r|{'notes':'new note'},1)
        (self.store.folder/'branding'/'logo.png').unlink();Image.new('RGB',(20,20),'red').save(self.store.folder/'branding'/'portrait.png')
        private=self.profile/'wifi-private';private.mkdir();(private/'secret.txt').write_text('secret')
    def tearDown(self):self.store.db.close();self.tmp.cleanup()
    def test_full_restore(self):
        s,r,prev=pr.restore(self.store,self.backup,self.recovery)
        self.assertEqual(s['records'],1);self.assertEqual(self.store.settings()['name'],'Original');self.assertEqual(self.store.rows(),[self.r]);self.assertEqual(self.store.categories(),['Electronics','Unused']);self.assertTrue((self.store.folder/'branding'/'logo.png').exists());self.assertFalse((self.store.folder/'branding'/'portrait.png').exists());self.assertTrue((self.store.folder/'photos'/(self.r['id']+'.png')).exists());self.assertEqual(self.store.db.execute("SELECT value FROM meta WHERE key='hud_budget'").fetchone()[0],'20');self.assertEqual(pb.verify(r)['project'],'Changed');self.assertTrue((prev/'branding'/'portrait.png').exists());self.assertEqual((self.profile/'wifi-private'/'secret.txt').read_text(),'secret');self.assertNotEqual(self.store.inventory_id,self.old_id)
        with self.assertRaises(ValueError):self.store.read_changes({'schema':2,'type':'pims-changes','inventory_id':self.old_id,'changes':{}})
    def test_cancel(self):
        self.assertIsNone(pr.restore(self.store,self.backup,self.recovery,lambda s:False));self.assertEqual(self.store.settings()['name'],'Changed');self.assertFalse(self.recovery.exists());self.assertEqual(self.store.inventory_id,self.old_id)
    def test_corrupt(self):
        self.backup.write_bytes(b'bad');self.assertRaises(Exception,pr.restore,self.store,self.backup,self.recovery);self.assertEqual(self.store.settings()['name'],'Changed');self.assertFalse(self.recovery.exists())
    def test_recovery_failure(self):
        with patch.object(pb,'create',side_effect=OSError('disk full')):self.assertRaises(OSError,pr.restore,self.store,self.backup,self.recovery)
        self.assertEqual(self.store.settings()['name'],'Changed')
    def test_swap_failure(self):
        real=os.replace
        def fail(src,dst):
            if Path(src).name.startswith('data.restore-stage-'):raise OSError('simulated rename failure')
            return real(src,dst)
        with patch.object(pr.os,'replace',side_effect=fail):self.assertRaises(OSError,pr.restore,self.store,self.backup,self.recovery)
        self.assertEqual(self.store.settings()['name'],'Changed');self.assertFalse((self.profile/'data.restore-pending').exists());self.assertEqual(len(list(self.recovery.glob('*.pimsbackup'))),1)
    def test_startup_recovery_before_new_data(self):
        self.store.db.close();live=self.profile/'data';pending=self.profile/'data.restore-pending';os.replace(live,pending);self.assertEqual(pr.recover(self.profile),live);self.store.__init__(live);self.assertEqual(self.store.settings()['name'],'Changed')
    def test_startup_recovery_after_new_data(self):
        self.store.db.close();live=self.profile/'data';pending=self.profile/'data.restore-pending';os.replace(live,pending);s=core.Store(live);s.db.close();pr.recover(self.profile);self.store.__init__(live);self.assertEqual(self.store.settings()['name'],'Changed');self.assertEqual(len(list(self.profile.glob('data.restore-rejected-*'))),1)
    def test_instance_lock(self):
        with pr.profile_lock(self.profile):
            with self.assertRaises(RuntimeError):
                with pr.profile_lock(self.profile):pass
        with pr.profile_lock(self.profile):pass
