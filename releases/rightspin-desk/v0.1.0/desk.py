"""RightsPin Desk: offline metadata-declaration evidence review (not legal approval)."""
import argparse,csv,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
import rightspin as upstream
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='rightspin.desk.v1'
ZERO='0'*64
MAX=2_000_000
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)
def pin(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def load(path,expected):
    need(pin(expected),'invalid external pin')
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=MAX,'invalid source file')
    b=path.read_bytes();need(sha(b)==expected,'source pin mismatch');return b
def parse(b):
    def pairs(a):
        r={}
        for k,v in a:need(k not in r,'duplicate key');r[k]=v
        return r
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def snapshot(b):
    x=parse(b)
    need(type(x) is dict and set(x)=={'data'} and type(x['data']) is list and 1<=len(x['data'])<=1000,'expected minimal DataCite snapshot')
    for row in x['data']:
        need(type(row) is dict and set(row)=={'attributes'},'only minimal attributes allowed')
        a=row['attributes'];need(type(a) is dict and set(a)=={'doi','rightsList'},'only DOI and rightsList allowed')
        need(type(a['doi']) is str and len(a['doi'])<=200 and all(33<=ord(c)<=126 for c in a['doi']),'invalid DOI field')
        need(type(a['rightsList']) is list and len(a['rightsList'])<=20,'invalid rightsList')
        for z in a['rightsList']:
            need(type(z) is dict and set(z)<= {'rightsIdentifier','rightsUri','rights'} and all(type(v) is str and len(v)<=300 and all(ord(c)>=32 for c in v) for v in z.values()),'invalid declaration')
    q=upstream.audit(b)
    return {r['doi']:r for r in q['records']}
def policy(s):
    need(type(s) is list and len(s)>0 and len(s)<=40 and len(set(s))==len(s) and all(v in upstream.KNOWN.values() for v in s),'explicit supported policy list required')
    return sorted(s)
def disposition(r,p):
    ids={i for d in r['declarations'] for i in d['normalized']}
    return 'matches-declared-policy' if r['status']=='explicit' and ids and ids<=set(p) else 'needs-review'
def replay(rows):
    head=ZERO; events=[]; versions=[]; decisions={}
    for i,parent,body,digest in rows:
        need(type(i) is int and i==len(events)+1 and parent==head and type(body) is bytes and pin(digest) and sha(enc([i,parent,sha(body)]))==digest,'ledger chain invalid')
        e=parse(body);need(enc(e)==body and type(e) is dict,'noncanonical event')
        if e.get('kind')=='snapshot':
            need(set(e)=={'kind','source','records','allow'} and type(e['source']) is str,'snapshot event invalid')
            b=bytes.fromhex(e['source']);r=snapshot(b);need(r==e['records'] and policy(e['allow'])==e['allow'],'snapshot replay mismatch')
            versions.append((digest,e))
        elif e.get('kind')=='mark':
            need(set(e)=={'kind','version','doi','evidence','state'} and versions and e['version']==versions[-1][0] and e['state'] in ('checked','deferred','clarification-needed'),'mark event invalid')
            r=versions[-1][1]['records'].get(e['doi']);need(r is not None and r['evidence_sha256']==e['evidence'],'mark evidence stale')
            decisions[(e['version'],e['doi'])]=e['state']
        else:raise ValueError('unknown event')
        events.append(e);head=digest
    return head,versions,decisions
def connect(path):
    need(path.is_file() and not path.is_symlink(),'workspace not found')
    c=sqlite3.connect(path);c.execute('PRAGMA busy_timeout=5000');return c
def read(c):
    return replay(c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq').fetchall())
def append(c,expected,e):
    c.execute('BEGIN IMMEDIATE');head,versions,marks=read(c)
    need(head==expected,'stale or wrong workspace head')
    body=enc(e);seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1
    d=sha(enc([seq,head,sha(body)]));c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,head,body,d))
    read(c);c.commit();return d
