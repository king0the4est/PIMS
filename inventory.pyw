import os
"""PIMS 1.1 preview — native canvas HUD, existing database and editor."""
import tkinter as tk
from tkinter import ttk, messagebox as mb, simpledialog, filedialog as fd
from pathlib import Path
import traceback, math, shutil, sys
import core, legacy_ui as old, quick, direct_sync, customization, wifi_sync, portable_backup, portable_restore
from paths import ROOT, DATA_ROOT
from PIL import Image, ImageTk
BG='#050c11'; PANEL='#0c1920'; FG='#e4f4f2'; MUTED='#93aeb3'; GREEN='#39edb3'; CYAN='#6fd5e9'; RED='#ff777d'; AMBER='#ffc36a'; BORDER='#285054'
old.BG=BG;old.PANEL=PANEL;old.FG=FG;old.MUTED=MUTED;old.GREEN=GREEN;old.AMBER=AMBER
TABS=[('To purchase','NEED TO PURCHASE',RED,'cart'),('Already purchased','PURCHASED',CYAN,'check'),('Awaiting shipment / delivery','AWAITING DELIVERY',AMBER,'truck'),('Received / owned','RECEIVED / OWNED',GREEN,'cube')]
EXTRA=[('All components','ALL ITEMS',GREEN),('Shared components','SHARED',CYAN),('Needs verification','VERIFY',AMBER),('Archived','ARCHIVED',MUTED)]
ORDER=['All divisions']
SHORT={'All divisions':'ALL SYSTEMS'}
ICONS=['cube']
def mix(a,b,t):
 a=a.lstrip('#');b=b.lstrip('#');return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (0,2,4))
def pts(x,y,w,h,k=9):return [x+k,y,x+w-k,y,x+w,y+k,x+w,y+h-k,x+w-k,y+h,x+k,y+h,x,y+h-k,x,y+k]
def panel(c,x,y,w,h,edge=BORDER,active=False,top=PANEL,bottom='#081218',tag=None):
 if w<4 or h<4:return
 k=min(10,w/4,h/4); tags=(tag,) if tag else ()
 if active:c.create_polygon(pts(x-2,y-2,w+4,h+4,k),fill=mix(BG,edge,.25),outline=mix(BG,edge,.50),tags=tags)
 c.create_polygon(pts(x,y,w,h,k),fill=bottom,outline='',tags=tags)
 for i in range(12):
  yy=y+1+i*(h-2)/12;yy2=y+1+(i+1)*(h-2)/12
  inset=max(1,k-min(yy-y,y+h-yy2));c.create_rectangle(x+inset,yy,x+w-inset,yy2,fill=mix(top,bottom,i/11),outline='',tags=tags)
 c.create_polygon(pts(x,y,w,h,k),fill='',outline=edge,width=1,tags=tags)
 c.create_line(x+k+3,y+1,x+min(w-k-3,74),y+1,fill=mix(edge,GREEN,.25),width=1,tags=tags)
def txt(c,x,y,s,size=10,color=FG,bold=False,anchor='nw',width=None,tag=None):
 opts=dict(text=s,font=('Segoe UI',-int(size),'bold' if bold else 'normal'),fill=color,anchor=anchor,tags=(tag,) if tag else ())
 if width:opts['width']=max(10,int(width))
 return c.create_text(x,y,**opts)
def icon(c,x,y,k,col=GREEN,s=22,tag=None):
 # compact vector icons, not product photos
 t=(tag,) if tag else ();z=s/24
 def line(*a):c.create_line(*[v*z+(x if i%2==0 else y) for i,v in enumerate(a)],fill=col,width=max(1,1.6*z),joinstyle='round',capstyle='round',tags=t)
 def rect(a,b,d,e):c.create_rectangle(x+a*z,y+b*z,x+d*z,y+e*z,outline=col,width=max(1,1.5*z),tags=t)
 def oval(a,b,d,e):c.create_oval(x+a*z,y+b*z,x+d*z,y+e*z,outline=col,width=max(1,1.5*z),tags=t)
 if k=='cart':line(1,3,4,3,7,17,20,17);line(5,6,23,6,20,14,7,14);oval(7,19,11,23);oval(17,19,21,23)
 elif k=='truck':rect(1,5,15,17);line(15,8,20,8,23,13,23,17,15,17);oval(4,16,9,21);oval(17,16,22,21)
 elif k=='check':oval(2,2,22,22);line(7,12,10,15,17,8)
 elif k=='cube':line(12,1,22,6,22,18,12,23,2,18,2,6,12,1);line(2,6,12,11,22,6);line(12,11,12,23)
 elif k=='chip':rect(5,5,19,19);rect(9,9,15,15);[(line(i,1,i,5),line(i,19,i,23),line(1,i,5,i),line(19,i,23,i)) for i in (7,12,17)]
 elif k=='eye':oval(1,4,23,20);oval(8,8,16,16);line(12,1,12,4);line(12,20,12,23)
 elif k=='head':line(5,4,12,1,19,4,22,10,19,19,15,23,9,23,5,19,2,10,5,4);line(6,10,10,11);line(14,11,18,10);line(9,17,15,17)
 elif k=='bolt':line(14,1,4,14,11,14,9,23,21,9,14,9,14,1)
 elif k=='gear':oval(3,3,21,21);oval(8,8,16,16);[(line(12+9*math.cos(a),12+9*math.sin(a),12+12*math.cos(a),12+12*math.sin(a))) for a in [i*math.pi/4 for i in range(8)]]
 elif k=='tool':line(3,21,14,10,13,5,17,1,17,6,21,7,23,3,23,10,19,14,15,14,7,23,3,21)
 else:rect(4,4,20,20);line(7,8,17,8);line(7,12,17,12);line(7,16,14,16)
