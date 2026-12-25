"""ContextParcel Workbench: local authored document evidence packet, not model input automation."""
import argparse,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
from contextparcel import enc as original_enc
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
ZERO='0'*64
SCHEMA='contextparcel.workbench.v1'
LIMIT=2_000_000
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def evidence_bytes(x):return original_enc(x).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None
def ident(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',x) is not None
def text(x,n):return type(x) is str and 1<=len(x)<=n and bool(x.strip()) and all(c in '\n\t' or c.isprintable() for c in x)
def parse(b):
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def read(p,h):
    need(pin(h) and p.is_file() and not p.is_symlink() and p.stat().st_size<=LIMIT,'invalid source/pin')
    b=p.read_bytes();need(sha(b)==h,'source pin mismatch');return b
def source(b):
    need(len(b)<=LIMIT,'source exceeds limit');q=parse(b)
    need(type(q) is dict and set(q)=={'schema','documents'} and q['schema']==SCHEMA and type(q['documents']) is list and 1<=len(q['documents'])<=100,'invalid document collection')
    docs={};records={}
    for d in q['documents']:
        need(type(d) is dict and set(d)=={'id','title','sections'} and ident(d['id']) and d['id'] not in docs and text(d['title'],300) and type(d['sections']) is list and 1<=len(d['sections'])<=100,'invalid document')
        docs[d['id']]=d
        for s in d['sections']:
            need(type(s) is dict and set(s)=={'id','heading','text'} and ident(s['id']) and (d['id'],s['id']) not in records and text(s['heading'],300) and text(s['text'],12000),'invalid section')
            records[d['id'],s['id']]={'document':d['id'],'title':d['title'],'section':s['id'],'heading':s['heading'],'text':s['text'],'citation':{'document_sha256':sha(enc(d)),'section_sha256':sha(enc(s))}}
    need(len(records)<=1000,'too many sections');return records
def plan(b,pb):
    records=source(b);p=parse(pb)
    need(type(p) is dict and set(p)=={'schema','source_sha256','budget_bytes','requests'} and p['schema']==SCHEMA and p['source_sha256']==sha(b) and type(p['budget_bytes']) is int and 4<=p['budget_bytes']<=2_000_000 and type(p['requests']) is list and 1<=len(p['requests'])<=500,'invalid assembly plan')
    seen=set();items=[]
    for r in p['requests']:
        need(type(r) is dict and set(r)=={'document','section','required'} and ident(r['document']) and ident(r['section']) and type(r['required']) is bool,'invalid requested section')
        k=(r['document'],r['section']);need(k not in seen,'duplicate request');seen.add(k);items.append((k,r['required']))
    required=[records[k] for k,req in items if req and k in records]
    missing=[{'document':k[0],'section':k[1],'reason':'required-missing'} for k,req in items if req and k not in records]
    need_bytes=len(evidence_bytes(required));findings=missing+([{'reason':'required-budget','required_bytes':need_bytes}] if need_bytes>p['budget_bytes'] else [])
    chosen={k for k,req in items if req and k in records};omitted=[]
    if not findings:
        for k,req in items:
            if req:continue
            if k not in records:omitted.append({'document':k[0],'section':k[1],'reason':'optional-missing'});continue
            candidate=chosen|{k}
            if len(evidence_bytes([records[x] for x,_ in items if x in candidate]))>p['budget_bytes']:
                omitted.append({'document':k[0],'section':k[1],'reason':'optional-budget'})
            else:chosen.add(k)
    else:chosen=set()
    selected=[records[k] for k,_ in items if k in chosen]
    if not findings and not selected:findings.append({'reason':'empty-selection'})
    return {'budget_bytes':p['budget_bytes'],'evidence_bytes':len(evidence_bytes(selected)),'required_bytes':need_bytes,'selected':selected,'omitted':omitted,'findings':findings,'complete':not findings,'unrequested_count':len(set(records)-seen)}
def replay(c):
    h=ZERO;events=[];sources=[];drafts=[];review=None
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==h and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid event')
        if e.get('kind')=='source':
            need(set(e)=={'kind','source'} and type(e['source']) is str,'invalid source event')
            b=bytes.fromhex(e['source']);source(b);sources.append((d,b));drafts=[];review=None
        elif e.get('kind')=='draft':
            need(sources and set(e)=={'kind','plan','plan_sha256'} and type(e['plan']) is str and pin(e['plan_sha256']),'invalid draft')
            pb=bytes.fromhex(e['plan']);need(len(pb)<=LIMIT and sha(pb)==e['plan_sha256'],'plan source mismatch')
            drafts.append((d,e,plan(sources[-1][1],pb)));review=None
        elif e.get('kind')=='review':
            need(set(e)=={'kind','draft','decision'} and drafts and e['draft']==drafts[-1][0] and e['decision'] in ('ready','hold') and review is None,'invalid review')
            need(e['decision']!='ready' or drafts[-1][2]['complete'],'required evidence held');review=e['decision']
        else:raise ValueError('unknown event')
        h=d;events.append(e)
    need(sources,'empty workspace');return h,sources,drafts,review
def append(c,h,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;b=enc(e);d=sha(enc([seq,h,sha(b)]))
    c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,h,b,d));replay(c);return d
