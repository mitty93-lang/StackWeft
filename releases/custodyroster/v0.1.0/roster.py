"""Offline AI inventory service: reconcile pinned registrations and preserve review decisions."""
import argparse,datetime as dt,hashlib,json,re,sqlite3,sys
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
REPO='https://github.com/mitty93-lang/StackWeft/'
def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n'
def pin(h,n):
    if not isinstance(h,str) or not re.fullmatch('[a-f0-9]{'+str(n)+'}',h):raise ValueError('invalid digest')
    return h
def key(h):
    if not isinstance(h,str) or not re.fullmatch('[a-zA-Z0-9_.-]{1,100}',h):raise ValueError('invalid inventory key')
    return h
def day(s):
    d=dt.date.fromisoformat(s).isoformat()
    if d!=s:raise ValueError('date must be YYYY-MM-DD')
    return d
def read(path,digest):
    with path.open('rb') as f:b=f.read(8_000_001)
    if len(b)>8_000_000 or hashlib.sha256(b).hexdigest()!=pin(digest,64):raise ValueError('snapshot SHA-256 mismatch')
    def unique(pairs):
        q={}
        for k,v in pairs:
            if k in q:raise ValueError('duplicate JSON key')
            q[k]=v
        return q
    return json.loads(b,object_pairs_hook=unique)
def frozen_path(s,c):
    pre=REPO+'blob/'+c+'/'
    if not isinstance(s,str) or not s.startswith(pre): raise ValueError('model reference is not immutable')
    tail=s[len(pre):]
    if any(not x or x in ('.','..') or not re.fullmatch('[A-Za-z0-9_.-]+',x) for x in tail.split('/')): raise ValueError('invalid evidence path')
    return tail
def reconcile(reg,rel):
    if reg['attribution']!=CREDIT or rel['attribution']!=CREDIT:raise ValueError('inventory origin mismatch')
    idx={};out={}
    for r in rel['releases']:
        ident=r['zip']
        if ident in idx:raise ValueError('duplicate ZIP identity')
        idx[ident]=r
    for row in reg['models']:
        ident=key(row['id']);c=pin(row['release_commit'],40)
        if ident in out:raise ValueError('duplicate model identity')
        zip_=frozen_path(row['zip'],c)
        r=idx.get(zip_)
        wt=frozen_path(row['weights'],c);ev=frozen_path(row['evaluation'],c)
        if not r or r['commit']!=c or not wt.startswith(r['source']+'/') or not ev.startswith(r['source']+'/'):
            raise ValueError('model is not backed by this exact release archive: '+ident)
        recorded=row.get('archive_sha256')
        if recorded is not None and recorded!=r['sha256']:raise ValueError('archive identity mismatch')
        out[ident]={'release_commit':c,'weights_sha256':pin(row['weights_sha256'],64),'archive_sha256':pin(r['sha256'],64),
        'weights_path':wt,'evaluation_path':ev,'archive_path':zip_,'licence_recorded':row.get('weights_license'),'source_recorded':row.get('data_source')}
    return out

def connect(path):
    db=sqlite3.connect(path);db.execute('PRAGMA foreign_keys=ON')
    db.executescript("""CREATE TABLE IF NOT EXISTS snapshot(seq INTEGER PRIMARY KEY,commit_id TEXT UNIQUE NOT NULL,reg TEXT NOT NULL,rel TEXT NOT NULL,body TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS witness(snapshot TEXT NOT NULL REFERENCES snapshot(commit_id),model TEXT NOT NULL,state TEXT NOT NULL, PRIMARY KEY(snapshot,model));
    CREATE TABLE IF NOT EXISTS review(seq INTEGER PRIMARY KEY,commit_id TEXT NOT NULL REFERENCES snapshot(commit_id),model TEXT NOT NULL,wt TEXT NOT NULL,owner TEXT NOT NULL,
    on_date TEXT NOT NULL, due TEXT NOT NULL,decision TEXT NOT NULL,note TEXT NOT NULL,
    UNIQUE(commit_id,model,on_date));""")
    return db
def compare(a,b):return {'added':sorted(b.keys()-a.keys()),'absent_from_new_snapshot':sorted(a.keys()-b.keys()),'changed':sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]),'unchanged':sum(a[k]==b[k] for k in a.keys()&b.keys())}
def current(db):
    q=db.execute('SELECT commit_id,body FROM snapshot ORDER BY seq DESC LIMIT 2').fetchall()
    if not q:raise ValueError('no imported snapshot')
    return q[0][0],json.loads(q[0][1]),json.loads(q[1][1]) if len(q)>1 else {}
def ingest(db,c,reg,rel,rs,ls,expected):
    data=reconcile(read(reg,rs),read(rel,ls))
    with db:
        db.execute('BEGIN IMMEDIATE')
        existing=db.execute('SELECT reg,rel FROM snapshot WHERE commit_id=?',(c,)).fetchone()
        if existing:
            if existing!=(rs,ls):raise ValueError('changed bytes for imported commit')
            return {'changed':False,'replayed':True,'model_count':len(data),'commit':c}
        last=db.execute('SELECT commit_id,body FROM snapshot ORDER BY seq DESC LIMIT 1').fetchone()
        if (last[0] if last else 'none')!=expected:raise ValueError('stale expected snapshot')
        old=json.loads(last[1]) if last else {}
        db.execute('INSERT INTO snapshot(commit_id,reg,rel,body) VALUES(?,?,?,?)',(c,rs,ls,dump(data)))
    return {'changed':True,'replayed':False,'model_count':len(data),'commit':c,'diff':compare(old,data)}
