"""Foreground-only LAN sync, using pinned TLS and a high-entropy pairing secret.
No inventory data is served until the phone authenticates. USB remains independent.
"""
import base64, datetime, hashlib, hmac, ipaddress, json, os, re, secrets, socket, ssl, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import direct_sync
from paths import DATA_ROOT
PORT=47629
MAX_BUNDLE=520_000_000


def default_ip():
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',9)); return s.getsockname()[0]
    except OSError:return ''


def config(root):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    folder=Path(root)/'wifi-private';folder.mkdir(parents=True,exist_ok=True)
    cert,key,secret=folder/'cert.pem',folder/'key.pem',folder/'secret.txt'
    if not all(p.is_file() for p in (cert,key,secret)):
        k=ec.generate_private_key(ec.SECP256R1()); now=datetime.datetime.now(datetime.timezone.utc)
        name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'PIMS local sync')])
        c=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1)).not_valid_after(now+datetime.timedelta(days=3650)).add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True).sign(k,hashes.SHA256()))
        for p,b in ((cert,c.public_bytes(serialization.Encoding.PEM)),(key,k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())),(secret,secrets.token_hex(32).encode())):
            fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
            with os.fdopen(fd,'wb') as f:f.write(b)
    pin=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()
    value=secret.read_text().strip()
    if not re.fullmatch('[a-f0-9]{64}',value):raise ValueError('Invalid pairing secret; reset Wi-Fi pairing.')
    return cert,key,pin,value,folder