class App(old.App):
 def __init__(self,root,store):
  self.test_mode=os.environ.get('PIMS_B2_TEST')=='1'
  self.root=root;self.store=store;root.title('PIMS / Inventory Management System 1.3.0 B5');root.geometry('1560x900');root.minsize(1080,650);root.configure(bg=BG)
  # Branding loaded after widget initialization.
  st=ttk.Style();st.theme_use('clam');st.configure('.',background=BG,foreground=FG,fieldbackground=PANEL,font=('Segoe UI',10));st.configure('TButton',background=PANEL,foreground=FG,padding=(8,5),bordercolor=BORDER);st.map('TButton',background=[('active','#174139')]);st.configure('Accent.TButton',background='#126345',foreground=FG);st.configure('TEntry',fieldbackground=PANEL,foreground=FG,insertcolor=FG,bordercolor=BORDER);st.configure('TCombobox',fieldbackground=PANEL,foreground=FG,arrowcolor=GREEN,bordercolor=BORDER);st.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',FG)]);st.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=28);st.configure('Treeview.Heading',background='#193239',foreground=FG);st.map('Treeview',background=[('selected','#176640')]);st.configure('TScrollbar',background='#25413f',troughcolor=BG,arrowcolor=GREEN,bordercolor=BG);st.configure('TLabelframe',background=BG,foreground=FG);st.configure('TLabelframe.Label',foreground=GREEN,background=BG)
  root.option_add('*TCombobox*Listbox.background',PANEL);root.option_add('*TCombobox*Listbox.foreground',FG)
  self.project=tk.StringVar(value='All divisions');self.view=tk.StringVar(value='All components');self.q=tk.StringVar();self.sort=tk.StringVar(value='Name A–Z');self.mode=tk.StringVar(value='Cards');self.load_branding();self.pbox=ttk.Combobox(root,textvariable=self.project,state='readonly')
  self.shell=tk.Canvas(root,bg=BG,highlightthickness=0);self.shell.pack(fill='both',expand=True)
  self.entry=ttk.Entry(self.shell,textvariable=self.q);self.sortbox=ttk.Combobox(self.shell,textvariable=self.sort,values=['Name A–Z','Name Z–A','Paid high–low','Shared first'],state='readonly');self.modebox=ttk.Combobox(self.shell,textvariable=self.mode,values=['Cards','List'],state='readonly')
  self.cards=tk.Canvas(self.shell,bg=BG,highlightthickness=0,yscrollincrement=28);self.scroll=ttk.Scrollbar(self.shell,orient='vertical',command=self.cards.yview);self.cards.configure(yscrollcommand=self.scroll.set)
  self.menu=tk.Menu(root,tearoff=False,bg=PANEL,fg=FG,activebackground='#176640',activeforeground=FG)
  for name,fn in [('Pair phone (Wi-Fi)',lambda:self.phone_action(lambda:wifi_sync.gui(self,pairing=True))),('Sync phone (Wi-Fi)',lambda:self.phone_action(lambda:wifi_sync.gui(self))),('Reset Wi-Fi pairing',lambda:self.phone_action(lambda:wifi_sync.reset(self))),('Set Wi-Fi PC address',lambda:self.phone_action(lambda:wifi_sync.set_address(self))),('Sync phone (USB)',lambda:self.phone_action(lambda:direct_sync.gui(self))),('Set budget target',self.set_budget),('Export CSV',self.csv),('Export phone snapshot',lambda:self.phone_action(self.snapshot)),('Import phone changes',lambda:self.phone_action(self.merge)),('Backup now (database only)',self.backup),('Create complete backup...',lambda:portable_backup.gui_create(self)),('Verify backup file...',lambda:portable_backup.gui_verify(self)),('Restore complete backup...',lambda:portable_restore.gui_restore(self)),('Customize project and categories',lambda:customization.open_settings(self)),('Locate ADB',lambda:self.phone_action(self.locate_adb))]:self.menu.add_command(label=name,command=fn)
  self.job=None;self.photos={};self.initial=True;self.shell.bind('<Configure>',self.schedule);self.cards.bind('<MouseWheel>',self.wheel);self.cards.bind('<Button-4>',self.wheel);self.cards.bind('<Button-5>',self.wheel);root.bind('<Control-f>',lambda e:self.entry.focus_set());root.bind('<Control-n>',lambda e:self.editor());root.bind('<F5>',lambda e:self.refresh())
  for var in (self.project,self.view,self.q,self.sort,self.mode):var.trace_add('write',self.changed)
  self.refresh()
 def phone_action(self,fn):
  if self.test_mode:
   mb.showinfo('Isolated test inventory','Phone connections and imports are disabled in this isolated test profile. Open normal PIMS for synchronization.',parent=self.root);return
  return fn()
 def schedule(self,e=None):
  if self.job:self.root.after_cancel(self.job)
  self.job=self.root.after(35,self.draw)
 def changed(self,*_):
  self.cards.yview_moveto(0);self.refresh()
 def open_view(self,v):self.view.set(v)
 def wheel(self,e):self.cards.yview_scroll(-1 if getattr(e,'num',0)==4 or getattr(e,'delta',0)>0 else 1,'units');return 'break'
 def budget(self):
  row=self.store.db.execute("SELECT value FROM meta WHERE key='hud_budget'").fetchone()
  try:return float(row[0]) if row else None
  except ValueError:return None
 def set_budget(self):
  v=simpledialog.askfloat('Project budget','Enter project budget in USD (0 clears target).',initialvalue=self.budget() or 0,minvalue=0,maxvalue=1e9,parent=self.root)
  if v is None:return
  with self.store.db:
   if v:self.store.db.execute("INSERT OR REPLACE INTO meta VALUES ('hud_budget',?)",(str(v),))
   else:self.store.db.execute("DELETE FROM meta WHERE key='hud_budget'")
  self.refresh()
 def refresh(self):
  self.data=self.store.records();self.rows=[x['data'] for x in self.data.values()];self.active=[r for r in self.rows if not r['archived']];self.divs=ORDER+self.store.categories();self.pbox['values']=self.divs
  p=self.project.get();v=self.view.get();q=self.q.get().casefold().strip();self.scoped=[r for r in self.rows if p=='All divisions' or p in r['allocations']];self.filtered=[r for r in self.scoped if self.matches(r,v,self.rows) and (not q or q in ' '.join([r[k] for k in ('name','model','supplier','location','notes')]+list(r['allocations'])).casefold())];s=self.sort.get();self.filtered.sort(key=lambda r: (-(r['paid'] if r['paid'] is not None else -1),r['name'].casefold()) if s=='Paid high–low' else (-len(r['allocations']),r['name'].casefold()) if s=='Shared first' else r['name'].casefold(),reverse=s=='Name Z–A');self.schedule()
 def hit(self,c,tag,fn):
  c.tag_bind(tag,'<Button-1>',lambda e:fn());c.tag_bind(tag,'<Enter>',lambda e:c.configure(cursor='hand2'));c.tag_bind(tag,'<Leave>',lambda e:c.configure(cursor=''))
 def button(self,c,x,y,w,h,label,fn,color=GREEN,active=False,kind=None,tag=None,size=12):
  tag=tag or f'b{len(c.find_all())}';panel(c,x,y,w,h,edge=color if active else mix(BORDER,color,.58),active=active,top=mix(PANEL,color,.25 if active else .10),bottom=mix(BG,color,.08 if active else .02),tag=tag)
  if kind:icon(c,x+9,y+(h-20)/2,kind,color,20,tag);txt(c,x+35,y+h/2,label,size,color,True,'w',width=w-40,tag=tag)
  else:txt(c,x+w/2,y+h/2,label,size,color,True,'center',width=w-10,tag=tag)
  self.hit(c,tag,fn)
 def meter(self,c,x,y,w,ratio,color=GREEN):
  c.create_rectangle(x,y,x+w,y+7,fill='#192e34',outline='#2c474c')
  if ratio is not None and ratio>0:
   end=x+max(1,min(1,ratio)*w);c.create_rectangle(x,y,end,y+7,fill=mix(color,BG,.45),outline='');c.create_rectangle(x,y+2,end,y+5,fill=color,outline='')
 def draw(self):
  self.job=None;c=self.shell;W=c.winfo_width();H=c.winfo_height()
  if W<400 or H<300:return
  c.delete('all');m=12;left=210 if W>=1400 else 183;right=278 if W>=1400 else 223;mx=left+2*m;rx=W-right-m;mw=rx-m-mx;top=189;bottom=H-40
  # Header, circuit accents and the approved artwork (no generated replacement).
  panel(c,m,8,W-2*m,83,edge='#226359',top='#102329',bottom='#071216');c.create_image(m+8,49,image=self.logo,anchor='w');tx=m+235;txt(c,tx,20,'INVENTORY MANAGEMENT SYSTEM',24 if W>=1350 else 19,FG,True);txt(c,tx,52,self.brand['name'].upper()+'  /  '+self.brand['tagline'],12,GREEN,True,width=max(100,W-520))
  c.create_line(tx,76,tx+min(350,W/4),76,tx+min(350,W/4)+13,70,W-278,70,fill='#1c7964',width=2)
  self.button(c,W-263,56,110,27,'PAIR PHONE / WI-FI',lambda:self.phone_action(lambda:wifi_sync.gui(self,pairing=True)),CYAN,size=10)
  self.button(c,W-146,56,123,27,'SYNC PHONE / WI-FI',lambda:self.phone_action(lambda:wifi_sync.gui(self)),GREEN,True,size=10)
  self.button(c,W-263,21,100,33,'TOOLS  ▾',lambda:self.menu.tk_popup(self.root.winfo_pointerx(),self.root.winfo_pointery()),CYAN,size=12)
  self.button(c,W-151,21,128,33,'+ COMPONENT',self.editor,GREEN,True,size=12)
  # Live metrics, not illustrative numbers.
  spent=sum(r['paid'] or 0 for r in self.rows);budget=self.budget();known=[r for r in self.active if core.calc(r)[0] is not None and r['received'] is not None];covered=sum(r['received']>=core.calc(r)[0] for r in known);verify=sum(self.matches(r,'Needs verification',self.rows) for r in self.active)
  stats=[('RECORDED SPENDING',f'${spent:,.2f}',GREEN,spent/budget if budget else None, f'Budget ${budget:,.0f}' if budget else 'Budget not set'),('REQUIREMENTS COVERED',f'{covered} / {len(known)}' if known else 'Unknown',GREEN,covered/len(known) if known else None,'Verified component types'),('ACTIVE COMPONENT TYPES',str(len(self.active)),CYAN,None,'One master inventory'),('NEEDS VERIFICATION',str(verify),AMBER,None,'Unconfirmed records')];sw=(W-2*m-3*8)/4
  for i,(label,val,col,ratio,sub) in enumerate(stats):
   x=m+i*(sw+8);panel(c,x,100,sw,76,edge=mix(BORDER,col,.26));icon(c,x+10,111,['cube','check','chip','eye'][i],col,25);txt(c,x+43,110,label,11,MUTED,True);txt(c,x+43,125,val,23,col,True);txt(c,x+sw-10,143,sub,10,MUTED,False,'se',width=sw*.49);self.meter(c,x+12,162,sw-24,ratio,col) if i<2 else c.create_line(x+12,165,x+sw-12,165,fill=mix(BORDER,col,.40))
  # Left column; adapt row height to the window, scroll custom divisions by using a selector.
  panel(c,m,top,left,bottom-top,edge='#28675e');txt(c,m+12,top+12,'PROJECT DIVISIONS',14,FG,True);c.create_line(m+12,top+34,m+left-20,top+34,fill='#23665b');
  rowh=max(23,min(43,(bottom-top-83)//max(1,len(self.divs))))
  visible=max(1,int((bottom-top-83)//(rowh+3)));display=self.divs[:visible]
  for i,d in enumerate(display):
   y=top+43+i*(rowh+3);n=sum(d=='All divisions' or d in r['allocations'] for r in self.active);selected=d==self.project.get();tag=f'div{i}';panel(c,m+7,y,left-14,rowh,edge=GREEN if selected else '#285054',active=selected,top='#174b40' if selected else '#102329',tag=tag);icon(c,m+15,y+(rowh-19)/2,ICONS[i] if i<len(ICONS) else 'cube',GREEN if selected else CYAN,19,tag);txt(c,m+40,y+rowh/2,SHORT.get(d,d.upper()),11,FG,True,'w',left-71,tag);txt(c,m+left-16,y+rowh/2,str(n),11,GREEN if selected else MUTED,True,'e',tag=tag);self.hit(c,tag,lambda d=d:self.project.set(d))
  # Project selector always allows access to any extra divisions.
  if not hasattr(self,'divbox'):self.divbox=ttk.Combobox(self.shell,textvariable=self.project,state='readonly')
  self.divbox['values']=self.divs;c.create_window(m+8,bottom-34,anchor='nw',width=left-16,height=25,window=self.divbox)
  # Status tabs.
  tw=(mw-3*7)/4
  for i,(v,label,col,kind) in enumerate(TABS):
   n=sum(self.matches(r,v,self.rows) for r in self.scoped);self.button(c,mx+i*(tw+7),top,tw,50,f'{label} ({n})',lambda v=v:self.open_view(v),col,self.view.get()==v,kind,size=11 if W>=1400 else 10)
  ew=(mw-3*6)/4
  for i,(v,label,col) in enumerate(EXTRA):
   n=sum(self.matches(r,v,self.rows) for r in self.scoped);self.button(c,mx+i*(ew+6),top+58,ew,29,f'{label} ({n})',lambda v=v:self.open_view(v),col,self.view.get()==v,size=11)
  hy=top+99;c.create_polygon(mx,hy+16,mx+7,hy,mx+13,hy,mx+6,hy+16,fill=GREEN,outline='');txt(c,mx+20,hy,self.project.get().upper()+'  /  '+self.view.get().upper(),15,FG,True,width=mw-20)
  yy=hy+32;txt(c,mx,yy+5,'SEARCH',11,CYAN,True);c.create_window(mx+63,yy,anchor='nw',width=max(90,mw-63-249),height=28,window=self.entry);self.button(c,mx+mw-180-60,yy,48,28,'CLEAR',lambda:self.q.set(''),MUTED,size=10);c.create_window(mx+mw-182,yy,anchor='nw',width=105,height=28,window=self.sortbox);c.create_window(mx+mw-71,yy,anchor='nw',width=71,height=28,window=self.modebox)
  txt(c,mx,yy+36,f'{len(self.filtered)} COMPONENT TYPES  /  Views overlap; quantities are global.',10,MUTED);card_y=yy+55;cw=mw-13;ch=max(100,bottom-card_y);c.create_window(mx,card_y,anchor='nw',width=cw,height=ch,window=self.cards);c.create_window(mx+cw+2,card_y,anchor='nw',width=11,height=ch,window=self.scroll);self.draw_cards(cw,ch)
  self.draw_right(c,rx,top,right,bottom-top)
  # Futuristic lower rail.
  fy=H-27;c.create_line(m,fy,m+left,fy,m+left+12,fy+10,W-m-left-12,fy+10,W-m-left,fy,W-m,fy,fill='#256d61',width=1);c.create_line(m,fy+5,m+left-8,fy+5,fill=GREEN,width=2);c.create_line(W-m-left+8,fy+5,W-m,fy+5,fill=GREEN,width=2);txt(c,W/2,fy+3,'OFFLINE • LOCAL SQLITE • PIMS 1.3.0 B5',11,GREEN,True,'center')
 def draw_right(self,c,x,y,w,h):
  # Optional custom project emblem.
  bh=136;panel(c,x,y,w,bh,edge='#278e72',top='#11352e',bottom='#07151b');c.create_image(x+9,y+8,image=self.face,anchor='nw');txt(c,x+139,y+25,'PROJECT',12,MUTED,True);txt(c,x+139,y+43,self.brand['name'],15,GREEN,True,width=w-145);txt(c,x+139,y+70,'INVENTORY',11,FG,True,width=w-145);c.create_line(x+139,y+112,x+w-12,y+112,fill=GREEN,width=2)
  cy=y+bh+9;available=h-bh-9;ph=max(85,int((available-62)/2));
  for title,view,col,kind in [('SHOPPING LIST','To purchase',RED,'cart'),('DELIVERIES','Awaiting shipment / delivery',AMBER,'truck')]:
   items=[r for r in self.active if self.matches(r,view,self.rows)];panel(c,x,cy,w,ph,edge=mix(BORDER,col,.28));tag='side'+kind;icon(c,x+10,cy+10,kind,col,22,tag);txt(c,x+40,cy+11,f'{title} ({len(items)})',13,FG,True,tag=tag);txt(c,x+w-12,cy+12,'›',16,col,True,'ne',tag=tag);self.hit(c,tag,lambda v=view:(self.project.set('All divisions'),self.open_view(v)));c.create_line(x+9,cy+37,x+w-9,cy+37,fill=BORDER)
   show=max(0,min(4,(ph-47)//39));
   for i,r in enumerate(sorted(items,key=lambda r:(r['eta'] or '9999',r['name']))[:show]):
    yy=cy+43+i*39;c.create_oval(x+11,yy+4,x+17,yy+10,fill=col,outline='');name=r['name'];short=name if len(name)<34 else name[:31]+'…';txt(c,x+23,yy,short,11,FG,width=w-30);req,inc,hand,need=core.calc(r);txt(c,x+23,yy+17,('Buy '+core.fmt(need)+' '+r['unit']) if view=='To purchase' else f'{core.fmt(inc)} incoming  •  {r["eta"] or "ETA unknown"}',10,col,width=w-30)
   if not items:txt(c,x+12,cy+44,'No confirmed items.\nCheck Verify for unknowns.',11,MUTED,width=w-24)
   cy+=ph+8
  if y+h-cy>=42:
   panel(c,x,cy,w,y+h-cy,edge=BORDER);txt(c,x+11,cy+9,'DATA STATUS',11,GREEN,True);txt(c,x+11,cy+24,'Local records • ETAs not live',10,MUTED,width=w-22)
 def load_branding(self):
  self.brand=self.store.settings();self.logo=customization.preview(self.store.folder,'logo',(210,66));self.face=customization.preview(self.store.folder,'portrait',(120,120))
  # Application identity is fixed; project logo and emblem remain customizable.
  assets=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))/'assets'
  self.app_icons=[]
  try:
   with Image.open(assets/'pims.png', formats=['PNG']) as im:
    self.app_icons=[ImageTk.PhotoImage(im.resize((n,n),Image.Resampling.LANCZOS),master=self.root) for n in (64,48,32,24,16)]
  except (OSError,tk.TclError):
   # Never substitute a user project image for the application identity.
   self.app_icons=[tk.PhotoImage(master=self.root,width=32,height=32)]
   self.app_icons[0].put('#17242d',to=(0,0,32,32))
   self.app_icons[0].put('#1688db',to=(5,5,27,12))
   self.app_icons[0].put('#f4f4f4',to=(7,13,25,26))
  self.app_icon=self.app_icons[0];self.root.iconphoto(True,*self.app_icons)
  if sys.platform=='win32' and (assets/'pims.ico').is_file():
   try:
    self.root.iconbitmap(default=str(assets/'pims.ico'))
    self.root.iconbitmap(str(assets/'pims.ico'))
   except tk.TclError:pass
 def locate_adb(self):
  p=fd.askopenfilename(parent=self.root,title='Locate Android platform-tools adb.exe',filetypes=[('ADB executable','adb.exe adb'),('All files','*')])
  if not p:return
  if Path(p).name.lower() not in ('adb.exe','adb'):mb.showerror('ADB','Choose adb.exe from the SDK platform-tools directory.',parent=self.root);return
  DATA_ROOT.mkdir(parents=True,exist_ok=True);(DATA_ROOT/'adb-location.txt').write_text(str(Path(p).resolve()),encoding='utf-8');mb.showinfo('ADB','ADB location saved for this installation.',parent=self.root)
 def snapshot(self):
  path=fd.asksaveasfilename(parent=self.root,defaultextension='.zip',initialfile='PIMS-phone-inventory.zip',filetypes=[('Phone inventory bundle','*.zip')])
  if path:self.action(lambda:direct_sync.export(DATA_ROOT,path),'Inventory, settings and photographs exported. Import this ZIP on your phone.\n\n'+path)
 def mark_received(self,r,rev):
  inc=core.calc(r)[1]
  if not core.known(inc) or inc<=0:return self.quick_update(r,rev)
  amount=simpledialog.askfloat('Mark received',f'{r["name"]}\nOutstanding: {core.fmt(inc)} {r["unit"]}\nHow many arrived? (This delivery only)',initialvalue=inc,minvalue=0,maxvalue=inc,parent=self.root)
  if amount is None:return
  try:
   self.store.save(quick.received_update(r,amount),rev);self.refresh()
  except (ValueError,OSError,core.sqlite3.Error) as e:mb.showerror('Receipt not saved',str(e),parent=self.root)
 def quick_update(self,r,rev):
  w=tk.Toplevel(self.root);w.title('Quick Update');w.geometry('485x420');w.configure(bg=BG);w.transient(self.root);w.grab_set();f=ttk.Frame(w,padding=16);f.pack(fill='both',expand=True);f.columnconfigure(1,weight=1)
  ttk.Label(f,text=r['name'],wraplength=440,foreground=GREEN,font=('Segoe UI',13,'bold')).grid(row=0,column=0,columnspan=2,sticky='w',pady=(0,9))
  ttk.Label(f,text='Enter actual cumulative totals, not just this shipment. Blank means unknown.',wraplength=430).grid(row=1,column=0,columnspan=2,sticky='w',pady=(0,8))
  vars={};preview=tk.StringVar()
  for i,(key,label) in enumerate([('purchased','Purchased total'),('received','Received / owned total'),('used','Used / installed total')],2):
   ttk.Label(f,text=label).grid(row=i,column=0,sticky='w',pady=5);v=tk.StringVar(value='' if r[key] is None else str(r[key]));vars[key]=v;ttk.Entry(f,textvariable=v).grid(row=i,column=1,sticky='ew',padx=(12,0),pady=5)
  def proposed():
   nums=[None if not vars[k].get().strip() else float(vars[k].get()) for k in ('purchased','received','used')];return quick.totals_update(r,*nums)
  def update(*_):
   try:
    n=proposed();preview.set('STATUS: '+core.status(n).upper()+'\nOutstanding: '+core.fmt(core.calc(n)[1])+' '+r['unit'])
   except ValueError as e:preview.set(str(e))
  for v in vars.values():v.trace_add('write',update)
  ttk.Label(f,textvariable=preview,foreground=GREEN,wraplength=430).grid(row=5,column=0,columnspan=2,sticky='w',pady=12)
  ttk.Label(f,text='For a new order, update Purchased total. For a delivery, update Received total. Engineering verification is separate.',wraplength=430).grid(row=6,column=0,columnspan=2,sticky='w',pady=(0,8))
  def save():
   try:self.store.save(proposed(),rev);w.destroy();self.refresh()
   except (ValueError,OSError,core.sqlite3.Error) as e:mb.showerror('Update not saved',str(e),parent=w)
  ttk.Button(f,text='Save update',style='Accent.TButton',command=save).grid(row=7,column=1,sticky='e',pady=6);ttk.Button(f,text='Cancel',command=w.destroy).grid(row=7,column=0,sticky='w',pady=6);update()
 def photo(self,r):
  path=fd.askopenfilename(parent=self.root,title='Select component photograph',filetypes=[('Images','*.png *.gif *.jpg *.jpeg *.webp *.bmp')])
  if not path:return
  try:
   if Path(path).stat().st_size>15_000_000:raise ValueError('Photo must be under 15 MB.')
   with Image.open(path, formats=["PNG", "JPEG", "GIF", "WEBP", "BMP"]) as im:
    if im.width>5000 or im.height>5000:raise ValueError('Photo must be 5000 pixels or smaller on each side.')
    im=im.convert('RGBA');im.thumbnail((1200,1200));folder=self.store.folder/'photos';folder.mkdir(exist_ok=True);ext='.png';dest=folder/(r['id']+ext);im.save(dest)
   other=folder/(r['id']+('.gif' if ext=='.png' else '.png'))
   if other.exists():other.unlink()
   self.photos.pop(r['id'],None);self.draw()
  except (OSError,tk.TclError,ValueError) as e:mb.showerror('Photo could not be added',str(e),parent=self.root)
 def art(self,c,x,y,r):
  folder=self.store.folder/'photos';rid=r['id']
  if rid not in self.photos:
   for ext in ('.png','.gif'):
    path=folder/(rid+ext)
    if path.exists():
     try:
      image=tk.PhotoImage(file=str(path));factor=max(1,math.ceil(max(image.width(),image.height())/61));self.photos[rid]=image.subsample(factor,factor);break
     except tk.TclError:pass
  if rid in self.photos:
   panel(c,x,y,65,65,edge='#285c5a');c.create_image(x+32,y+32,image=self.photos[rid]);return
  # schematic component illustration, selected from record type
  name=r['name'].lower();k='chip' if any(a in name for a in ('processor','chip','carrier','controller','nvme','microcontroller')) else 'eye' if any(a in name for a in ('camera','lidar','lepton')) else 'gear' if any(a in name for a in ('servo','motor','bearing','fan','heatsink')) else 'bolt' if any(a in name for a in ('power','wire','fuse','battery','switch','connector')) else 'tool' if r['kind']=='reusable' else 'cube'
  panel(c,x,y,65,65,edge='#285c5a',top='#17333a',bottom='#0b171f');c.create_line(x+5,y+51,x+20,y+51,x+29,y+60,x+58,y+60,fill='#23534c');icon(c,x+13,y+9,k,CYAN,39);txt(c,x+32,y+55,'SCHEMATIC',7,MUTED,False,'center')
 def draw_cards(self,w,h):
  c=self.cards;pos=c.yview()[0] if c.find_all() else 0;c.delete('all');cols=1 if self.mode.get()=='List' else max(1,min(4,int(w//225)));gap=8;ww=(w-gap*(cols-1))/cols;hh=146 if self.mode.get()=='List' else 239
  if not self.filtered:txt(c,w/2,55,'NO MATCHING COMPONENTS',16,MUTED,True,'center');c.configure(scrollregion=(0,0,w,h));return
  for i,r in enumerate(self.filtered):
   x=(i%cols)*(ww+gap)+1;y=(i//cols)*(hh+gap)+1;ww2=ww-2;req,inc,hand,need=core.calc(r);status=core.status(r);color=RED if status=='Purchase required' else AMBER if ('delivery' in status or 'verify' in status.lower() or 'verification' in status.lower()) else GREEN if 'Received' in status else CYAN;tag=f'card{i}';panel(c,x,y,ww2,hh,edge=mix(BORDER,color,.25),top='#172932',bottom='#0a151c');self.art(c,x+10,y+13,r);namew=ww2-94;txt(c,x+84,y+14,r['name'] if len(r['name'])<=56 else r['name'][:53]+'…',13,FG,True,width=namew);shared=len(r['allocations']);
   if hh>150:
    if shared>1:txt(c,x+ww2-10,y+83,f'◈ SHARED ({shared})',10,GREEN,True,'ne')
    else:txt(c,x+ww2-10,y+83,'COMPONENT',9,MUTED,False,'ne')
    model=r['model'] or 'Model not recorded';txt(c,x+11,y+100,model[:40],10,MUTED,width=ww2-22);txt(c,x+11,y+116,f'Qty  {core.fmt(r["received"])} / {core.fmt(req)} {r["unit"]}',11,FG,True,width=ww2-22);txt(c,x+ww2-11,y+132,'Paid  '+('Unknown' if r['paid'] is None else f'${r["paid"]:,.2f}'),11,FG,False,'ne');panel(c,x+10,y+146,ww2-20,25,edge=mix(BORDER,color,.65),top=mix(PANEL,color,.13),bottom=BG);txt(c,x+ww2/2,y+158,status.upper(),11,color,True,'center',ww2-25);self.button(c,x+10,y+178,ww2-88,23,'VIEW DETAILS  ›',lambda r=r:self.editor(r,self.data[r['id']]['rev']),CYAN,size=10);self.button(c,x+ww2-72,y+178,62,23,'PHOTO +',lambda r=r:self.photo(r),GREEN,size=10)
    if not r['archived']:
     bw=(ww2-25)/2;self.button(c,x+10,y+207,bw,24,'QUICK UPDATE',lambda r=r:self.quick_update(r,self.data[r['id']]['rev']),CYAN,size=10)
     if core.known(inc) and inc>0:self.button(c,x+15+bw,y+207,bw,24,'MARK RECEIVED',lambda r=r:self.mark_received(r,self.data[r['id']]['rev']),GREEN,True,size=10)
   else:
    txt(c,x+84,y+41,f'{r["model"] or "Model not recorded"}   •   Qty {core.fmt(r["received"])} / {core.fmt(req)} {r["unit"]}',11,MUTED,width=ww2-100);txt(c,x+84,y+64,'Paid '+('Unknown' if r['paid'] is None else f'${r["paid"]:,.2f}')+(f'    ◈ SHARED ({shared})' if shared>1 else ''),11,FG);txt(c,x+84,y+88,status.upper(),11,color,True);self.button(c,x+ww2-155,y+80,145,27,'VIEW DETAILS  ›',lambda r=r:self.editor(r,self.data[r['id']]['rev']),CYAN,size=10)
    if not r['archived']:
     self.button(c,x+ww2-155,y+112,145,25,'QUICK UPDATE',lambda r=r:self.quick_update(r,self.data[r['id']]['rev']),CYAN,size=10)
     if core.known(inc) and inc>0:self.button(c,x+ww2-310,y+112,145,25,'MARK RECEIVED',lambda r=r:self.mark_received(r,self.data[r['id']]['rev']),GREEN,True,size=10)
  height=math.ceil(len(self.filtered)/cols)*(hh+gap);c.configure(scrollregion=(0,0,w,max(h,height)));c.yview_moveto(pos)
def packaged_self_test(report):
 # The caller supplies an isolated data directory, never the user's live inventory.
 import os, tempfile, json, qrcode
 from cryptography.hazmat.primitives.asymmetric import ec
 from pathlib import Path
 report=Path(report)
 root=None;store=None
 try:
  import sqlite3, hashlib
  assert sqlite3.sqlite_version == '3.55.0', 'Unexpected packaged SQLite version'
  with sqlite3.connect(':memory:') as db:
   sqlite_id=db.execute('SELECT sqlite_source_id()').fetchone()[0]
  assert sqlite_id == '2026-12-07 14:18:39 c63252be05c68d554991a6c822b67595ea358916c16f2c27d1c611000e56a985'
  dll=ROOT/'sqlite3.dll'
  assert dll.is_file(), 'Packaged SQLite DLL missing'
  sqlite_sha=hashlib.sha256(dll.read_bytes()).hexdigest()
  assets=ROOT/'assets'
  with Image.open(assets/'pims.ico', formats=['ICO']) as im:
   assert (32,32) in im.ico.sizes()
  with Image.open(assets/'pims.png', formats=['PNG']) as im:
   im.verify()
  qrcode.make('PIMS self-test').convert('RGB')
  ec.generate_private_key(ec.SECP256R1())
  with tempfile.TemporaryDirectory(prefix='pims-selftest-') as tmp:
   root=tk.Tk();store=core.Store(Path(tmp)/'profile'/'data');app=App(root,store)
   root.update();app.draw();root.update()
   assert len(app.app_icons)==5 and not app.rows
   assert '1.3.0' in root.title()
   backup=Path(tmp)/'output'/'selftest.pimsbackup'
   backup.parent.mkdir()
   assert portable_backup.create(store,backup)['records']==0
   assert portable_backup.verify(backup)['files']==1
   old_id=store.inventory_id
   store.customize('Changed','Test',['General'])
   assert portable_restore.restore(store,backup,Path(tmp)/'recovery')
   assert store.settings()['name']=='My Project' and store.inventory_id!=old_id
   child=tk.Toplevel(root);child.update();child.destroy()
   store.db.close();store=None;root.destroy();root=None
  report.write_text('PASS: resources, QR, crypto, SQLite, Tk window and dialog, portable backup creation, verification and restoration\nSQLite version: '+sqlite3.sqlite_version+'\nSQLite source ID: '+sqlite_id+'\nSQLite DLL SHA-256: '+sqlite_sha,encoding='utf-8')
  return 0
 except Exception:
  report.write_text(traceback.format_exc(),encoding='utf-8')
  return 1
 finally:
  if store is not None:store.db.close()
  if root is not None:root.destroy()

if __name__=='__main__':
 if len(sys.argv)==3 and sys.argv[1]=='--packaged-self-test':
  sys.exit(packaged_self_test(sys.argv[2]))
 if sys.platform=='win32' and not getattr(sys,'frozen',False):
  try:
   import ctypes
   ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('org.pimsproject.inventory')
  except (AttributeError,OSError):pass
 root=tk.Tk()
 try:
  with portable_restore.profile_lock(DATA_ROOT):
   recovered=portable_restore.recover(DATA_ROOT)
   store=core.Store(DATA_ROOT/'data');app=App(root,store)
   if os.environ.get('PIMS_B2_TEST')=='1':root.title(root.title()+' — ISOLATED TEST INVENTORY')
   if recovered:mb.showwarning('Restore recovery','An interrupted restore was rolled back. The original inventory was recovered.',parent=root)
   root.mainloop();store.db.close()
 except Exception:
  err=traceback.format_exc()
  try:DATA_ROOT.mkdir(parents=True,exist_ok=True);(DATA_ROOT/'error.log').write_text(err,encoding='utf-8')
  except OSError:pass
  mb.showerror('PIMS Inventory',err)