def witness(db,c,root):
    root=root.resolve(strict=True)
    if not root.is_dir():raise ValueError('evidence root not a directory')
    with db:
        db.execute('BEGIN IMMEDIATE')
        x,items,_=current(db)
        if c!=x:raise ValueError('stale or unsupported witness scope')
        states={}
        for model,d in items.items():
            p=root
            state='missing'
            for part in d['weights_path'].split('/'):
                p=p/part
                if p.is_symlink():
                    state='unsafe_path';break
            else:
                if p.is_file():
                    h=hashlib.sha256()
                    with p.open('rb') as f:
                        for b in iter(lambda:f.read(65536),b''):h.update(b)
                    state='matched' if h.hexdigest()==d['weights_sha256'] else 'mismatch'
            states[model]=state
            db.execute('INSERT INTO witness VALUES(?,?,?) ON CONFLICT(snapshot,model) DO UPDATE SET state=excluded.state',(c,model,state))
    return {'commit':c,'counts':{name:sum(x==name for x in states.values()) for name in sorted(set(states.values()))}}
def evidence_pin(d):return hashlib.sha256(dump(d).encode()).hexdigest()
def review(db,c,model,owner,on_date,due,decision,note):
    if day(on_date)>day(due) or not note.strip() or len(note)>500:raise ValueError('invalid review dates or evidence note')
    with db:
        db.execute('BEGIN IMMEDIATE')
        x,items,_=current(db)
        if c!=x or model not in items:raise ValueError('stale or unsupported review scope')
        w=db.execute('SELECT state FROM witness WHERE snapshot=? AND model=?',(c,model)).fetchone()
        if decision=='attested' and w!=('matched',):raise ValueError('attestation requires a matching local weight witness')
        db.execute('INSERT INTO review(commit_id,model,wt,owner,on_date,due,decision,note) VALUES(?,?,?,?,?,?,?,?)',(c,model,evidence_pin(items[model]),key(owner),on_date,due,decision,note))
    return {'recorded':model,'commit':c,'decision':decision}
def report(db,asof):
    x,items,prev=current(db);out={};asof=day(asof)
    for model,d in items.items():
        last=db.execute('SELECT wt,owner,on_date,due,decision,note FROM review WHERE model=? AND on_date<=? ORDER BY on_date DESC,seq DESC LIMIT 1',(model,asof)).fetchone()
        state='unassigned'
        if last:
            wt,owner,when,due,decision,note=last
            state='changed_evidence' if wt!=evidence_pin(d) else ('overdue' if due<asof else decision)
            d={**d,'latest_review':{'owner':owner,'date':when,'due':due,'decision':decision,'note':note}}
        evidence=db.execute('SELECT state FROM witness WHERE snapshot=? AND model=?',(x,model)).fetchone()
        verified=evidence[0] if evidence else 'not_checked'
        if state=='attested' and verified!='matched':state='needs_new_witness'
        out[model]={**d,'state':state,'local_weight_witness':verified}
    summary={k:sum(v['state']==k for v in out.values()) for k in sorted({v['state'] for v in out.values()})}
    return {'commit':x,'as_of':asof,'diff':compare(prev,items),'states':summary,'inventory':out,'verification':'pinned source manifests plus latest explicit local SHA-256 witness, if supplied; does not inspect deployments, authenticate roles, or authorize operations'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('database',type=Path);s=p.add_subparsers(dest='call',required=True)
    a=s.add_parser('import')
    for n in ['commit','expected','registry','registry_sha','releases','releases_sha']:a.add_argument(n)
    a=s.add_parser('review')
    for n in ['commit','model','owner','date','due','decision','note']:a.add_argument(n,choices=['attested','hold','retire'] if n=='decision' else None)
    a=s.add_parser('witness');a.add_argument('commit');a.add_argument('root',type=Path)
    a=s.add_parser('report');a.add_argument('as_of')
    v=p.parse_args()
    try:
        db=connect(v.database)
        if v.call=='import':r=ingest(db,pin(v.commit,40),Path(v.registry),Path(v.releases),v.registry_sha,v.releases_sha,v.expected)
        elif v.call=='witness':r=witness(db,v.commit,v.root)
        elif v.call=='review':r=review(db,v.commit,v.model,v.owner,v.date,v.due,v.decision,v.note)
        else:r=report(db,v.as_of)
        print(dump(r),end='')
    except (ValueError,TypeError,KeyError,OSError,sqlite3.Error) as exc:
        print(f'roster: {exc}',file=sys.stderr);return 2
    finally:
        if 'db' in locals():db.close()
    return 0
if __name__=='__main__':raise SystemExit(main())
