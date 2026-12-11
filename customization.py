"""Project name, categories and locally supplied branding; no remote image access."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog as fd, messagebox as mb, simpledialog
from PIL import Image, ImageDraw, ImageTk
import os, tempfile

ROLES={'logo':(840,264),'portrait':(480,480),'icon':(256,256)}
def default_art(size):
    im=Image.new('RGBA',size,(8,22,27,255));d=ImageDraw.Draw(im);w,h=size;x=w/2;y=h/2;r=min(w,h)*.31
    points=[(x,y-r),(x+r,y-r/2),(x+r,y+r/2),(x,y+r),(x-r,y+r/2),(x-r,y-r/2),(x,y-r)]
    color='#39edb3';line=max(2,int(r*.12));d.line(points,fill=color,width=line);d.line([(x-r,y-r/2),(x,y),(x+r,y-r/2)],fill=color,width=line);d.line([(x,y),(x,y+r)],fill=color,width=line)
    return im

def preview(folder,role,size):
    path=Path(folder)/'branding'/(role+'.png')
    try:
        with Image.open(path, formats=["PNG"]) as im:
            art=im.convert('RGBA');art.thumbnail(size,Image.Resampling.LANCZOS)
        canvas=Image.new('RGBA',size,(0,0,0,0));canvas.alpha_composite(art,((size[0]-art.width)//2,(size[1]-art.height)//2))
    except (OSError,ValueError):canvas=default_art(size)
    return ImageTk.PhotoImage(canvas)

def save_art(folder,role,source):
    if role not in ROLES:raise ValueError('Unknown image role')
    source=Path(source)
    if source.stat().st_size>20_000_000:raise ValueError('Image must be under 20 MB')
    with Image.open(source, formats=["PNG", "JPEG", "GIF", "WEBP", "BMP"]) as im:
        if max(im.size)>8000:raise ValueError('Image must be at most 8000 pixels per side')
        im=im.convert('RGBA');im.thumbnail(ROLES[role],Image.Resampling.LANCZOS)
        dest=Path(folder)/'branding';dest.mkdir(parents=True,exist_ok=True)
        fd_,tmp=tempfile.mkstemp(dir=dest,suffix='.png');os.close(fd_)
        try:
            im.save(tmp);os.replace(tmp,dest/(role+'.png'))
            if role=='icon':
                square=Image.new('RGBA',(256,256));square.alpha_composite(im,((256-im.width)//2,(256-im.height)//2));square.save(dest/'icon.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
        finally:
            if os.path.exists(tmp):os.unlink(tmp)

def open_settings(app):
    w=tk.Toplevel(app.root);w.title('Customize project and categories');w.geometry('650x690');w.transient(app.root);w.grab_set()
    f=ttk.Frame(w,padding=16);f.pack(fill='both',expand=True)
    name=tk.StringVar(value=app.store.settings()['name']);tagline=tk.StringVar(value=app.store.settings()['tagline'])
    for label,var in [('Project name',name),('Tagline',tagline)]:
        ttk.Label(f,text=label).pack(anchor='w');ttk.Entry(f,textvariable=var).pack(fill='x',pady=(2,9))
    ttk.Label(f,text='Categories (changes save immediately; sync phone first)').pack(anchor='w')
    cats=tk.Listbox(f,height=8,background='#0c1920',foreground='#e4f4f2',exportselection=False);cats.pack(fill='both',expand=True,pady=4)
    def refresh():
        cats.delete(0,'end')
        for c in app.store.categories():cats.insert('end',c)
        if app.project.get() not in ['All divisions']+app.store.categories():app.project.set('All divisions')
        app.load_branding();app.refresh()
    def commit(items,rename=None):
        try:app.store.customize(name.get(),tagline.get(),items,rename);refresh()
        except Exception as e:mb.showerror('Customization',str(e),parent=w)
    def selected():
        sel=cats.curselection();return sel[0] if sel else None
    def add():
        c=simpledialog.askstring('New category','Category name:',parent=w)
        if c:commit(app.store.categories()+[c.strip()])
    def rename():
        i=selected()
        if i is None:return
        items=app.store.categories();old=items[i];c=simpledialog.askstring('Rename category','New name:',initialvalue=old,parent=w)
        if c and c.strip()!=old:
            if not mb.askyesno('Rename category','Rename all existing allocations? Sync any pending phone edits first.',parent=w):return
            items[i]=c.strip();commit(items,(old,c.strip()))
    def remove():
        i=selected()
        if i is not None:
            items=app.store.categories();items.pop(i);commit(items)
    def move(delta):
        i=selected();items=app.store.categories()
        if i is not None and 0<=i+delta<len(items):items[i],items[i+delta]=items[i+delta],items[i];commit(items);cats.selection_set(i+delta)
    buttons=ttk.Frame(f);buttons.pack(fill='x',pady=5)
    for label,fn in [('Add',add),('Rename',rename),('Remove unused',remove),('Up',lambda:move(-1)),('Down',lambda:move(1))]:ttk.Button(buttons,text=label,command=fn).pack(side='left',padx=2)
    ttk.Label(f,text='Branding images (PNG, JPEG, GIF, WebP or BMP)').pack(anchor='w',pady=(10,4))
    def pick(role):
        p=fd.askopenfilename(parent=w,filetypes=[('Image files','*.png *.jpg *.jpeg *.gif *.webp *.bmp')])
        if p:
            try:save_art(app.store.folder,role,p);refresh()
            except Exception as e:mb.showerror('Image not saved',str(e),parent=w)
    def reset(role):
        p=app.store.folder/'branding'/(role+'.png');p.unlink(missing_ok=True)
        if role=='icon':(p.parent/'icon.ico').unlink(missing_ok=True)
        refresh()
    for role,label in [('logo','Header logo'),('portrait','Project emblem')]:
        row=ttk.Frame(f);row.pack(fill='x',pady=3);ttk.Label(row,text=label).pack(side='left');ttk.Button(row,text='Reset',command=lambda r=role:reset(r)).pack(side='right');ttk.Button(row,text='Choose image',command=lambda r=role:pick(r)).pack(side='right',padx=4)
    ttk.Label(f,text='Project name, categories, logo and emblem sync to Android. The official PIMS application and launcher icons are fixed.',wraplength=590).pack(anchor='w',pady=7)
    ttk.Button(f,text='Save name and tagline',command=lambda:commit(app.store.categories()),style='Accent.TButton').pack(side='left');ttk.Button(f,text='Close',command=w.destroy).pack(side='right');refresh()
