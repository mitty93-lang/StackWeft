"""PairFoundry Review: local manual preference dataset production, no model execution."""
import argparse, csv, hashlib, html, io, json, os, re, sqlite3, sys, unicodedata, zipfile
from pathlib import Path
import pairfoundry as original
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='pairfoundry.review.v1'
ZERO='0'*64
LIMIT=2_000_000
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None
def ident(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',x) is not None
def parse(b):
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON field');d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def norm(x):return ' '.join(unicodedata.normalize('NFKC',x).casefold().split())
def text(x):
    return type(x) is str and 1<=len(x)<=2000 and bool(norm(x)) and all(c in '\n\t' or not unicodedata.category(c).startswith('C') for c in x)
def snapshot(b):
    need(len(b)<=LIMIT,'source size exceeds limit');x=parse(b)
    need(type(x) is dict and set(x)=={'schema','cases'} and x['schema']==SCHEMA and type(x['cases']) is list and 1<=len(x['cases'])<=500,'invalid dataset')
    seen=set();families={};content=set();ansfamily={}
    out={}
    for c in x['cases']:
        need(type(c) is dict and set(c)=={'id','family','prompt','a','b'} and ident(c['id']) and ident(c['family']) and all(text(c[k]) for k in ('prompt','a','b')),'invalid case')
        i=c['id'];f=c['family'];p=norm(c['prompt']);a=norm(c['a']);z=norm(c['b'])
        need(i not in seen and a!=z,'duplicate ID or equivalent options');seen.add(i)
        k=(p,*sorted([a,z]));need(k not in content,'duplicate prompt and option pair');content.add(k)
        need(families.setdefault(p,f)==f,'same prompt spans families')
        for t in (a,z):need(ansfamily.setdefault((p,t),f)==f,'same prompt/option spans families')
        out[i]=c
    return out
def split(c):return original.split(('review-family-v1',c['family']))
def panel(c,slot):
    need(slot in ('one','two','resolve'),'invalid review slot')
    flip=int(sha(enc([c['id'],c['family'],'side-v1']))[0],16)%2
    if slot=='two':flip=1-flip
    order=['b','a'] if flip else ['a','b']
    return {'case':c['id'],'slot':slot,'prompt':c['prompt'],'left':c[order[0]],'right':c[order[1]],'panel_sha256':sha(enc([c,slot,order]))},order
def result(c,votes):
    one=votes.get((c['id'],'one'));two=votes.get((c['id'],'two'));final=votes.get((c['id'],'resolve'))
    if one is None or two is None:return 'pending',None
    if one==two:return ('consensus',one) if one in ('a','b') else ('omitted',one)
    if final is None:return 'disagreement',None
    return ('adjudicated',final) if final in ('a','b') else ('omitted',final)
def replay(c):
    head=ZERO;cases=None;source=None;votes={};events=[]
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==head and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid canonical event')
        if seq==1:
            need(set(e)=={'source'} and type(e['source']) is str,'invalid initial event');source=bytes.fromhex(e['source']);cases=snapshot(source)
        else:
            need(cases is not None and set(e)=={'case','slot','panel','choice'} and e['case'] in cases and e['slot'] in ('one','two','resolve') and e['choice'] in ('left','right','tie','skip'),'invalid vote event')
            k=(e['case'],e['slot']);need(k not in votes,'slot already completed')
            case=cases[e['case']];r,order=panel(case,e['slot']);need(e['panel']==r['panel_sha256'],'panel mismatch')
            if e['slot']=='resolve':need(result(case,votes)[0]=='disagreement','only explicit disagreement may be resolved')
            votes[k]=order[0] if e['choice']=='left' else order[1] if e['choice']=='right' else e['choice']
        events.append(e);head=d
    need(cases is not None,'empty workspace');return head,cases,source,votes
def add(c,head,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;b=enc(e);d=sha(enc([seq,head,sha(b)]))
    c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,head,b,d));replay(c);return d
def summary(cases,votes):
    return [{'id':k,'family':c['family'],'split':split(c),'state':result(c,votes)[0]} for k,c in sorted(cases.items())]
def bundle(head,cases,source,votes):
    states=summary(cases,votes)
    need(all(r['state'] not in ('pending','disagreement') for r in states),'unfinished cases: resolve or mark tie/skip before export')
    rows={'fit':[],'test':[]}
    for k,c in sorted(cases.items()):
        state,choice=result(c,votes)
        if choice not in ('a','b'):continue
        rows[split(c)].append({'id':k,'family':c['family'],'prompt':c['prompt'],'preferred':c[choice],'other':c['b' if choice=='a' else 'a'],'basis':state})
    receipt={'schema':SCHEMA,'credit':CREDIT,'head':head,'source_sha256':sha(source),'cases':states,'counts':{s:len(r) for s,r in rows.items()},'omitted':sum(r['state']=='omitted' for r in states)}
    files={s+'.jsonl':b''.join(enc(r) for r in a) for s,a in rows.items()}
    files['receipt.json']=enc(receipt)
    h='<html lang="en"><meta charset="utf-8"><title>PairFoundry Review</title><h1>Preference dataset review</h1><p>'+html.escape(CREDIT)+'</p><table><thead><tr><th scope="col">Case</th><th scope="col">Family</th><th scope="col">Split</th><th scope="col">State</th></tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in r.values())+'</tr>' for r in states)+'</tbody></table></html>\n'
    files['review.html']=h.encode();files['SHA256SUMS']=''.join(sha(b)+'  '+k+'\n' for k,b in sorted(files.items())).encode()
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,b in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
    return o.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',required=True,type=Path);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('source',type=Path);a.add_argument('--pin',required=True)
    for n in ('status','next','vote','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n in ('next','vote'):a.add_argument('--slot',choices=['one','two','resolve'],required=True)
        if n=='vote':a.add_argument('case');a.add_argument('--panel',required=True);a.add_argument('--choice',choices=['left','right','tie','skip'],required=True)
        if n in ('export','verify'):a.add_argument('output',type=Path)
    q=p.parse_args()
    try:
        if q.cmd=='init':
            need(pin(q.pin) and q.source.is_file() and not q.source.is_symlink() and q.source.stat().st_size<=LIMIT,'invalid source/pin')
            b=q.source.read_bytes();need(sha(b)==q.pin,'source pin mismatch');snapshot(b)
            fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':add(c,ZERO,{'source':b.hex()})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd=='vote':c.execute('BEGIN IMMEDIATE')
                head,cases,source,votes=replay(c);need(head==q.head,'workspace head mismatch')
                if q.cmd=='status':out={'head':head,'cases':summary(cases,votes)}
                elif q.cmd=='next':
                    avail=[r for k,r in sorted(cases.items()) if (k,q.slot) not in votes and (q.slot!='resolve' or result(r,votes)[0]=='disagreement')]
                    out={'head':head,'panel':panel(avail[0],q.slot)[0] if avail else None}
                elif q.cmd=='vote':
                    need(q.case in cases,'unknown case');out={'head':add(c,head,{'case':q.case,'slot':q.slot,'panel':q.panel,'choice':q.choice})}
                elif q.cmd=='export':
                    b=bundle(head,cases,source,votes)
                    with q.output.open('xb') as f:f.write(b)
                    out={'sha256':sha(b),'bytes':len(b)}
                else:
                    b=bundle(head,cases,source,votes);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(b) and q.output.read_bytes()==b,'bundle differs from exact replay');out={'verified':True,'sha256':sha(b)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,OSError,TypeError,KeyError,sqlite3.Error,OverflowError,RecursionError) as e:print('PairFoundry Review: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
