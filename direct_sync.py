"""PIMS direct USB sync. No server. ADB targets exactly one wired device.
The phone handles its own database writes; private transport files only.
"""
import hashlib, json, os, re, shutil, subprocess, tempfile, time, uuid, zipfile
from pathlib import Path
import core
from AndroidCompanion.export_phone import export
from paths import DATA_ROOT as ROOT
PKG = 'org.pimsproject.inventory'
REMOTE = 'files/direct-sync'
MAX_JSON = 2_000_000

class SyncError(RuntimeError): pass


def adb_path():
    config=ROOT/'adb-location.txt'
    if config.is_file():
        candidate=Path(config.read_text(encoding='utf-8').strip())
        if candidate.is_file() and candidate.name.lower() in ('adb.exe','adb'):return str(candidate)
    paths = [Path(p)/'platform-tools'/('adb.exe' if os.name=='nt' else 'adb') for p in (os.environ.get('ANDROID_HOME'), os.environ.get('ANDROID_SDK_ROOT')) if p]
    paths += [Path(os.environ.get('LOCALAPPDATA', ''))/'Android'/'Sdk'/'platform-tools'/('adb.exe' if os.name=='nt' else 'adb')]
    p = next((str(p) for p in paths if p.is_file()), shutil.which('adb'))
    if not p: raise SyncError('ADB not found. Install Android SDK Platform-Tools in Android Studio SDK Manager, then use Tools > Locate ADB.')
    return p