def summary(r):
    return {**r,'selected':[{'document':x['document'],'section':x['section'],'citation':x['citation']} for x in r['selected']]}
def compare(a,b):
    x=source(a);y=source(b);out=[]
    for k in sorted(set(x)|set(y)):
        l=x.get(k);r=y.get(k)
        hs=lambda z:None if z is None else z['citation']['section_sha256']
        out.append({'document':k[0],'section':k[1],'state':'added' if l is None else 'removed' if r is None else 'changed' if hs(l)!=hs(r) else 'citation-changed' if l!=r else 'unchanged','before':hs(l),'after':hs(r)})
    return out
def bundle(h,sources,drafts,review):
    need(drafts and review=='ready' and drafts[-1][2]['complete'],'complete explicit ready draft required')
    d,e,r=drafts[-1];items=r['selected'];raw=evidence_bytes(items);need(len(raw)==r['evidence_bytes'] and len(raw)<=r['budget_bytes'],'evidence budget differs')
    receipt={'schema':SCHEMA,'credit':CREDIT,'head':h,'source_sha256':sha(sources[-1][1]),'draft_sha256':d,'plan_sha256':e['plan_sha256'],'evidence_sha256':sha(raw),'assessment':summary(r)}
    page='<html lang="en"><meta charset="utf-8"><title>ContextParcel Workbench</title><h1>Selected authored document evidence</h1><p>'+html.escape(CREDIT)+'</p>'
    for x in items:
        page+='<h2>'+html.escape(x['title']+' / '+x['heading'])+'</h2><pre>'+html.escape(x['text'])+'</pre><p>Section SHA256: '+x['citation']['section_sha256']+'</p>'
    files={'evidence.json':raw,'receipt.json':enc(receipt),'reader.html':(page+'</html>\n').encode()}
    files['SHA256SUMS']=''.join(sha(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode()
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,v,compresslevel=9)
    return o.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=Path,required=True);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('source',type=Path);a.add_argument('--pin',required=True)
    for n in ('import','catalogue','draft','status','review','compare','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n in ('import','draft'):a.add_argument('input',type=Path);a.add_argument('--pin',required=True)
        if n=='review':a.add_argument('decision',choices=['ready','hold']);a.add_argument('--draft-pin',required=True)
        if n in ('export','verify'):a.add_argument('output',type=Path)
    q=p.parse_args()
    try:
        if q.cmd=='init':
            b=read(q.source,q.pin);source(b);fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':append(c,ZERO,{'kind':'source','source':b.hex()})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd in ('import','draft','review'):c.execute('BEGIN IMMEDIATE')
                h,sources,drafts,review=replay(c);need(h==q.head,'stale workspace head');b=sources[-1][1]
                if q.cmd=='import':v=read(q.input,q.pin);source(v);out={'head':append(c,h,{'kind':'source','source':v.hex()})}
                elif q.cmd=='catalogue':out={'source_sha256':sha(b),'sections':[{k:v for k,v in x.items() if k!='text'} for x in source(b).values()]}
                elif q.cmd=='draft':
                    v=read(q.input,q.pin);plan(b,v);d=append(c,h,{'kind':'draft','plan':v.hex(),'plan_sha256':sha(v)});out={'head':d,'draft_sha256':d}
                elif q.cmd=='status':out={'head':h,'source_sha256':sha(b),'draft':None if not drafts else {'draft_sha256':drafts[-1][0],**summary(drafts[-1][2])},'review':review}
                elif q.cmd=='review':out={'head':append(c,h,{'kind':'review','draft':q.draft_pin,'decision':q.decision})}
                elif q.cmd=='compare':need(len(sources)>=2,'requires two sources');out={'before':sha(sources[-2][1]),'after':sha(b),'sections':compare(sources[-2][1],b)}
                elif q.cmd=='export':
                    raw=bundle(h,sources,drafts,review)
                    with q.output.open('xb') as f:f.write(raw)
                    out={'sha256':sha(raw),'bytes':len(raw)}
                else:
                    raw=bundle(h,sources,drafts,review);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(raw) and q.output.read_bytes()==raw,'export differs from exact replay');out={'verified':True,'sha256':sha(raw)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,sqlite3.Error,OverflowError,RecursionError) as e:print('ContextParcel Workbench: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
