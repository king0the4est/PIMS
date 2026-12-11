"""Desktop Wi-Fi control test with a simulated transport (no real network)."""
import tempfile, threading, time, tkinter as tk, runpy
from pathlib import Path
from unittest.mock import patch
import core, wifi_sync

class DummyTransport:
    def __init__(self,*args,**kwargs): self.cancelled=threading.Event(); self.pairing=kwargs['pairing']
    def pairing_code(self):
        assert self.pairing, 'Routine sync must never request a QR credential'
        return 'TEST ONLY'
    def close(self): pass

def children(w):
    for c in w.winfo_children():
        yield c
        yield from children(c)

def main():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);root=tk.Tk();store=core.Store(path/'data');App=runpy.run_path(str(Path(__file__).with_name('inventory.pyw')))['App'];app=App(root,store);root.geometry('1080x650');root.update();app.draw();root.update()
        canvas_text=[app.shell.itemcget(i,'text') for i in app.shell.find_all() if app.shell.type(i)=='text']
        assert 'PAIR PHONE / WI-FI' in canvas_text and 'SYNC PHONE / WI-FI' in canvas_text
        def fake_sync(*args,**kwargs):
            assert kwargs['allow_initial']==kwargs['transport'].pairing
            assert done.wait(5)
            return (0,0,0,0)
        with patch.object(wifi_sync,'DATA_ROOT',path), patch.object(wifi_sync,'default_ip',return_value='192.168.1.2'), patch.object(wifi_sync,'WifiTransport',DummyTransport), patch.object(wifi_sync.direct_sync,'sync',side_effect=fake_sync), patch('tkinter.messagebox.showinfo') as info, patch('tkinter.messagebox.showerror') as error:
            with patch.object(wifi_sync,'has_pairing',return_value=False):
                wifi_sync.gui(app);assert info.call_args.args[0]=='Phone not paired';assert not any(isinstance(c,tk.Toplevel) for c in root.winfo_children())
            for pairing in (False,True):
                done=threading.Event()
                with patch.object(wifi_sync,'has_pairing',return_value=True): wifi_sync.gui(app,pairing=pairing)
                root.update();w=next(c for c in root.winfo_children() if isinstance(c,tk.Toplevel));images=[c for c in children(w) if getattr(c,'image',None) is not None]
                assert bool(images)==pairing
                done.set();end=time.monotonic()+3
                while w.winfo_exists() and time.monotonic()<end:root.update();time.sleep(.01)
                assert not w.winfo_exists();assert not error.called
        root.destroy();store.db.close()
    print('Wi-Fi GUI controls: unpaired guard, separate controls, QR visibility and initial-sync mode passed')
if __name__=='__main__':main()
