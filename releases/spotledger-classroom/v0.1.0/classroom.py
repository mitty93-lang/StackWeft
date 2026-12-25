"""SpotLedger Classroom: fictional probability calibration, no models or real-world forecasting."""
import argparse,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from fractions import Fraction
from pathlib import Path
import spotledger as native
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='spotledger.classroom.v1'
ZERO='0'*64
LIMIT=2_000_000
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None
def ident(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',x) is not None
def text(x):return type(x) is str and 1<=len(x)<=500 and bool(x.strip()) and x.isprintable()
def parse(b):
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def read(p,h):
    need(pin(h) and p.is_file() and not p.is_symlink() and p.stat().st_size<=LIMIT,'invalid file/pin')
    b=p.read_bytes();need(sha(b)==h,'file pin mismatch');return b
def challenge(b):
    need(len(b)<=LIMIT,'challenge size exceeds limit');q=parse(b)
    need(type(q) is dict and set(q)=={'schema','title','cases','attempts','budget'} and q['schema']==SCHEMA and text(q['title']) and type(q['cases']) is list and 1<=len(q['cases'])<=1000 and type(q['attempts']) is list and 1<=len(q['attempts'])<=20 and all(ident(k) and k!='constant-half' for k in q['attempts']) and len(set(q['attempts']))==len(q['attempts']) and type(q['budget']) is int and 1<=q['budget']<=len(q['cases']),'invalid challenge')
    ids=set()
    for r in q['cases']:
        need(type(r) is dict and set(r)=={'id','prompt'} and ident(r['id']) and r['id'] not in ids and text(r['prompt']),'invalid or repeated case')
        ids.add(r['id'])
    return q
def submission(b,cb,q):
    d=parse(b);ids={r['id'] for r in q['cases']}
    need(type(d) is dict and set(d)=={'schema','challenge_sha256','probabilities_thousandths'} and d['schema']==SCHEMA and d['challenge_sha256']==sha(cb) and type(d['probabilities_thousandths']) is dict and set(d['probabilities_thousandths'])==ids and all(type(v) is int and 0<=v<=1000 for v in d['probabilities_thousandths'].values()),'invalid or incomplete probability submission')
    return d['probabilities_thousandths']
def truth(b,cb,q):
    d=parse(b)
    need(type(d) is dict and set(d)=={'schema','challenge_sha256','labels'} and d['schema']==SCHEMA and d['challenge_sha256']==sha(cb) and type(d['labels']) is dict and set(d['labels'])=={r['id'] for r in q['cases']} and all(type(v) is bool for v in d['labels'].values()),'invalid answer key')
    return d['labels']
def metrics(q,cb,prob,labels,budget):
    # The historical evaluator requires a case payload. Every fictional case gets one constant opaque adapter vector;
    # native.evaluate never uses the vector for scoring, only validates shape. No region/model data is loaded.
    scaffold={'schema':'stackweft.spotledger.challenge.v1','source_sha256':sha(cb),'cases':[{'id':r['id'],'features':[v[0] for v in native.DOMAINS]} for r in q['cases']]}
    pred={'schema':'stackweft.spotledger.forecast.v1','challenge_sha256':native.sha(native.encode(scaffold)),'predictions':[{'id':k,'p':v/1000} for k,v in sorted(prob.items())]}
    result=native.evaluate(scaffold,pred,labels,budget)
    n=len(prob);num=sum((v-1000*int(labels[k]))**2 for k,v in prob.items());f=Fraction(num,1000000*n)
    selected=sorted(prob,key=lambda k:(-prob[k],k))[:budget]
    bins=[]
    for j in range(5):
        g=[k for k,v in prob.items() if min(v//200,4)==j]
        p=Fraction(sum(prob[k] for k in g),1000*len(g)) if g else None
        bins.append({'bucket':j,'count':len(g),'mean_probability':None if p is None else str(p),'outcomes_positive':sum(labels[k] for k in g)})
    need(result['review_ids']==selected and result['selected_actual_positive']==sum(labels[k] for k in selected) and abs(result['brier']-float(f))<=0.0000000050001,'native score differs from rational reference')
    for a,b in zip(result['calibration_buckets'],bins):
        need(a['count']==b['count'] and a['outcomes_positive']==b['outcomes_positive'] and (a['mean_probability'] is None if b['mean_probability'] is None else abs(a['mean_probability']-float(Fraction(b['mean_probability'])))<=0.0000000050001),'native calibration differs from reference')
    return {'cases':n,'brier_exact':str(f),'brier_decimal_8':result['brier'],'budget':budget,'selected_ids':selected,'selected_true':sum(labels[k] for k in selected),'observed_positive':sum(labels.values()),'calibration':bins}
def replay(c):
    h=ZERO;events=[];q=cb=None;answer_pin=None;attempts={};labels=None;truth_sha=None
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==h and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid event')
        if seq==1:
            need(set(e)=={'challenge','answer_pin'} and type(e['challenge']) is str and pin(e['answer_pin']),'invalid initial challenge')
            cb=bytes.fromhex(e['challenge']);q=challenge(cb);answer_pin=e['answer_pin']
        elif e.get('kind')=='submit':
            need(q is not None and labels is None and set(e)=={'kind','attempt','submission'} and e['attempt'] in q['attempts'] and e['attempt'] not in attempts and type(e['submission']) is str,'invalid or repeated attempt')
            b=bytes.fromhex(e['submission']);need(len(b)<=LIMIT,'submission exceeds limit');attempts[e['attempt']]=(sha(b),submission(b,cb,q))
        elif e.get('kind')=='reveal':
            need(q is not None and labels is None and set(e)=={'kind','answer'} and set(attempts)==set(q['attempts']) and type(e['answer']) is str,'all exact planned attempts required before reveal')
            b=bytes.fromhex(e['answer']);need(len(b)<=LIMIT and sha(b)==answer_pin,'answer pin mismatch');labels=truth(b,cb,q);truth_sha=sha(b)
        else:raise ValueError('unknown event')
        h=d;events.append(e)
    need(q is not None,'empty workspace');return h,q,cb,answer_pin,attempts,labels,truth_sha
def append(c,h,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;b=enc(e);d=sha(enc([seq,h,sha(b)]));c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,h,b,d));replay(c);return d
def report(h,q,cb,answer_pin,attempts,labels,truth_sha):
    need(labels is not None,'answer not revealed')
    base=metrics(q,cb,{k:500 for k in labels},labels,q['budget'])
    reports={}
    for k,(digest,p) in attempts.items():
        m=metrics(q,cb,p,labels,q['budget']);delta=Fraction(m['brier_exact'])-Fraction(base['brier_exact'])
        reports[k]={'submission_sha256':digest,'metrics':m,'brier_delta_vs_half':str(delta)}
    return {'schema':SCHEMA,'credit':CREDIT,'head':h,'challenge_sha256':sha(cb),'answer_sha256':truth_sha,'constant_half':base,'attempts':reports}
def bundle(h,q,cb,answer_pin,attempts,labels,truth_sha):
    r=report(h,q,cb,answer_pin,attempts,labels,truth_sha)
    page='<html lang="en"><meta charset="utf-8"><title>SpotLedger Classroom</title><h1>'+html.escape(q['title'])+'</h1><p>'+html.escape(CREDIT)+'</p><p>Fictional exercise, not model or learner certification.</p><table><thead><tr><th scope="col">Attempt</th><th scope="col">Exact Brier</th><th scope="col">Delta vs constant 0.5</th><th scope="col">True in toy review list</th></tr></thead><tbody>'
    for k,v in sorted(r['attempts'].items()):
        m=v['metrics'];page+='<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in (k,m['brier_exact'],v['brier_delta_vs_half'],m['selected_true']))+'</tr>'
    files={'report.json':enc(r),'review.html':(page+'</tbody></table></html>\n').encode()}
    files['SHA256SUMS']=''.join(sha(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode();o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,v,compresslevel=9)
    return o.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=Path,required=True);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('challenge',type=Path);a.add_argument('--pin',required=True);a.add_argument('--answer-pin',required=True)
    for n in ('challenge','submit','status','reveal','report','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n=='submit':a.add_argument('attempt');a.add_argument('input',type=Path);a.add_argument('--pin',required=True)
        if n=='reveal':a.add_argument('answer',type=Path)
        if n in ('export','verify'):a.add_argument('output',type=Path)
    q=p.parse_args()
    try:
        if q.cmd=='init':
            b=read(q.challenge,q.pin);challenge(b);need(pin(q.answer_pin),'invalid answer pin');fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':append(c,ZERO,{'challenge':b.hex(),'answer_pin':q.answer_pin})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd in ('submit','reveal'):c.execute('BEGIN IMMEDIATE')
                h,x,cb,answer_pin,attempts,labels,truth_sha=replay(c);need(h==q.head,'stale workspace head')
                if q.cmd=='challenge':out={'challenge_sha256':sha(cb),'challenge':x}
                elif q.cmd=='status':out={'head':h,'attempts':[{ 'id':k,'submitted':k in attempts} for k in x['attempts']],'answer_revealed':labels is not None}
                elif q.cmd=='submit':
                    b=read(q.input,q.pin);submission(b,cb,x);out={'head':append(c,h,{'kind':'submit','attempt':q.attempt,'submission':b.hex()})}
                elif q.cmd=='reveal':
                    need(set(attempts)==set(x['attempts']) and labels is None,'all planned attempts required before reveal');b=read(q.answer,answer_pin);truth(b,cb,x);out={'head':append(c,h,{'kind':'reveal','answer':b.hex()})}
                elif q.cmd=='report':out=report(h,x,cb,answer_pin,attempts,labels,truth_sha)
                elif q.cmd=='export':
                    b=bundle(h,x,cb,answer_pin,attempts,labels,truth_sha)
                    with q.output.open('xb') as f:f.write(b)
                    out={'sha256':sha(b),'bytes':len(b)}
                else:
                    b=bundle(h,x,cb,answer_pin,attempts,labels,truth_sha);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(b) and q.output.read_bytes()==b,'report differs from exact replay');out={'verified':True,'sha256':sha(b)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,sqlite3.Error,OverflowError,RecursionError) as e:print('SpotLedger Classroom: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
