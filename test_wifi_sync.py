import hashlib, http.client, json, ssl, tempfile, threading, time, unittest, zipfile, io
from pathlib import Path
import core, direct_sync, wifi_sync

class Wifi(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.store=core.Store(self.root/'data');self.store.save(core.blank()|{'id':'test','name':'Fictional servo'},0)
        self.transport=wifi_sync.WifiTransport(self.root,"127.0.0.1",0,pairing=True,_test_loopback=True)
        self.device='a'*32
    def tearDown(self):self.transport.close();self.store.db.close();self.tmp.cleanup()
    def request(self,name,body=None,secret=None,device=None,context=None):
        t=self.transport;ctx=context or ssl.create_default_context(cafile=str(t.folder/'cert.pem'));ctx.check_hostname=False
        c=http.client.HTTPSConnection(t.ip,t.port,context=ctx,timeout=5)
        try:
            c.connect();assert hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest()==t.pin
            c.request('GET' if body is None else 'POST','/'+name,body,{'Authorization':'Bearer '+(t.secret if secret is None else secret),'X-PIMS-Device':device or self.device});r=c.getresponse();return r.status,r.read()
        finally:c.close()
    def poll(self,name):
        for _ in range(100):
            code,b=self.request(name)
            if code==200:return b
            if code!=404:raise AssertionError(code)
            time.sleep(.03)
        raise AssertionError('timed out')
    def test_auth_and_path_restrictions(self):
        self.assertEqual(self.request('request.json',secret='bad')[0],403)
        self.assertFalse((self.transport.folder/'device.txt').exists())
        self.assertEqual(self.request('request.json')[0],404)
        self.assertEqual(self.request('request.json',device='b'*32)[0],403)
        self.assertEqual(self.request('../key.pem')[0],404)
        self.assertEqual(self.request('arbitrary.json',b'{}')[0],404)
    def test_sync_requires_existing_pairing(self):
        self.assertFalse(wifi_sync.has_pairing(self.root))
        with self.assertRaisesRegex(direct_sync.SyncError,'No phone is paired'):
            wifi_sync.WifiTransport(self.root,'127.0.0.1',0,_test_loopback=True)
        self.assertEqual(self.request('request.json')[0],404)
        self.assertTrue(wifi_sync.has_pairing(self.root))
        self.transport.close()
        self.transport=wifi_sync.WifiTransport(self.root,'127.0.0.1',0,_test_loopback=True)
        self.assertEqual(self.request('request.json')[0],404)
        self.assertEqual(self.request('request.json',device='b'*32)[0],403)
        (self.transport.folder/'device.txt').unlink()
        self.assertEqual(self.request('request.json')[0],403)
        self.assertFalse((self.transport.folder/'device.txt').exists())
    def test_tls_untrusted_certificate(self):
        with self.assertRaises(ssl.SSLCertVerificationError): self.request('request.json',context=ssl.create_default_context())
    def test_full_https_roundtrip(self):
        initial=self.store.inventory_id;entry=self.store.records()['test'];r=entry['data'];r['notes']='Phone edit over HTTPS';errors=[];result=[]
        def phone():
            try:
                req=json.loads(self.poll('request.json'));token=req['token'];self.assertTrue(req['allow_initial']);self.assertEqual(req['inventory_id'],initial)
                pkg={'schema':2,'type':'pims-changes','inventory_id':initial,'changes':{'test':{'base':entry['rev'],'data':r}}}
                self.assertEqual(self.request(token+'.changes.json',json.dumps({'token':token,'package':pkg}).encode())[0],200)
                apply=json.loads(self.poll(token+'.apply.json'));bundle=self.poll(token+'.bundle.zip');self.assertEqual(hashlib.sha256(bundle).hexdigest(),apply['sha256'])
                with zipfile.ZipFile(io.BytesIO(bundle)) as z:self.assertEqual(json.loads(z.read('snapshot.json'))['records']['test']['data']['notes'],r['notes'])
                self.assertEqual(self.request(token+'.ack.json',json.dumps({'token':token,'status':'ok','pending':0,'records':1}).encode())[0],200)
            except BaseException as e:errors.append(e)
        p=threading.Thread(target=phone,daemon=True);p.start()
        result=direct_sync.sync(self.root,transport=self.transport,allow_initial=True);p.join(10)
        self.assertFalse(errors,errors);self.assertFalse(p.is_alive());self.assertEqual(result,(1,0,1,0));self.assertEqual(self.store.records()['test']['data']['notes'],r['notes'])
    def test_cert_secret_persist(self):
        c,k,p,s,f=wifi_sync.config(self.root);self.assertEqual(p,self.transport.pin);self.assertEqual(s,self.transport.secret)
if __name__=='__main__':unittest.main()
