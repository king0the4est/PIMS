import copy, hashlib, json, sqlite3, tempfile, unittest, zipfile, io
from pathlib import Path
import core, direct_sync

class Phone:
    def __init__(self,snapshot,pending=None,fail=None):
        self.records=copy.deepcopy(snapshot['records']);self.inventory_id=snapshot['inventory_id'];self.pending=pending or {};self.files={};self.fail=fail;self.photos={}
    def write(self,name,data):
        self.files[name]=data
        if name=='request.json':
            req=json.loads(data);t=req['token'];self.token=t
            self.files[t+'.changes.json']=json.dumps({'token':t,'package':{'schema':2,'type':'pims-changes','inventory_id':self.inventory_id,'changes':self.pending}}).encode()
        if name.endswith('.apply.json'):
            t=self.token;bundle=self.files[t+'.bundle.zip'];assert hashlib.sha256(bundle).hexdigest()==json.loads(data)['sha256']
            if self.fail=='before_ack':return
            with zipfile.ZipFile(io.BytesIO(bundle)) as z:
                s=json.loads(z.read('snapshot.json'));assert s['inventory_id']==self.inventory_id
                for k,v in self.pending.items():assert s['records'][k]['data']==v['data']
                self.records=s['records'];self.photos={n:z.read(n) for n in z.namelist() if n.startswith('photos/')}
            self.pending={};self.files[t+'.ack.json']=json.dumps({'token':t,'status':'ok','records':len(self.records),'pending':0}).encode()
    def wait_json(self,name,timeout):
        if name not in self.files:raise direct_sync.SyncError('Simulated disconnect')
        return json.loads(self.files[name])
    def remove(self,*names):
        for n in names:self.files.pop(n,None)

class Direct(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.store=core.Store(self.root/'data');self.store.save(core.blank()|{"id":"part-a","name":"Test component A"},0);self.store.save(core.blank()|{"id":"part-b","name":"Test component B"},0);self.before=self.store.snapshot()
        self.photos=self.root/'data'/'photos';self.photos.mkdir();(self.photos/'part-a.png').write_bytes(b'approved photograph')
    def tearDown(self):self.store.db.close();self.tmp.cleanup()
    def edit(self,notes='Phone edit'):
        r=copy.deepcopy(self.before['records']['part-a']['data']);r['notes']=notes;return {'part-a':{'base':1,'data':r}}
    def test_roundtrip(self):
        phone=Phone(self.before,self.edit());pc=self.store.records()['part-b']['data'];pc['notes']='PC edit';self.store.save(pc,1)
        result=direct_sync.sync(self.root,transport=phone);self.assertEqual(result,(1,0,2,1));self.assertEqual(phone.records,self.store.records());self.assertFalse(phone.pending);self.assertEqual(phone.photos['photos/part-a.png'],b'approved photograph');self.assertTrue(list((self.root/'data'/'backups').glob('*.sqlite3')))
    def test_conflict_is_atomic(self):
        r=self.store.records()['part-a']['data'];r['notes']='PC edit';self.store.save(r,1);before=self.store.records();phone=Phone(self.before,self.edit());
        with self.assertRaisesRegex(direct_sync.SyncError,'Both devices changed'):direct_sync.sync(self.root,transport=phone)
        self.assertEqual(before,self.store.records());self.assertTrue(phone.pending)
    def test_disconnect_and_retry(self):
        phone=Phone(self.before,self.edit(),fail='before_ack')
        with self.assertRaisesRegex(direct_sync.SyncError,'did not confirm'):direct_sync.sync(self.root,transport=phone)
        self.assertTrue(phone.pending);self.assertEqual(self.store.records()['part-a']['rev'],2)
        phone.fail=None;self.assertEqual(direct_sync.sync(self.root,transport=phone),(0,1,2,1));self.assertEqual(self.store.records()['part-a']['rev'],2);self.assertFalse(phone.pending)
    def test_wrong_inventory(self):
        phone=Phone(self.before,self.edit());phone.inventory_id='other';before=self.store.records()
        with self.assertRaises(ValueError):direct_sync.sync(self.root,transport=phone)
        self.assertEqual(self.store.records(),before)
    def test_no_edits(self):
        phone=Phone(self.before);self.assertEqual(direct_sync.sync(self.root,transport=phone),(0,0,2,1));self.assertEqual(phone.records,self.store.records())
    def test_missing_db(self):
        missing=self.root/'absent';phone=Phone(self.before)
        with self.assertRaises(direct_sync.SyncError):direct_sync.sync(missing,transport=phone)
        self.assertFalse(missing.exists())
if __name__=='__main__':unittest.main()
