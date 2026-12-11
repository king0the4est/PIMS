"""Read-only PC inventory export, including existing photos; no database writes."""
import json, sqlite3, zipfile, re, os, tempfile
from contextlib import closing
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from paths import DATA_ROOT as ROOT

def export(root,dest):
    root=Path(root); dest=Path(dest); db=root/'data'/'inventory.sqlite3'
    if not db.is_file(): raise FileNotFoundError(f'Existing inventory not found: {db}')
    if dest.suffix.lower()!='.zip': raise ValueError('Choose a .zip output file.')
    if dest.resolve()==db.resolve(): raise ValueError('Cannot overwrite inventory.')
    records={}
    with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        conn.execute('BEGIN')
        inv=conn.execute("SELECT value FROM meta WHERE key='inventory_id'").fetchone()
        if not inv or not inv[0]: raise ValueError('Inventory ID missing')
        for rid,rev,payload in conn.execute('SELECT id,rev,payload FROM records'):
            r=json.loads(payload)
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',rid) or r.get('id')!=rid or rev<1: raise ValueError('Invalid record: '+rid)
            records[rid]={'rev':rev,'data':r}
        settings=conn.execute("SELECT value FROM meta WHERE key='customization'").fetchone()
    settings=json.loads(settings[0]) if settings else {'name':'My Project','tagline':'Inventory Management System','categories':['General']}
    settings['categories']=list(dict.fromkeys(settings['categories']+sorted({p for entry in records.values() for p in entry['data'].get('allocations',{})})))
    raw=json.dumps(dict(customization=settings,schema=2,type='pims-snapshot',inventory_id=inv[0],records=records),ensure_ascii=False).encode('utf-8')
    if len(raw)>1_400_000: raise ValueError('Inventory too large for this phone build.')
    dest.parent.mkdir(parents=True,exist_ok=True)
    count=0; size=0
    fd,tmp=tempfile.mkstemp(prefix='pims-',suffix='.tmp',dir=dest.parent);os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            z.writestr('snapshot.json',raw)
            for role in ('logo','portrait','icon'):
                p=root/'data'/'branding'/(role+'.png')
                if p.is_file():
                    if p.stat().st_size>5_000_000:raise ValueError('Branding image too large.')
                    size+=p.stat().st_size
                    z.write(p,'branding/'+role+'.png')
            for rid in records:
                paths=[root/'data'/'photos'/(rid+e) for e in ('.png','.gif')]
                p=next((p for p in paths if p.is_file()),None)
                if p:
                    n=p.stat().st_size;size+=n
                    if n>15_000_000 or size>500_000_000: raise ValueError('Photo bundle exceeds size limit.')
                    z.write(p,'photos/'+rid+p.suffix.lower());count+=1
        os.replace(tmp,dest)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return len(records),count

if __name__=='__main__':
    import tkinter as tk
    from tkinter import filedialog,messagebox
    w=tk.Tk();w.withdraw()
    try:
        dest=filedialog.asksaveasfilename(title='Save inventory and photos for phone',initialdir=str(Path(__file__).resolve().parent),initialfile='PIMS-Phone-Inventory.zip',defaultextension='.zip',filetypes=[('Phone inventory bundle','*.zip')])
        if dest:
            n,p=export(ROOT,dest)
            messagebox.showinfo('Export complete',f'{n} records and {p} photos exported.\n\n{dest}\n\nCopy this ZIP (do not extract) to your phone Download folder.')
    except Exception as e:messagebox.showerror('Export failed',str(e))
    finally:w.destroy()