class WifiTransport:
    def __init__(self,root,ip,port=PORT,*,pairing=False,_test_loopback=False):
        addr=ipaddress.IPv4Address(ip)
        if not (_test_loopback and addr.is_loopback) and not any(addr in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','169.254.0.0/16')):raise ValueError('Choose the PC IPv4 address on your private local network.')
        self.pairing=pairing
        if not pairing and not has_pairing(root):
            raise direct_sync.SyncError('No phone is paired. Click PAIR PHONE / WI-FI first.')
        cert,key,self.pin,self.secret,self.folder=config(root)
        self.ip=str(addr);self.port=port;self.files={};self.lock=threading.Lock();self.token=None;self.closed=False;self.cancelled=threading.Event()
        outer=self
        class Handler(BaseHTTPRequestHandler):
            protocol_version='HTTP/1.0'
            def log_message(self,*args):pass
            def setup(self):super().setup();self.connection.settimeout(30)
            def auth(self):
                candidate=self.headers.get('Authorization','')
                device=self.headers.get('X-PIMS-Device','')
                if not hmac.compare_digest(candidate,'Bearer '+outer.secret) or not re.fullmatch('[a-f0-9]{32}',device):return False
                with outer.lock:
                    path=outer.folder/'device.txt'
                    if path.exists():return hmac.compare_digest(path.read_text().strip(),device)
                    if not outer.pairing:return False
                    path.write_text(device);return True
            def reply(self,status,body=b''):
                self.send_response(status);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers()
                if body:self.wfile.write(body)
            def do_GET(self):
                if not self.auth():return self.reply(403)
                name=self.path[1:]
                with outer.lock:
                    t=outer.token
                    valid=name=='request.json' or (t is not None and name in (t+'.apply.json',t+'.cancel',t+'.bundle.zip'))
                    data=outer.files.get(name) if valid else None
                    if name.endswith('.bundle.zip') and t+'.apply.json' not in outer.files:data=None
                if data is None:return self.reply(404)
                self.reply(200,data)
            def do_POST(self):
                if not self.auth():return self.reply(403)
                name=self.path[1:]
                with outer.lock:t=outer.token
                if t is None or name not in (t+'.changes.json',t+'.ack.json'):return self.reply(404)
                try:n=int(self.headers.get('Content-Length','-1'))
                except ValueError:return self.reply(400)
                if not 0<n<=direct_sync.MAX_JSON:return self.reply(413)
                data=self.rfile.read(n)
                try:
                    if len(data)!=n or json.loads(data).get('token')!=t:return self.reply(400)
                except Exception:return self.reply(400)
                with outer.lock:
                    if name not in outer.files:outer.files[name]=data
                    elif outer.files[name]!=data:return self.reply(409)
                self.reply(200)
        class Server(ThreadingHTTPServer):
            daemon_threads=True
            def get_request(self):
                conn,addr=super().get_request();conn.settimeout(5)
                try:return ctx.wrap_socket(conn,server_side=True),addr
                except Exception:conn.close();raise
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(cert,key)
        self.server=Server((self.ip,port),Handler);self.port=self.server.server_address[1]
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def pairing_code(self):return f'PIMS1|{self.ip}|{self.port}|{self.pin}|{self.secret}'
    def write(self,name,data):
        if self.cancelled.is_set() and not name.endswith('.cancel'):raise direct_sync.SyncError('Wi-Fi synchronization cancelled.')
        if len(data)>MAX_BUNDLE:raise direct_sync.SyncError('Wi-Fi bundle too large.')
        with self.lock:
            if name=='request.json':self.token=json.loads(data)['token']
            self.files[name]=data
    def wait_json(self,name,timeout):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if self.cancelled.is_set():raise direct_sync.SyncError('Wi-Fi synchronization cancelled.')
            with self.lock:data=self.files.get(name)
            if data is not None:return json.loads(data)
            time.sleep(.15)
        raise direct_sync.SyncError('Phone did not respond over Wi-Fi. Open PIMS on your phone, check pairing, local network and Windows private-network firewall, then retry.')
    def remove(self,*names):
        with self.lock:
            for name in names:self.files.pop(name,None)
    def close(self):
        self.server.shutdown();self.server.server_close();self.closed=True


def has_pairing(root):
    folder=Path(root)/'wifi-private'
    try:
        return (all((folder/name).is_file() for name in ('cert.pem','key.pem','secret.txt'))
                and bool(re.fullmatch('[a-f0-9]{32}',(folder/'device.txt').read_text().strip())))
    except OSError:return False


def gui(app,*,pairing=False):
    import tkinter as tk
    from tkinter import ttk, messagebox as mb, simpledialog
    import queue
    if not pairing and not has_pairing(DATA_ROOT):
        mb.showinfo('Phone not paired','Click PAIR PHONE / WI-FI to connect your phone first.',parent=app.root);return
    if pairing:
        from PIL import ImageTk
        try:import qrcode
        except ImportError:mb.showerror("Wi-Fi setup","Run Start PIMS.bat to install the updated dependencies.",parent=app.root);return
    ipfile=DATA_ROOT/'wifi-ip.txt'
    previous=ipfile.read_text().strip() if ipfile.exists() else default_ip()
    # Keep a stable address; if DHCP changed, choose a new address and scan again.
    ip=previous
    if not ip:
        ip=simpledialog.askstring('Local Wi-Fi address','Enter this PC’s private IPv4 address (ipconfig).',parent=app.root)
        if not ip:return
    try:t=WifiTransport(DATA_ROOT,ip,pairing=pairing)
    except Exception as e:
        ip=simpledialog.askstring('Wi-Fi connection',f'{e}\nEnter this PC’s private IPv4 address (ipconfig).',initialvalue=default_ip(),parent=app.root)
        if not ip:return
        try:t=WifiTransport(DATA_ROOT,ip,pairing=pairing)
        except Exception as e:mb.showerror('Wi-Fi setup',str(e),parent=app.root);return
    ipfile.write_text(ip)
    w=tk.Toplevel(app.root);w.title('PIMS Wi-Fi synchronization');w.transient(app.root);w.grab_set();w.protocol('WM_DELETE_WINDOW',lambda:None)
    f=ttk.Frame(w,padding=18);f.pack(fill='both',expand=True)
    ttk.Label(f,text='PAIR PHONE / WI-FI' if pairing else 'SYNC PHONE / WI-FI',font=('Segoe UI',16,'bold')).pack(anchor='w')
    v=tk.StringVar(value='Waiting for phone to pair…' if pairing else 'Waiting for paired phone…');ttk.Label(f,textvariable=v,wraplength=440).pack(pady=8)
    if pairing:
        ttk.Label(f,text='On the phone, tap Pair Wi-Fi and scan this QR code. Keep PIMS open. A new empty phone receives this inventory; a different nonempty inventory is rejected. Only allow Windows Firewall access on private networks.',wraplength=440).pack(pady=5)
        qr=qrcode.QRCode(box_size=5,border=4);qr.add_data(t.pairing_code());qr.make(fit=True);img=ImageTk.PhotoImage(qr.make_image(fill_color='black',back_color='white').convert('RGB'));lbl=ttk.Label(f,image=img);lbl.image=img;lbl.pack()
        ttk.Label(f,text=f'PC address: {ip}   •   Never share this QR code. To replace a phone, reset pairing first.',wraplength=440).pack(pady=5)
    else:
        ttk.Label(f,text='Keep PIMS open on your paired phone on the same local network. No QR scan is needed. If the PC address changed, use PAIR PHONE / WI-FI to reconnect.',wraplength=440).pack(pady=5)
    ttk.Button(f,text='Cancel synchronization',command=t.cancelled.set).pack(pady=4);w.protocol('WM_DELETE_WINDOW',t.cancelled.set)
    q=queue.Queue()
    def work():
        try:q.put(('done',direct_sync.sync(progress=lambda m:q.put(('progress',m)),transport=t,allow_initial=pairing)))
        except Exception as e:q.put(('error',str(e)))
        finally:t.close()
    def poll():
        try:
            while True:
                k,x=q.get_nowait()
                if k=='progress':v.set(x.replace('USB','Wi-Fi'));continue
                w.destroy();app.refresh()
                if k=='done':n,s,r,p=x;mb.showinfo('Wi-Fi sync complete',f'{n} phone edits applied; {s} already identical.\n{r} inventory records and {p} photos sent.\nPhone confirmed 0 pending edits.',parent=app.root)
                else:mb.showerror('Wi-Fi sync not completed',x,parent=app.root)
                return
        except queue.Empty:app.root.after(100,poll)
    threading.Thread(target=work,daemon=True).start();app.root.after(100,poll)


def reset(app):
    from tkinter import messagebox as mb
    if not mb.askyesno('Reset Wi-Fi pairing','Forget the paired phone? The next connection needs a new QR scan. Inventory will not change.',parent=app.root):return
    folder=DATA_ROOT/'wifi-private'
    if folder.exists():
        for name in ('device.txt','secret.txt'):
            p=folder/name
            if p.exists():p.unlink()
    (DATA_ROOT/'wifi-ip.txt').unlink(missing_ok=True)
    mb.showinfo('Wi-Fi pairing reset','Use PAIR PHONE / WI-FI to pair again.',parent=app.root)


def set_address(app):
    from tkinter import simpledialog, messagebox as mb
    ipfile=DATA_ROOT/'wifi-ip.txt'
    old=ipfile.read_text().strip() if ipfile.exists() else default_ip()
    value=simpledialog.askstring('Wi-Fi PC address','Enter the PC IPv4 address on the same local network as your phone (ipconfig). Use PAIR PHONE / WI-FI to scan a new QR after changing this address.',initialvalue=old,parent=app.root)
    if value is None:return
    try:
        a=ipaddress.IPv4Address(value.strip())
        if not any(a in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','169.254.0.0/16')):raise ValueError('Choose a private IPv4 address.')
        ipfile.write_text(str(a))
    except Exception as e:mb.showerror('Wi-Fi address',str(e),parent=app.root)
