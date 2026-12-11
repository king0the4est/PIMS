"""Optional display test: python gui_smoke.py (or xvfb-run -a ...)."""
import tempfile,runpy,tkinter as tk
from pathlib import Path
import core,customization
from PIL import Image
with tempfile.TemporaryDirectory() as tmp:
 root=tk.Tk();root.geometry('1440x900');s=core.Store(Path(tmp)/'data');App=runpy.run_path(str(Path(__file__).with_name('inventory.pyw')))['App'];app=App(root,s);root.update();app.draw();root.update();assert not app.rows
 s.customize('Demo Workshop','Example only',['Electronics','Assembly']);p=Path(tmp)/'logo.png';Image.new('RGB',(400,120),'#124a40').save(p);customization.save_art(s.folder,'logo',p);app.load_branding();app.refresh();root.update();app.draw();assert app.divs==['All divisions','Electronics','Assembly'];r=core.blank()|{'name':'Example fastener','allocations':{'Assembly':5,'Electronics':2},'received':2,'purchased':4};s.save(r,0);app.refresh();app.draw();root.update();assert len(app.filtered)==1;app.project.set('Electronics');root.update();assert len(app.filtered)==1;customization.open_settings(app);root.update();assert len(root.winfo_children())>1;root.destroy();s.db.close();print('GUI smoke test passed')
