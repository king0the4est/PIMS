"""Pin an official SQLite DLL; work only on a disposable copy of CPython."""
import hashlib, io, json, os, shutil, subprocess, sys, urllib.request, zipfile
from pathlib import Path

VERSION='3.55.0'
SOURCE_ID='2026-12-07 14:18:39 c63252be05c68d554991a6c822b67595ea358916c16f2c27d1c611000e56a985'
URL='https://www.sqlite.org/2026/sqlite-dll-win-x64-3550000.zip'
ARCHIVE_SHA3='5f7a30b2c16df8173222e9f2d32713ee894c0b8bc71e378d5880043ed3820a14'
OLD_DLL_SHA256='8618db93b03ae282c1bdee7f28873b5a47e36b8a2ab6ce5b29db1e77b6d2a268'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def obtain(kit):
    # Optional manually downloaded official archive in the kit. Do not accept any other hash.
    local=kit/'sqlite-dll-win-x64-3550000.zip'
    if local.is_file(): data=local.read_bytes()
    else:
        with urllib.request.urlopen(URL,timeout=45) as response:
            data=response.read(8*1024*1024+1)
    if len(data)>8*1024*1024 or hashlib.sha3_256(data).hexdigest()!=ARCHIVE_SHA3:
        raise RuntimeError('Official SQLite archive SHA3-256 mismatch. Stopping without applying anything.')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members=[i for i in z.infolist() if not i.is_dir() and i.filename.replace('\\','/').split('/')[-1].lower()=='sqlite3.dll']
        if len(members)!=1 or members[0].file_size>16*1024*1024:
            raise RuntimeError('Unexpected contents in verified SQLite archive.')
        dll=z.read(members[0])
    if dll[:2]!=b'MZ': raise RuntimeError('SQLite download is not a Windows DLL.')
    return dll

def clone(kit,work,out):
    base=Path(sys.base_prefix).resolve()
    original=base/'DLLs'/'sqlite3.dll'
    if not original.is_file() or sha(original)!=OLD_DLL_SHA256:
        raise RuntimeError('Installed CPython SQLite differs from verified B4 baseline. No system files were changed.')
    dll=obtain(kit)
    private=work/'python'; private.mkdir()
    # Copy only runtime directories and root runtime files, not any user projects or installed site-packages.
    for d in ('Lib','DLLs','tcl'):
        if not (base/d).is_dir(): raise RuntimeError('Incomplete standard CPython installation: '+d)
        shutil.copytree(base/d,private/d,ignore=shutil.ignore_patterns('site-packages','__pycache__','*.pyc','*.pyo'))
    (private/'Lib'/'site-packages').mkdir(exist_ok=True)
    for p in base.iterdir():
        if p.is_file() and (p.name.lower() in ('python.exe','pythonw.exe','license.txt','license') or p.suffix.lower()=='.dll'):
            shutil.copy2(p,private/p.name)
    replacement=private/'DLLs'/'sqlite3.dll'
    replacement.write_bytes(dll)
    # Do not patch the installed interpreter. Check original still matches B4.
    if sha(original)!=OLD_DLL_SHA256: raise RuntimeError('Original SQLite DLL changed unexpectedly.')
    evidence={'url':URL,'archive_sha3_256':ARCHIVE_SHA3,'sqlite_version':VERSION,'source_id':SOURCE_ID,'b4_dll_sha256':OLD_DLL_SHA256,'new_dll_sha256':sha(replacement),'original_dll_unchanged':True}
    (out/'SQLite_Provenance.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    return private/'python.exe',replacement,evidence

# The child process reports its actual loaded Windows DLL, not merely an on-disk filename.
PROBE=r'''
import ctypes,hashlib,json,sqlite3,sys
from ctypes import wintypes
from pathlib import Path
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.GetModuleHandleW.argtypes=[wintypes.LPCWSTR];kernel.GetModuleHandleW.restype=wintypes.HMODULE
kernel.GetModuleFileNameW.argtypes=[wintypes.HMODULE,wintypes.LPWSTR,wintypes.DWORD];kernel.GetModuleFileNameW.restype=wintypes.DWORD
handle=kernel.GetModuleHandleW('sqlite3.dll')
if not handle:raise RuntimeError('SQLite DLL is not loaded')
buf=ctypes.create_unicode_buffer(32768)
if not kernel.GetModuleFileNameW(handle,buf,len(buf)):raise ctypes.WinError(ctypes.get_last_error())
loaded=Path(buf.value).resolve()
with sqlite3.connect(':memory:') as db:
 db.execute('CREATE TABLE t(id INTEGER PRIMARY KEY, payload TEXT)')
 db.execute('INSERT INTO t(payload) VALUES (?)',('PIMS SQLite compatibility',))
 assert db.execute('SELECT payload FROM t').fetchone()==('PIMS SQLite compatibility',)
 assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
 source=db.execute('SELECT sqlite_source_id()').fetchone()[0]
 opts=[r[0] for r in db.execute('PRAGMA compile_options')]
print(json.dumps({'version':sqlite3.sqlite_version,'source_id':source,'compile_options':opts,'loaded_dll':str(loaded),'dll_sha256':hashlib.sha256(loaded.read_bytes()).hexdigest(),'base_prefix':sys.base_prefix}))
'''
def probe(py,dll,env,dest):
    proc=subprocess.run([str(py),'-I','-c',PROBE],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
    dest.write_bytes(proc.stdout)
    if proc.returncode:raise RuntimeError('Private SQLite compatibility probe failed. See '+str(dest))
    report=json.loads(proc.stdout)
    if (report['version']!=VERSION or report['source_id']!=SOURCE_ID or report['dll_sha256']!=sha(dll) or Path(report['loaded_dll']).resolve()!=dll.resolve()):
        raise RuntimeError('Incorrect SQLite DLL loaded; see '+str(dest))
    return report
