"""Verify the exact SQLite bytes in the finished one-file executable."""
import hashlib,json
from pathlib import Path

def verify(exe,expected,out):
    from PyInstaller.archive.readers import CArchiveReader
    archive=CArchiveReader(str(exe))
    candidates=[name for name in archive.toc if name.replace('\\','/').rsplit('/',1)[-1].lower()=='sqlite3.dll']
    if len(candidates)!=1:raise RuntimeError('Expected exactly one packaged sqlite3.dll: '+repr(candidates))
    actual=hashlib.sha256(archive.extract(candidates[0])).hexdigest()
    if actual!=expected:raise RuntimeError('Packaged SQLite fingerprint mismatch.')
    Path(out).write_text(json.dumps({'member':candidates[0],'sha256':actual,'matches_verified_download':True},indent=2),encoding='utf-8')