def current(versions,marks):
    need(versions,'no imported snapshot');v,e=versions[-1]
    return [{'doi':k,'status':r['status'],'policy':disposition(r,e['allow']),'evidence':r['evidence_sha256'],'mark':marks.get((v,k),'unmarked')} for k,r in sorted(e['records'].items())]
def compare(versions):
    need(len(versions)>=2,'requires two snapshots')
    (a,x),(b,y)=versions[-2:]
    out=[]
    for k in sorted(set(x['records'])|set(y['records'])):
        l=x['records'].get(k);r=y['records'].get(k)
        q='added' if l is None else 'removed' if r is None else 'declaration-changed' if l['evidence_sha256']!=r['evidence_sha256'] else 'policy-changed' if disposition(l,x['allow'])!=disposition(r,y['allow']) else 'unchanged'
        out.append({'doi':k,'change':q,'before':None if l is None else l['evidence_sha256'],'after':None if r is None else r['evidence_sha256']})
    return {'from':a,'to':b,'rows':out}
def bundle(head,v,m):
    rows=current(v,m);comp=compare(v) if len(v)>1 else None
    buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    h='<html lang="en"><meta charset="utf-8"><title>RightsPin Desk report</title><h1>Declaration review, not legal approval</h1><p>'+html.escape(CREDIT)+'</p><table><thead><tr>'+''.join('<th scope="col">'+html.escape(k)+'</th>' for k in rows[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(z))+'</td>' for z in r.values())+'</tr>' for r in rows)+'</tbody></table></html>\n'
    files={'review.csv':buf.getvalue().encode(),'review.html':h.encode(),'receipt.json':enc({'schema':SCHEMA,'head':head,'credit':CREDIT,'source_sha256':sha(bytes.fromhex(v[-1][1]['source'])),'allow':v[-1][1]['allow'],'rows':rows,'comparison':comp})}
    files['SHA256SUMS']= ''.join(sha(b)+'  '+k+'\n' for k,b in sorted(files.items())).encode()
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,b in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
    return o.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=Path,required=True);s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('init')
    a=s.add_parser('import');a.add_argument('source',type=Path);a.add_argument('--pin',required=True);a.add_argument('--allow',action='append',required=True);a.add_argument('--head',required=True)
    for name in ('status','compare','export','verify'):
        a=s.add_parser(name);a.add_argument('--head',required=True)
        if name in ('export','verify'):a.add_argument('output',type=Path)
    a=s.add_parser('mark');a.add_argument('doi');a.add_argument('--evidence',required=True);a.add_argument('--state',choices=['checked','deferred','clarification-needed'],required=True);a.add_argument('--head',required=True)
    q=p.parse_args()
    try:
        if q.cmd=='init':
            fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with connect(q.db) as c:c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
            out={'head':ZERO}
        else:
            need(pin(q.head),'invalid expected head')
            with connect(q.db) as c:
                head,v,m=read(c);need(head==q.head,'stale or wrong workspace head')
                if q.cmd=='import':
                    b=load(q.source,q.pin);e={'kind':'snapshot','source':b.hex(),'records':snapshot(b),'allow':policy(q.allow)}
                    out={'head':append(c,q.head,e)}
                elif q.cmd=='mark':
                    need(v,'no snapshot');out={'head':append(c,q.head,{'kind':'mark','version':v[-1][0],'doi':q.doi,'evidence':q.evidence,'state':q.state})}
                elif q.cmd=='status':out={'head':head,'rows':current(v,m)}
                elif q.cmd=='compare':out=compare(v)
                elif q.cmd=='export':
                    b=bundle(head,v,m)
                    with q.output.open('xb') as f:f.write(b)
                    out={'sha256':sha(b),'bytes':len(b)}
                else:
                    b=bundle(head,v,m);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(b) and q.output.read_bytes()==b,'export differs from exact replay');out={'verified':True,'sha256':sha(b)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,OverflowError,RecursionError) as e:
        print('RightsPin Desk: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
