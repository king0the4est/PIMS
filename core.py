"""Local SQLite inventory. No network libraries or web server."""
import sqlite3, json, re, csv, uuid, os
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROJECTS=['General']
TEXT=['name','model','unit','supplier','url','orderedDate','eta','location','notes','stage','kind']
NUM=['purchased','received','used','paid']
def stamp(): return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
def dump(obj): return json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False)
def blank(): return dict(id=uuid.uuid4().hex,**{k:'' for k in TEXT},**{k:None for k in NUM},allocations={'General':None},archived=False)|{'unit':'pcs','kind':'consumable','stage':'Unverified'}
def known(v): return type(v) in (int,float) and 0<=v<=1e9
def validate(r):
    if not isinstance(r,dict) or not isinstance(r.get('id'),str) or not re.fullmatch('[A-Za-z0-9_-]{1,100}',r['id']): raise ValueError('Invalid record ID')
    for k in TEXT:
        if not isinstance(r.get(k),str) or len(r[k])>10000: raise ValueError('Invalid '+k)
    if not r['name'].strip() or not r['unit'].strip(): raise ValueError('Name and unit are required')
    if r['kind'] not in ('consumable','reusable'): raise ValueError('Invalid type')
    for k in NUM:
        if k not in r or (r[k] is not None and not known(r[k])): raise ValueError('Invalid '+k)
    if known(r['used']) and known(r['received']) and r['used']>r['received']: raise ValueError('Used exceeds received')
    a=r.get('allocations');
    if not isinstance(a,dict) or not a or any(not isinstance(k,str) or not k.strip() or len(k)>60 or k!=k.strip() or k.casefold()=='all divisions' or any(ch in k for ch in ('\n','\r','=')) or (v is not None and not known(v)) for k,v in a.items()): raise ValueError('Invalid project assignments')
    if type(r.get('archived')) is not bool: raise ValueError('Invalid archive flag')
    return r

def calc(r):
    a=list(r['allocations'].values()); req=(max(a) if r['kind']=='reusable' else sum(a)) if all(known(v) for v in a) else None
    p,rec,u=(r[k] for k in ('purchased','received','used'))
    inbound=max(0,p-rec) if known(p) and known(rec) else None
    onhand=max(0,rec-u) if known(rec) and known(u) else (rec if r['kind']=='reusable' and known(rec) else None)
    # Allocations represent total lifetime requirements, including installed/consumed stock.
    need=0 if known(req) and known(rec) and rec>=req else max(0,req-rec-inbound) if known(req) and known(rec) and known(inbound) else None
    return req,inbound,onhand,need

def status(r):
    req,inc,hand,need=calc(r)
    if r['archived']: return 'Archived'
    if need is not None and need>0:return 'Purchase required'
    if inc is not None and inc>0:return 'Awaiting delivery'
    if known(req) and known(r['received']) and r['received']>=req:return 'Received / covered'
    if known(r['received']) and r['received']>0:return 'Received / verify'
    if known(r['purchased']) and r['purchased']>0:return 'Purchased / verify'
    return 'Needs verification'
