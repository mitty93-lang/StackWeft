"""Fixed, offline release-evidence workflow with bounded DAG and restartable progress."""
import argparse,hashlib,io,json,re,sqlite3,sys,zipfile
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
MAX=8_000_000
def dump(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def token(s):
    if not isinstance(s,str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,47}',s):raise ValueError('invalid node or plan identifier')
    return s
def pin(s):
    if not isinstance(s,str) or not re.fullmatch(r'[a-f0-9]{64}',s):raise ValueError('invalid SHA-256')
    return s
def relative(s):
    if not isinstance(s,str) or not s or any(not re.fullmatch(r'[A-Za-z0-9_.-]+',x) or x in ('.','..') for x in s.split('/')):
        raise ValueError('invalid relative file')
    return s
def safe_read(root,location,limit=MAX):
    f=root
    for part in relative(location).split('/'):
        f=f/part
        if f.is_symlink():raise ValueError('symlink input')
    if not f.is_file():raise ValueError('missing or nonregular input')
    with f.open('rb') as p:
        b=p.read(limit+1)
    if len(b)>limit:raise ValueError('input exceeds limit')
    return b
def decode(b):
    def obj(pairs):
        r={}
        for k,v in pairs:
            if k in r:raise ValueError('duplicate JSON field')
            r[k]=v
        return r
    return json.loads(b,object_pairs_hook=obj)
def readplan(p):
    if not p.is_file() or p.stat().st_size>200_000:raise ValueError('invalid plan file')
    raw=p.read_bytes(); plan=decode(raw)
    if set(plan)!={'schema','id','nodes'} or plan['schema']!='weaverun.plan.v1':raise ValueError('unsupported plan schema')
    token(plan['id']); l=plan['nodes']
    if not isinstance(l,list) or not 1<=len(l)<=64:raise ValueError('plan size')
    nodes={}
    for n in l:
        if not isinstance(n,dict) or not {'id','op','after'}<=set(n):raise ValueError('invalid node')
        k=token(n['id']); op=n['op']; parents=n['after']
        if k in nodes or not isinstance(parents,list) or len(set(map(token,parents)))!=len(parents):raise ValueError('duplicate or invalid node dependency')
        needed={'file-sha':{'path','sha256'},'zip-manifest':{'path','sha256'},'require-all':set()}.get(op)
        if needed is None or set(n)!=({'id','op','after'}|needed):raise ValueError('unsupported node or field')
        if op=='require-all' and not parents:raise ValueError('decision requires evidence')
        if needed:relative(n['path']);pin(n['sha256'])
        nodes[k]=n
    if any(set(n['after'])-nodes.keys() for n in nodes.values()):raise ValueError('unknown dependency')
    pending=set(nodes); done=set()
    while pending:
        ready={k for k in pending if set(nodes[k]['after'])<=done}
        if not ready:raise ValueError('cycle in workflow')
        pending-=ready;done|=ready
    return raw,plan['id'],nodes
def check_zip(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        items=z.infolist()
        if not 2<=len(items)<=200 or sum(i.file_size for i in items)>MAX:raise ValueError('archive exceeds limits')
        seen=set()
        for i in items:
            k=relative(i.filename)
            if k in seen or i.is_dir() or (i.external_attr>>16)&0o170000 not in (0,0o100000) or i.flag_bits&1:
                raise ValueError('unsupported ZIP member')
            seen.add(k)
        if 'SHA256SUMS' not in seen:raise ValueError('missing archive manifest')
        checked=set()
        for row in z.read('SHA256SUMS').decode('utf-8').splitlines():
            a,b0=row.split(maxsplit=1)
            k=relative(b0.removeprefix('./'))
            if k=='SHA256SUMS' or k in checked or k not in seen or sha(z.read(k))!=pin(a):raise ValueError('bad archive member SHA-256')
            checked.add(k)
        if checked!=seen-{'SHA256SUMS'}:raise ValueError('manifest does not cover all archive members')
        return len(checked)
def node_result(n,parents,root):
    if any(v['state']!='PASS' for v in parents.values()):
        return {'state':'BLOCKED','blocking':sorted(k for k,v in parents.items() if v['state']!='PASS')}
    if n['op']=='require-all':
        return {'state':'PASS','pinned_predecessors':sorted(parents)}
    try:
        raw=safe_read(root,n['path']); v=sha(raw)
        if v!=n['sha256']:raise ValueError('receipt SHA-256 mismatch')
        r={'state':'PASS','sha256':v,'bytes':len(raw)}
        if n['op']=='zip-manifest':r['members']=check_zip(raw)
        return r
    except (OSError,ValueError,zipfile.BadZipFile,NotImplementedError,RuntimeError) as e:
        return {'state':'FAIL','reason':str(e)}
def verify_table(db,plan,nodes):
    rows=db.execute('SELECT num,node,result,previous,digest FROM steps ORDER BY num').fetchall();out={};prior=plan
    for i,(seq,k,b,p,d) in enumerate(rows,1):
        if seq!=i or p!=prior or k not in nodes or k in out or any(x not in out for x in nodes[k]['after']):
            raise ValueError('journal order or upstream step mismatch')
        if d!=sha(dump({'num':seq,'node':k,'result':decode(b),'previous':p})):
            raise ValueError('journal integrity mismatch')
        out[k]=decode(b);prior=d
    return out,prior
def run(planpath,root,dbpath,steps,prefix=None):
    raw,name,nodes=readplan(planpath);plan=sha(raw)
    root=root.resolve(strict=True)
    if not root.is_dir() or not 1<=steps<=64:raise ValueError('invalid evidence root or step budget')
    with sqlite3.connect(dbpath) as db:
        db.execute('CREATE TABLE IF NOT EXISTS binding (id INTEGER PRIMARY KEY CHECK(id=1),plan TEXT NOT NULL,root TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS steps (num INTEGER PRIMARY KEY,node TEXT UNIQUE NOT NULL,result BLOB NOT NULL,previous TEXT NOT NULL,digest TEXT NOT NULL)')
        db.execute('BEGIN IMMEDIATE')
        v=db.execute('SELECT plan,root FROM binding WHERE id=1').fetchone()
        if v is None:db.execute('INSERT INTO binding VALUES (1,?,?)',(plan,str(root)))
        elif v!=(plan,str(root)):raise ValueError('journal belongs to another exact plan or evidence root')
        out,prior=verify_table(db,plan,nodes)
        if prefix is not None:
            pin(prefix)
            if prefix not in {plan,*[a[0] for a in db.execute("SELECT digest FROM steps")]}:
                raise ValueError('retained external checkpoint missing from journal')
        db.commit()
        for _ in range(steps):
            db.execute('BEGIN IMMEDIATE')
            out,prior=verify_table(db,plan,nodes)
            # A resumed workflow rechecks all existing PASS input evidence before consuming it.
            for k,r in out.items():
                if r['state']=='PASS' and nodes[k]['op']!='require-all':
                    p={x:out[x] for x in nodes[k]['after']}
                    if node_result(nodes[k],p,root)!=r:
                        raise ValueError('completed input evidence changed; start a new run')
            ready=sorted(k for k,n in nodes.items() if k not in out and set(n['after'])<=out.keys())
            if not ready:db.commit();break
            k=ready[0];n=nodes[k];r=node_result(n,{q:out[q] for q in n['after']},root)
            seq=len(out)+1;digest=sha(dump({'num':seq,'node':k,'result':r,'previous':prior}))
            db.execute('INSERT INTO steps VALUES (?,?,?,?,?)',(seq,k,dump(r),prior,digest));db.commit()
        out,prior=verify_table(db,plan,nodes)
    complete=len(out)==len(nodes)
    return {'workflow':name,'plan_sha256':plan,'journal_head_sha256':prior,'status':('PASS' if all(x['state']=='PASS' for x in out.values()) else 'HOLD') if complete else 'PENDING','nodes':out}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path);p.add_argument('root',type=Path);p.add_argument('journal',type=Path)
    p.add_argument('--steps',type=int,default=64);p.add_argument('--retained-head')
    a=p.parse_args()
    try:
        r=run(a.plan,a.root,a.journal,a.steps,a.retained_head)
        sys.stdout.buffer.write(dump(r));return 3 if r['status']=='HOLD' else 0
    except (ValueError,TypeError,KeyError,AttributeError,OSError,sqlite3.Error) as e:
        print(f'weaverun: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
