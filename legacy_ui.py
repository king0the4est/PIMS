import json, tkinter as tk, traceback
from tkinter import ttk, messagebox as mb, filedialog as fd
from pathlib import Path
import core
BG='#101713'; PANEL='#19251f'; GREEN='#55e6a1'; FG='#e6f0ea'; MUTED='#a1b5a8'; AMBER='#ffc374'
class App:
    @staticmethod
    def matches(r,v,allrows):
        if r['archived']:return v=='Archived'
        req,inc,hand,need=core.calc(r)
        return {'Overview':True,'All components':True,'Archived':False,'Shared components':len(r['allocations'])>1,'To purchase':need is not None and need>0,'Awaiting shipment / delivery':inc is not None and inc>0,'Already purchased':(r['purchased'] or 0)>0,'Received / owned':(r['received'] or 0)>0,'Needs verification':core.review(r) or bool(core.duplicates(r,allrows))}[v]
    def editor(self,r=None,rev=0):
        r=dict(r or (core.blank()|{'allocations':{self.store.categories()[0]:None}}));w=tk.Toplevel(self.root);w.title('Edit component' if rev else 'New component');w.geometry('820x735');w.minsize(690,610);w.configure(bg=BG);w.transient(self.root);w.grab_set();box=ttk.Frame(w,padding=14);box.pack(fill='both',expand=True);box.columnconfigure(1,weight=1);box.columnconfigure(3,weight=1);vars={}
        fields=[('Name','name'),('Model / SKU','model'),('Unit','unit'),('Item type','kind'),('Purchased total','purchased'),('Received total','received'),('Used / installed','used'),('Total paid USD','paid'),('Supplier','supplier'),('Product URL','url'),('Order date','orderedDate'),('Expected delivery','eta'),('Storage location','location'),('Engineering status','stage')]
        for i,(label,k) in enumerate(fields):
            rr=i//2;cc=(i%2)*2;ttk.Label(box,text=label).grid(row=rr,column=cc,sticky='w',pady=5,padx=(0,6));v=tk.StringVar(value='' if r[k] is None else str(r[k]));vars[k]=v
            if k in ('kind','stage'):e=ttk.Combobox(box,textvariable=v,state='readonly',values=['consumable','reusable'] if k=='kind' else ['Unverified','Planned','Untested','Verified','Tested','Approved','Installed'])
            else:e=ttk.Entry(box,textvariable=v)
            e.grid(row=rr,column=cc+1,sticky='ew',pady=5,padx=(0,12))
        ttk.Label(box,text='Blank numeric fields = unknown. Enter 0 only if confirmed. Dates: YYYY-MM-DD.').grid(row=7,column=0,columnspan=4,sticky='w',pady=5)
        a=ttk.Labelframe(box,text='Project allocations — total lifetime requirement',padding=8);a.grid(row=8,column=0,columnspan=4,sticky='nsew',pady=5);a.columnconfigure(0,weight=1);a.rowconfigure(0,weight=1);box.rowconfigure(8,weight=1)
        al=ttk.Treeview(a,columns=('project','qty'),show='headings',height=4);al.heading('project',text='Division');al.heading('qty',text='Quantity');al.column('project',width=400);al.column('qty',width=100);al.grid(row=0,column=0,sticky='nsew');sb=ttk.Scrollbar(a,orient='vertical',command=al.yview);sb.grid(row=0,column=1,sticky='ns');al.configure(yscrollcommand=sb.set);alloc=dict(r['allocations']);pv=tk.StringVar();qv=tk.StringVar();controls=ttk.Frame(a);controls.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(5,0));pbox=ttk.Combobox(controls,textvariable=pv,width=29,values=self.pbox['values'][1:]);pbox.pack(side='left');ttk.Entry(controls,textvariable=qv,width=10).pack(side='left',padx=5)
        def alrefresh():
            al.delete(*al.get_children())
            for p,q in alloc.items():al.insert('','end',values=(p,core.fmt(q)))
        def number(s):
            if not s.strip():return None
            v=float(s); 
            if not core.known(v):raise ValueError('Quantities and prices must be nonnegative finite numbers.')
            return v
        def put():
            try:
                p=pv.get().strip();
                if not p or len(p)>60 or p.casefold()=='all divisions' or '=' in p:raise ValueError('Enter a project division.')
                alloc[p]=number(qv.get());alrefresh();pv.set('');qv.set('')
            except ValueError as e:mb.showerror('Allocation',str(e),parent=w)
        def remove():
            s=al.selection()
            if s:alloc.pop(al.item(s[0])['values'][0],None);alrefresh()
        def select(e):
            s=al.selection()
            if s:p=al.item(s[0])['values'][0];pv.set(p);qv.set('' if alloc[p] is None else str(alloc[p]))
        al.bind('<<TreeviewSelect>>',select);ttk.Button(controls,text='Add / update',command=put).pack(side='left');ttk.Button(controls,text='Remove',command=remove).pack(side='left',padx=5);alrefresh()
        ttk.Label(box,text='Notes').grid(row=9,column=0,sticky='w');notes=tk.Text(box,height=4,bg=PANEL,fg=FG,insertbackground=FG,wrap='word',font=('Segoe UI',10));notes.grid(row=10,column=0,columnspan=4,sticky='ew');notes.insert('1.0',r['notes']);buttons=ttk.Frame(box);buttons.grid(row=11,column=0,columnspan=4,sticky='ew',pady=10)
        def save(archive=None):
            try:
                if pv.get().strip() and (pv.get().strip() not in alloc or number(qv.get())!=alloc[pv.get().strip()]):raise ValueError('Click Add / update to commit the project allocation first.')
                new=dict(r);new.update({k:number(v.get()) if k in core.NUM else v.get().strip() for k,v in vars.items()});new['notes']=notes.get('1.0','end-1c');new['allocations']=alloc
                if archive is not None:new['archived']=archive
                core.validate(new);d=core.duplicates(new,self.store.rows());
                if d and not mb.askyesno('Possible duplicate','Matching existing record(s): '+', '.join(x['name'] for x in d)+'\nSave as separate item anyway?',parent=w):return
                self.store.save(new,rev);w.destroy();self.refresh()
            except (ValueError,OSError,core.sqlite3.Error) as e:mb.showerror('Could not save',str(e),parent=w)
        ttk.Button(buttons,text='Save component',style='Accent.TButton',command=save).pack(side='right');ttk.Button(buttons,text='Cancel',command=w.destroy).pack(side='right',padx=6)
        if rev:ttk.Button(buttons,text='Restore' if r['archived'] else 'Archive',command=lambda:save(not r['archived']) if mb.askyesno('Confirm','Change archived status? Spending history is retained.',parent=w) else None).pack(side='left')
    def csv(self):
        p=fd.asksaveasfilename(defaultextension='.csv',initialfile='PIMS-inventory.csv',filetypes=[('CSV','*.csv')]);
        if p:self.action(lambda:self.store.csv(p),'CSV exported.')
    def snapshot(self):
        p=fd.asksaveasfilename(defaultextension='.json',initialfile='PIMS-phone-snapshot.json',filetypes=[('Inventory snapshot','*.json')]);
        if p:self.action(lambda:Path(p).write_text(json.dumps(self.store.snapshot(),ensure_ascii=False,indent=2),encoding='utf-8'),'Snapshot exported. Copy to your phone using USB file transfer. A compatible phone app is required.')
    def merge(self):
        p=fd.askopenfilename(filetypes=[('Inventory change file','*.json')]);
        if not p:return
        try:
            if Path(p).stat().st_size>20_000_000:raise ValueError('File too large.')
            pkg=json.loads(Path(p).read_text(encoding='utf-8-sig'))
            def decide(pc,phone):
                # Full record comparison; do not silently discard either version.
                w=tk.Toplevel(self.root);w.title('Sync conflict — compare versions');w.geometry('850x650');w.configure(bg=BG);w.transient(self.root);w.grab_set();choice=['cancel'];f=ttk.Frame(w,padding=12);f.pack(fill='both',expand=True);ttk.Label(f,text='Both devices changed this component. Choose which complete record to retain.').pack(anchor='w');pan=ttk.Frame(f);pan.pack(fill='both',expand=True)
                for label,obj in [('PC version',pc),('Phone version',phone)]:
                    sub=ttk.Frame(pan);sub.pack(side='left',fill='both',expand=True,padx=4);ttk.Label(sub,text=label).pack(anchor='w');t=tk.Text(sub,width=40,bg=PANEL,fg=FG,wrap='word');t.pack(fill='both',expand=True);t.insert('1.0',json.dumps(obj,indent=2,ensure_ascii=False));t.configure(state='disabled')
                def done(c):choice[0]=c;w.destroy()
                for label,c in [('Keep PC','pc'),('Keep phone','phone'),('Cancel entire import','cancel')]:ttk.Button(f,text=label,command=lambda c=c:done(c)).pack(side='left',padx=5,pady=7)
                self.root.wait_window(w);return choice[0]
            result=self.store.merge(pkg,decide)
            if result is not None:
                n,s,c=result;self.refresh();mb.showinfo('Import complete',f'{n} applied, {s} already identical, {len(c)} retained PC versions. Export a fresh snapshot to return to phone.')
        except Exception as e:mb.showerror('Import failed',str(e))
    def backup(self):
        try:p,w=self.store.backup();mb.showinfo('Backup',str(p)+(f'\nBackup warning: {w}' if w else ''))
        except Exception as e:mb.showerror('Backup failed',str(e))
    def action(self,fn,msg):
        try:fn();mb.showinfo('Inventory',msg)
        except Exception as e:mb.showerror('Inventory',str(e))