def norm(v): return re.sub('[^a-z0-9]','',v.lower())
def duplicates(r,rows): return [x for x in rows if x['id']!=r['id'] and not x['archived'] and any(norm(r[k]) and norm(r[k])==norm(x[k]) for k in ('name','model'))]
def review(r): return r['stage']=='Unverified' or any(v is None for v in (calc(r)[0],r['purchased'],r['received']))
def fmt(v): return '—' if v is None else f'{v:,.4f}'.rstrip('0').rstrip('.')
class Store:
    def __init__(self,folder):
        self.folder=Path(folder); self.folder.mkdir(parents=True,exist_ok=True); self.path=self.folder/'inventory.sqlite3'; self.db=sqlite3.connect(self.path); self.db.execute('PRAGMA busy_timeout=5000'); self.db.execute('CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, rev INTEGER NOT NULL, payload TEXT NOT NULL)'); self.db.execute('CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        with self.db:
            if not self.db.execute("SELECT value FROM meta WHERE key='inventory_id'").fetchone():
                self.db.execute('INSERT INTO meta VALUES (?,?)',('inventory_id',uuid.uuid4().hex))
    @property
    def inventory_id(self): return self.db.execute("SELECT value FROM meta WHERE key='inventory_id'").fetchone()[0]
    def records(self): return {i:{'rev':v,'data':json.loads(p)} for i,v,p in self.db.execute('SELECT id,rev,payload FROM records')}
    def rows(self):return [x['data'] for x in self.records().values()]
    def backup(self):
        name='inventory-'+stamp()+'.sqlite3'; folder=self.folder/'backups'; folder.mkdir(exist_ok=True); path=folder/name
        with closing(sqlite3.connect(path)) as dst:self.db.backup(dst)
        warning=''
        # Keep 60 local database snapshots.
        for p in sorted(folder.glob('inventory-*.sqlite3'))[:-60]:
            try:p.unlink()
            except OSError:pass
        return path,warning
    def save(self,r,expected):
        validate(r); self.backup()
        with self.db:
            self.db.execute('BEGIN IMMEDIATE'); old=self.db.execute('SELECT rev,payload FROM records WHERE id=?',(r['id'],)).fetchone(); rev=old[0] if old else 0
            if rev!=expected:raise ValueError('Record changed. Reopen the editor and try again.')
            if old and json.loads(old[1])==r:return
            self.db.execute('INSERT OR REPLACE INTO records VALUES (?,?,?)',(r['id'],rev+1,dump(r)))
    def settings(self):
        row=self.db.execute("SELECT value FROM meta WHERE key='customization'").fetchone()
        return json.loads(row[0]) if row else {'name':'My Project','tagline':'Inventory Management System','categories':['General']}
    def categories(self):
        return list(dict.fromkeys(self.settings()['categories']+sorted({p for r in self.rows() for p in r['allocations']})))
    def customize(self, name, tagline, categories, rename=None):
        name=name.strip();tagline=tagline.strip();categories=list(categories)
        if not name or len(name)>60 or len(tagline)>100:raise ValueError('Enter a name (1–60 characters) and tagline (up to 100).')
        if not categories or len(categories)>200 or len({c.casefold() for c in categories})!=len(categories) or any(not c.strip() or c!=c.strip() or len(c)>60 or c.casefold()=='all divisions' or any(ch in c for ch in ('\n','\r','=')) for c in categories):raise ValueError('Use 1–200 unique category names, up to 60 characters; no line breaks, equals signs or All divisions.')
        self.backup()
        with self.db:
            self.db.execute('BEGIN IMMEDIATE'); rows=self.records()
            for rid,entry in rows.items():
                r=entry['data'];a=r['allocations']
                if rename and rename[0] in a:
                    if rename[1] in a:raise ValueError('Both categories already assigned. Edit allocations first.')
                    a[rename[1]]=a.pop(rename[0]);validate(r)
                    self.db.execute('UPDATE records SET rev=?,payload=? WHERE id=?',(entry['rev']+1,dump(r),rid))
                if not set(a).issubset(categories):raise ValueError('Cannot remove an assigned category. Reassign its components first (including archived items).')
            self.db.execute("INSERT OR REPLACE INTO meta VALUES ('customization',?)",(dump(dict(name=name,tagline=tagline,categories=categories)),))
    def snapshot(self):return {'schema':2,'type':'pims-snapshot','inventory_id':self.inventory_id,'records':self.records(),'customization':self.settings()|{'categories':self.categories()}}
    def read_changes(self,pkg):
        if not isinstance(pkg,dict) or pkg.get('schema')!=2 or pkg.get('type')!='pims-changes' or pkg.get('inventory_id')!=self.inventory_id:raise ValueError('Not a change file for this inventory')
        c=pkg.get('changes');
        if not isinstance(c,dict) or len(c)>10000:raise ValueError('Invalid changes')
        for i,v in c.items():
            if not isinstance(v,dict) or type(v.get('base')) is not int or v['base']<0 or validate(v.get('data'))['id']!=i:raise ValueError('Invalid change')
        return c
    def merge(self,pkg,decide):
        changes=self.read_changes(pkg); state=self.records(); updates={}; conflicts=[]; unchanged=0
        for i,v in changes.items():
            old=state.get(i); rev=old['rev'] if old else 0
            if old and old['data']==v['data']:unchanged+=1;continue
            if rev!=v['base']:
                choice=decide(old['data'] if old else None,v['data'])
                if choice=='cancel':return None
                if choice!='phone':conflicts.append(i);continue
            updates[i]=(rev+1,v['data'])
        if updates:
            self.backup()
            with self.db:
                self.db.execute('BEGIN IMMEDIATE')
                if self.records()!=state:raise ValueError('Inventory changed during import. Retry.')
                for i,(rev,r) in updates.items():self.db.execute('INSERT OR REPLACE INTO records VALUES (?,?,?)',(i,rev,dump(r)))
        return len(updates),unchanged,conflicts
    def csv(self,path):
        def safe(v):
            if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')):return "'"+v
            return v
        with open(path,'w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f); w.writerow(['Component','Model','Projects (required)','Unit','Type','Required','Purchased','Received','Used','On hand','In transit','Buy more','Paid USD','Supplier','URL','Order date','ETA','Location','Engineering status','Notes','Archived'])
            for r in self.rows():
                req,inc,hand,need=calc(r);w.writerow([safe(x) for x in [r['name'],r['model'],'; '.join(f'{p}: {fmt(q)}' for p,q in r['allocations'].items()),r['unit'],r['kind'],req,r['purchased'],r['received'],r['used'],hand,inc,need,r['paid'],r['supplier'],r['url'],r['orderedDate'],r['eta'],r['location'],r['stage'],r['notes'],r['archived']]])
