"""Exercise actual Tools commands against disposable data and mocked file dialogs."""
import tempfile,runpy,tkinter as tk
from pathlib import Path
from unittest.mock import patch
import core,portable_backup

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);root=tk.Tk();store=core.Store(folder/'profile'/'data')
        try:
            App=runpy.run_path(str(Path(__file__).with_name('inventory.pyw')))['App'];app=App(root,store);root.update()
            menu={app.menu.entrycget(i,'label'):i for i in range(app.menu.index('end')+1)}
            out=folder/'test.pimsbackup'
            with patch('tkinter.messagebox.askokcancel',return_value=True),patch('tkinter.filedialog.asksaveasfilename',return_value=str(out)),patch('tkinter.filedialog.askopenfilename',return_value=str(out)),patch('tkinter.messagebox.showinfo') as info,patch('tkinter.messagebox.showerror') as error:
                app.menu.invoke(menu['Create complete backup...']);assert out.exists();assert info.call_args.args[0]=='Complete backup created';assert not error.called
                app.menu.invoke(menu['Verify backup file...']);assert info.call_args.args[0]=='Backup verified';assert not error.called
                out.write_bytes(b'bad ZIP');app.menu.invoke(menu['Verify backup file...']);assert error.call_args.args[0]=='Backup verification failed'
                assert not app.rows
        finally:root.destroy();store.db.close()
    print('Backup Tools menu: create, verify and corrupt-file rejection passed')
if __name__=='__main__':main()
