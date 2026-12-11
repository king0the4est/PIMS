import tempfile,runpy,tkinter as tk
from pathlib import Path
from unittest.mock import patch
import core,portable_backup as pb

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);root=tk.Tk();store=core.Store(folder/'profile'/'data')
        try:
            App=runpy.run_path(str(Path(__file__).with_name('inventory.pyw')))['App'];app=App(root,store);root.update()
            store.customize('Before','Demo',['General']);backup=folder/'test.pimsbackup';pb.create(store,backup)
            store.customize('After','Demo',['General']);app.load_branding();app.refresh();root.update()
            menu={app.menu.entrycget(i,'label'):i for i in range(app.menu.index('end')+1)}
            with patch('tkinter.filedialog.askopenfilename',return_value=str(backup)),patch('tkinter.messagebox.askyesno',return_value=False),patch('tkinter.messagebox.showinfo') as info,patch('tkinter.messagebox.showerror') as error:
                app.menu.invoke(menu['Restore complete backup...']);assert app.brand['name']=='After' and not info.called and not error.called
            with patch('tkinter.filedialog.askopenfilename',return_value=str(backup)),patch('tkinter.messagebox.askyesno',return_value=True),patch('tkinter.messagebox.showinfo') as info,patch('tkinter.messagebox.showerror') as error:
                app.menu.invoke(menu['Restore complete backup...']);assert not error.called,error.call_args;assert info.call_args.args[0]=='Complete backup restored';assert app.brand['name']=='Before';assert len(list((folder/'profile-Recovery').glob('*.pimsbackup')))==1
                root.update();app.draw();root.update()
                backup.write_bytes(b'bad zip');app.menu.invoke(menu['Restore complete backup...']);assert error.call_args.args[0]=='Restore failed';assert app.brand['name']=='Before'
        finally:root.destroy();store.db.close()
    print('Restore Tools menu: cancellation, restore, refresh and invalid archive rejection passed')
if __name__=='__main__':main()