class USB:
    def __init__(self):
        self.adb = adb_path()
        self.target = ['-d']
        try:
            serial = self.run('get-serialno', timeout=20).decode().strip()
            if not serial or serial == 'unknown': raise SyncError('No USB device found.')
            self.target = ['-s', serial]
            if self.run('get-state').strip() != b'device': raise SyncError('Phone not authorized.')
        except Exception as e:
            raise SyncError('Connect exactly one phone by USB, unlock it, enable USB debugging and accept the authorization prompt.\n\n'+str(e)) from e
        self.shell(f'run-as {PKG} mkdir -p {REMOTE}')
    def run(self, *args, data=None, timeout=30, allow_fail=False):
        p = subprocess.run([self.adb,*self.target,*args],input=data if data is not None else b'',stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if p.returncode:
            if allow_fail:return None
            raise SyncError((p.stderr or p.stdout).decode(errors='replace').strip() or f'ADB command failed ({p.returncode})')
        return p.stdout
    def shell(self, command, **kw):return self.run('shell','-T',command,**kw)
    @staticmethod
    def path(name):
        if not re.fullmatch(r'[a-zA-Z0-9_.-]+',name) or name in ('.','..'):raise ValueError('Invalid transport filename')
        return f'{REMOTE}/{name}'
    def write(self,name,data):
        p=self.path(name);tmp=p+'.tmp'
        if not name.endswith('.bundle.zip'):
            self.shell(f"run-as {PKG} sh -c 'cat > {tmp} && mv {tmp} {p}'",data=data,timeout=180)
            return
        # ADB push uses the binary file transfer protocol, not Windows shell stdin.
        # Stage in a shell-only directory, then pipe on the PHONE into app-private storage.
        stage='/data/local/tmp/pims-'+uuid.uuid4().hex
        remote=stage+'/bundle.zip'
        expected=hashlib.sha256(data).hexdigest()
        try:
            self.shell(f'umask 077; mkdir {stage} && chmod 700 {stage}')
            with tempfile.TemporaryDirectory(prefix='pims-push-') as folder:
                local=Path(folder)/'bundle.zip';local.write_bytes(data)
                self.run('push',str(local),remote,timeout=180)
            # The outer shell reads the staging file; run-as only reads the pipe.
            self.shell(f"cat {remote} | run-as {PKG} sh -c 'umask 077; cat > {tmp}'",timeout=180)
            actual=self.shell(f'run-as {PKG} sha256sum {tmp}',timeout=120).decode('ascii',errors='replace').split()
            if not actual or actual[0].lower()!=expected:
                raise SyncError('USB transfer verification failed before phone import. No snapshot was applied; reconnect USB and retry.')
            self.shell(f'run-as {PKG} mv {tmp} {p}')
        finally:
            # Best-effort cleanup, without masking the original transfer error.
            for command in (f'run-as {PKG} rm -f {tmp}',f'rm -f {remote}; rmdir {stage}'):
                try:self.shell(command,allow_fail=True)
                except Exception:pass
    def read(self,name):return self.shell(f'run-as {PKG} cat {self.path(name)} 2>/dev/null',allow_fail=True)
    def remove(self,*names):
        self.shell(f'run-as {PKG} rm -f '+ ' '.join(self.path(n) for n in names),allow_fail=True)
    def wait_json(self,name,timeout):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            raw=self.read(name)
            if raw is not None and raw:
                if len(raw)>MAX_JSON:raise SyncError('Phone response too large.')
                return json.loads(raw)
            time.sleep(.6)
        raise SyncError('Phone did not respond. Open the updated PIMS Inventory app on the unlocked phone, keep it on the main screen, and retry.')


def reconcile(store,pkg):
    conflicts=[]
    def decide(pc,phone):
        conflicts.append(phone['name']);return 'cancel'
    result=store.merge(pkg,decide)
    if result is None:
        raise SyncError('Both devices changed '+', '.join(conflicts)+'. Nothing from this batch was applied. Use manual Export changes / Import phone changes to review the conflict, then return a fresh snapshot.')
    return result


def sync(root=ROOT, progress=lambda x:None, transport=None, allow_initial=False):
    root=Path(root); token=uuid.uuid4().hex; usb=None; store=None; applied=False; completed=False
    names={k:f'{token}.{k}' for k in ('changes.json','bundle.zip','apply.json','cancel','ack.json')}
    try:
        progress('Connecting to your USB phone…');usb=transport or USB()
        if not (root/'data'/'inventory.sqlite3').is_file():raise SyncError('Existing inventory database not found; no new database will be created.')
        store=core.Store(root/'data')
        progress('Reading pending edits from your phone…')
        usb.write('request.json',json.dumps({'token':token,'inventory_id':store.inventory_id,'allow_initial':allow_initial}).encode())
        response=usb.wait_json(names['changes.json'],120 if allow_initial else 40)
        if response.get('token')!=token:raise SyncError('Unexpected response token.')
        if response.get('error'):raise SyncError(response['error'])
        pkg=response.get('package')
        store.read_changes(pkg)
        progress('Backing up and merging inventory changes…')
        store.backup()
        n,s,_=reconcile(store,pkg);applied=True
        progress('Preparing your latest inventory and photographs…')
        with tempfile.TemporaryDirectory(prefix='pims-usb-') as tmp:
            file=Path(tmp)/'inventory.zip'; records,photos=export(root,file)
            # Confirm the outgoing snapshot contains every accepted pending edit.
            with zipfile.ZipFile(file) as z:
                snapshot=json.loads(z.read('snapshot.json'))
            for rid,v in pkg['changes'].items():
                if snapshot['records'].get(rid,{}).get('data')!=v['data']:
                    raise SyncError('Inventory changed during synchronization. Retry before editing either device.')
            progress('Sending inventory and photos directly over USB…')
            payload=file.read_bytes();digest=hashlib.sha256(payload).hexdigest()
            usb.write(names['bundle.zip'],payload)
            usb.write(names['apply.json'],json.dumps({'token':token,'sha256':digest}).encode())
        progress('Waiting for the phone to confirm its saved inventory…')
        ack=usb.wait_json(names['ack.json'],150)
        if ack.get('token')!=token or ack.get('error') or ack.get('status')!='ok' or ack.get('pending')!=0 or ack.get('records')!=records:
            raise SyncError(ack.get('error') or 'Phone did not confirm a complete synchronization.')
        completed=True
        return n,s,records,photos
    except Exception as e:
        if applied:raise SyncError('PC reconciliation finished, but the phone did not confirm completion. Pending edits are safe to retry; do not uninstall or clear app data.\n\n'+str(e)) from e
        raise
    finally:
        if store:store.db.close()
        if usb:
            try:
                # A cancellation flag releases a waiting phone. Never delete user data.
                if not completed:usb.write(names['cancel'],b'cancel')
                usb.remove('request.json',names['changes.json'],names['apply.json'],names['ack.json'])
                # Phone owns the bundle after apply; it deletes the bundle on completion/cancellation.
            except Exception:pass


def gui(app,allow_initial=False):
    import tkinter as tk
    from tkinter import ttk, messagebox as mb
    import threading, queue
    w=tk.Toplevel(app.root);w.title('PIMS USB Direct Sync');w.transient(app.root);w.resizable(False,False);w.grab_set();w.protocol('WM_DELETE_WINDOW',lambda:None)
    f=ttk.Frame(w,padding=20);f.pack(fill='both',expand=True);ttk.Label(f,text='SYNC PHONE',font=('Segoe UI',16,'bold'),foreground='#39edb3').pack(anchor='w')
    var=tk.StringVar(value='Connecting…');ttk.Label(f,textvariable=var,wraplength=460).pack(anchor='w',pady=12);bar=ttk.Progressbar(f,mode='indeterminate',length=440);bar.pack();bar.start(12)
    ttk.Label(f,text='Keep the phone unlocked, with PIMS Inventory open.\nDo not edit inventory or disconnect USB during this operation.',wraplength=460).pack(anchor='w',pady=12)
    q=queue.Queue()
    def work():
        try:q.put(('done',sync(progress=lambda msg:q.put(('progress',msg)),allow_initial=allow_initial)))
        except Exception as e:q.put(('error',str(e)))
    def poll():
        try:
            while True:
                kind,value=q.get_nowait()
                if kind=='progress':var.set(value);continue
                bar.stop();w.destroy();app.refresh()
                if kind=='done':
                    n,s,r,p=value;mb.showinfo('USB sync complete',f'{n} phone edits applied; {s} already identical.\n{r} inventory records and {p} photos sent.\nPhone confirmed 0 pending edits.',parent=app.root)
                elif not allow_initial and value.startswith('Phone inventory is empty.'):
                    if mb.askyesno('Initialize empty phone','Transfer this PC inventory to the empty phone? Existing inventories are never overwritten by this action.',parent=app.root):gui(app,allow_initial=True)
                else:mb.showwarning('USB sync not completed',value,parent=app.root)
                return
        except queue.Empty:app.root.after(100,poll)
    threading.Thread(target=work,daemon=True).start();app.root.after(100,poll)
