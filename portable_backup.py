"""PIMS portable backup format v1. Create and verify portable inventory backups."""
import hashlib
import json
import os
import re
import sqlite3
import shutil
import stat
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
import core

EXT = '.pimsbackup'
FORMAT = 'pims-portable-backup'
DB = 'inventory.sqlite3'
META = 'manifest.json'
BRANDING = {'branding/logo.png', 'branding/portrait.png', 'branding/icon.png', 'branding/icon.ico'}
MAX_TOTAL = 2 * 1024**3
MAX_DB = 256 * 1024**2
MAX_IMAGE = 20 * 1024**2
MAX_MANIFEST = 8 * 1024**2
MAX_FILES = 20000
CHUNK = 1024**2


def allowed(name):
    return name == DB or name in BRANDING or re.fullmatch(r'photos/[A-Za-z0-9_-]{1,100}\.(?:png|gif)', name) is not None


def limit(name):
    return MAX_DB if name == DB else MAX_IMAGE


def is_link(p):
    return p.is_symlink() or bool(getattr(p.lstat(), 'st_file_attributes', 0) & 0x400)


def json_unique(data):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('Duplicate JSON key: '+k)
            result[k] = v
        return result
    return json.loads(data, object_pairs_hook=pairs)


def check_db(path):
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA query_only=ON')
        if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
            raise ValueError('SQLite integrity check failed.')
        schema = db.execute("SELECT name,type FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
        if set(schema) != {('records','table'), ('meta','table')}:
            raise ValueError('Unsupported inventory database schema.')
        for table, cols in [('records',['id','rev','payload']),('meta',['key','value'])]:
            if [r[1] for r in db.execute('PRAGMA table_info('+table+')')] != cols:
                raise ValueError('Unsupported inventory table layout.')
        metadata = dict(db.execute('SELECT key,value FROM meta'))
        if set(metadata) - {'inventory_id','customization','hud_budget'}:
            raise ValueError('Unrecognized database settings. Backup stopped rather than including potentially private settings.')
        if not isinstance(metadata.get('inventory_id'), str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',metadata['inventory_id']):
            raise ValueError('Missing or invalid inventory identity.')
        settings = json_unique(metadata['customization']) if 'customization' in metadata else {'name':'My Project','tagline':'Inventory Management System','categories':['General']}
        if not isinstance(settings,dict) or set(settings) != {'name','tagline','categories'} or not isinstance(settings['name'],str) or not settings['name'].strip() or len(settings['name'])>60 or not isinstance(settings['tagline'],str) or len(settings['tagline'])>100:
            raise ValueError('Invalid project settings.')
        cats = settings['categories']
        if not isinstance(cats,list) or not 1<=len(cats)<=200 or any(not isinstance(c,str) or not c.strip() or c!=c.strip() or len(c)>60 or c.casefold()=='all divisions' or any(ch in c for ch in '\n\r=') for c in cats) or len({c.casefold() for c in cats})!=len(cats):
            raise ValueError('Invalid category settings.')
        if 'hud_budget' in metadata and not 0<=float(metadata['hud_budget'])<=1e9:
            raise ValueError('Invalid budget setting.')
        count=0
        for rid,rev,payload in db.execute('SELECT id,rev,payload FROM records'):
            if type(rev) is not int or rev<1 or core.validate(json_unique(payload))['id']!=rid:
                raise ValueError('Invalid inventory record or revision.')
            count+=1
        return {'project':settings['name'],'records':count,'categories':len(cats)}


def check_image(path,name):
    expected={'.png':'PNG','.gif':'GIF','.ico':'ICO'}[Path(name).suffix]
    with Image.open(path, formats=[expected]) as im:
        if im.format!=expected or not (1<=im.width<=5000 and 1<=im.height<=5000):
            raise ValueError('Invalid image: '+name)
        im.verify()
    with Image.open(path, formats=[expected]) as im:
        im.load()


def stream(src,dst,max_bytes):
    h=hashlib.sha256();size=0
    while True:
        b=src.read(CHUNK)
        if not b:break
        size+=len(b)
        if size>max_bytes:raise ValueError('Backup member exceeds size limit.')
        h.update(b);dst.write(b)
    return {'size':size,'sha256':h.hexdigest()}


def asset_paths(folder):
    for kind in ('photos','branding'):
        sub=folder/kind
        if not sub.exists():continue
        if is_link(sub) or not sub.is_dir():raise ValueError('Unsupported linked or invalid asset folder: '+kind)
        for p in sorted(sub.iterdir()):
            name=kind+'/'+p.name
            if not allowed(name):continue
            if is_link(p) or not p.is_file():raise ValueError('Unsupported linked or invalid asset: '+name)
            yield name,p


def verify(path, *, extract_to=None):
    """Validate every byte and database, without extracting to user directories."""
    with tempfile.TemporaryDirectory(prefix='pims-verify-') as tmp, zipfile.ZipFile(path,'r') as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        if not 2<=len(infos)<=MAX_FILES or len({n.casefold() for n in names})!=len(names) or META not in names or DB not in names:
            raise ValueError('Missing or duplicate backup members.')
        total=0
        for i in infos:
            # Only methods supported by PIMS backups; reject other codecs before decoding.
            if i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise ValueError('Unsupported backup compression method: '+i.filename)
            if (i.filename!=META and not allowed(i.filename)) or i.is_dir() or stat.S_ISLNK(i.external_attr>>16) or i.flag_bits&1:
                raise ValueError('Unexpected or unsafe backup member: '+i.filename)
            if i.file_size>(MAX_MANIFEST if i.filename==META else limit(i.filename)):
                raise ValueError('Backup member exceeds size limit: '+i.filename)
            total+=i.file_size
        if total>MAX_TOTAL:raise ValueError('Backup exceeds supported size (2 GiB).')
        manifest=json_unique(z.read(META))
        if not isinstance(manifest,dict) or manifest.get('format')!=FORMAT or type(manifest.get('version')) is not int or manifest['version']!=1:
            raise ValueError('Unsupported PIMS backup format.')
        entries=manifest.get('files')
        if not isinstance(entries,dict) or set(entries)!=set(names)-{META}:
            raise ValueError('Backup manifest does not match archive contents.')
        scratch=Path(tmp)/'member'
        for name,expected in entries.items():
            with z.open(name) as src, scratch.open('wb') as dst:
                actual=stream(src,dst,limit(name))
            if not isinstance(expected,dict) or actual!=expected:
                raise ValueError('Integrity mismatch: '+name)
            if name==DB:summary=check_db(scratch)
            else:check_image(scratch,name)
            if extract_to is not None:
                target=Path(extract_to)/name
                target.parent.mkdir(parents=True,exist_ok=True)
                with scratch.open('rb') as src,target.open('xb') as dst:
                    shutil.copyfileobj(src,dst);dst.flush();os.fsync(dst.fileno())
            scratch.unlink()
        return summary | {'created_utc':str(manifest.get('created_utc','Unknown'))[:80],'photos':sum(n.startswith('photos/') for n in entries),'branding':sum(n.startswith('branding/') for n in entries),'files':len(entries),'bytes':sum(e['size'] for e in entries.values())}


def create(store,dest):
    """Atomic publish only after verification. Existing destination survives failure."""
    dest=Path(dest)
    folder=store.folder.resolve()
    if dest.suffix.lower()!=EXT:raise ValueError('Choose a '+EXT+' file.')
    if dest.resolve().is_relative_to(folder.parent):raise ValueError('Save outside the live PIMS data directory, for example Documents or an external drive.')
    if dest.exists() and (is_link(dest) or not dest.is_file()):raise ValueError('Choose an ordinary backup file.')
    if store.db.in_transaction:raise ValueError('Finish the current inventory edit before backing up.')
    data_version=store.db.execute('PRAGMA data_version').fetchone()[0]
    fd,tmppath=tempfile.mkstemp(prefix='.pims-backup-',suffix='.tmp',dir=dest.parent);os.close(fd)
    partial=Path(tmppath)
    try:
        with tempfile.TemporaryDirectory(prefix='pims-snapshot-') as tmp:
            snap=Path(tmp)/DB
            with closing(sqlite3.connect(snap)) as dst:
                store.db.backup(dst)
                # Remove unused pages from the portable copy, not the live database.
                dst.execute('VACUUM')
            check_db(snap)
            assets=list(asset_paths(folder));files=[(DB,snap)]+assets
            if len(files)+1>MAX_FILES:raise ValueError('Too many backup files.')
            entries={};total=0;asset_stats={}
            with zipfile.ZipFile(partial,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
                for name,p in files:
                    before=p.stat()
                    if before.st_size>limit(name):raise ValueError('File too large: '+name)
                    if total+before.st_size>MAX_TOTAL:raise ValueError('Backup exceeds supported size (2 GiB).')
                    with p.open('rb') as src,z.open(name,'w') as out:
                        entries[name]=stream(src,out,limit(name))
                    after=p.stat()
                    if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('File changed during backup: '+name)
                    if name!=DB:asset_stats[p]=(after.st_size,after.st_mtime_ns)
                    total+=entries[name]['size']
                    if total>MAX_TOTAL:raise ValueError('Backup exceeds supported size (2 GiB).')
                if list(asset_paths(folder))!=assets:raise ValueError('Inventory assets changed during backup. Retry with other PIMS windows closed.')
                manifest={'format':FORMAT,'version':1,'created_utc':datetime.now(timezone.utc).isoformat(),'files':entries}
                z.writestr(META,json.dumps(manifest,sort_keys=True,indent=2).encode('utf-8'))
            result=verify(partial)
            if store.db.execute('PRAGMA data_version').fetchone()[0]!=data_version or list(asset_paths(folder))!=assets or any((p.stat().st_size,p.stat().st_mtime_ns)!=old for p,old in asset_stats.items()):
                raise ValueError('Inventory changed during backup. Close other PIMS windows and retry.')
        with partial.open('rb+') as f:os.fsync(f.fileno())
        os.replace(partial,dest)
        return result
    finally:
        partial.unlink(missing_ok=True)


def summary_text(r):
    return (f"Project: {r['project']}\nInventory records (including archived): {r['records']}\n"
            f"Configured categories: {r['categories']}\nPhoto files: {r['photos']}\nCustom branding files: {r['branding']}\n"
            f"Uncompressed data: {r['bytes']/(1024*1024):,.2f} MiB\n\nAll listed files and SQLite integrity verified.")


def gui_create(app):
    from tkinter import filedialog, messagebox
    if not messagebox.askokcancel('Create complete backup','Sync any pending phone edits first and close other PIMS windows. This backup contains your PC inventory and images, is not encrypted, and excludes Wi-Fi credentials. Save it somewhere private. Continue?',parent=app.root):return
    p=filedialog.asksaveasfilename(parent=app.root,title='Save complete PIMS backup',initialfile='PIMS-'+core.stamp()+EXT,defaultextension=EXT,filetypes=[('PIMS portable backup','*'+EXT)])
    if not p:return
    try:
        app.root.configure(cursor='watch');app.root.update_idletasks()
        r=create(app.store,p)
    except Exception as e:messagebox.showerror('Complete backup failed',str(e),parent=app.root)
    else:messagebox.showinfo('Complete backup created',summary_text(r)+'\n\nSaved to:\n'+p,parent=app.root)
    finally:app.root.configure(cursor='')


def gui_verify(app):
    from tkinter import filedialog,messagebox
    p=filedialog.askopenfilename(parent=app.root,title='Verify PIMS backup',filetypes=[('PIMS portable backup','*'+EXT),('All files','*')])
    if not p:return
    try:
        app.root.configure(cursor='watch');app.root.update_idletasks()
        r=verify(p)
    except Exception as e:messagebox.showerror('Backup verification failed',str(e),parent=app.root)
    else:messagebox.showinfo('Backup verified',summary_text(r)+'\n\nNo live inventory was changed.',parent=app.root)
    finally:app.root.configure(cursor='')
