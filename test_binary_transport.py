import hashlib, re, unittest
from pathlib import Path
from direct_sync import USB, SyncError

class FakeUSB(USB):
    def __init__(self, corrupt=False):
        self.corrupt=corrupt; self.calls=[]; self.staged=None; self.private=None
    def run(self,*args,**kw):
        self.calls.append((args,kw))
        assert args[0]=='push'
        self.staged=Path(args[1]).read_bytes()
        return b''
    def shell(self,command,**kw):
        self.calls.append((command,kw))
        if command.startswith('cat /data/local/tmp/'):
            assert 'data' not in kw
            self.private=self.staged[:-1] if self.corrupt else self.staged
        if 'sha256sum' in command:
            return (hashlib.sha256(self.private).hexdigest()+'  bundle.tmp\n').encode()
        return b''

class BinaryTransport(unittest.TestCase):
    def test_binary_bundle(self):
        data=bytes(range(256))*32768
        u=FakeUSB();u.write('test.bundle.zip',data)
        self.assertEqual(u.private,data)
        commands=[x for x,k in u.calls if isinstance(x,str)]
        self.assertTrue(any(' mv files/direct-sync/test.bundle.zip.tmp ' in x for x in commands))
        self.assertTrue(any('rmdir /data/local/tmp/pims-' in x for x in commands))
    def test_corrupt_bundle_not_published(self):
        u=FakeUSB(True)
        with self.assertRaisesRegex(SyncError,'verification failed'):u.write('test.bundle.zip',b'\x00\xff\r\n')
        commands=[x for x,k in u.calls if isinstance(x,str)]
        self.assertFalse(any(' mv ' in x for x in commands))
        self.assertTrue(any('rm -f files/direct-sync/test.bundle.zip.tmp' in x for x in commands))
        self.assertTrue(any('rmdir /data/local/tmp/pims-' in x for x in commands))
    def test_small_messages_unchanged(self):
        u=FakeUSB();u.write('request.json',b'{"a":1}')
        self.assertEqual(u.calls[0][1]['data'],b'{"a":1}')
    def test_invalid_path(self):
        u=FakeUSB()
        with self.assertRaises(ValueError):u.write('../test.bundle.zip',b'x')
        self.assertFalse(u.calls)
if __name__=='__main__':unittest.main()
