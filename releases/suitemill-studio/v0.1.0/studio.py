"""SuiteMill Studio: offline externally supplied numeric regression campaign."""
import argparse,csv,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
from decimal import Decimal
import suitemill as original
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
ZERO='0'*64
LIMIT=2_000_000
SCHEMA='suitemill.studio.v1'
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None
def label(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',x) is not None
def parse(b):
    def unique(items):
        d={}
        for k,v in items:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=unique,parse_constant=bad)
def read(p,digest):
    need(pin(digest) and p.is_file() and not p.is_symlink() and p.stat().st_size<=LIMIT,'invalid source or expected pin')
    b=p.read_bytes();need(sha(b)==digest,'external pin mismatch');return b
def plan(pb,sb,ib):
    p=parse(pb);s=parse(sb);i=parse(ib)
    need(type(p) is dict and set(p)=={'schema','baseline','candidates','suite_sha256','input_sha256','max_new_failures','max_group_mae_increase'} and p['schema']==SCHEMA,'invalid campaign plan')
    need(label(p['baseline']) and type(p['candidates']) is list and 1<=len(p['candidates'])<=12 and all(label(x) for x in p['candidates']) and len(set(p['candidates']))==len(p['candidates']) and p['baseline'] not in p['candidates'],'invalid run labels')
    need(sha(sb)==p['suite_sha256'] and sha(ib)==p['input_sha256'],'plan anchor mismatch')
    need(type(i) is dict and set(i)=={'cases'} and type(i['cases']) is list and 1<=len(i['cases'])<=5000,'invalid input fixture')
    ids=[]
    for r in i['cases']:
        need(type(r) is dict and set(r)=={'id','fixture'} and type(r['id']) is str and original.KEY.fullmatch(r['id']) and type(r['fixture']) is str and 1<=len(r['fixture'])<=300 and r['fixture'].isprintable(),'invalid fixture row')
        ids.append(r['id'])
    need(len(set(ids))==len(ids),'duplicate input id')
    need(type(s) is dict and s.get('input_sha256')==sha(ib) and type(s.get('cases')) is list,'suite/input mismatch')
    need(all(type(r) is dict and type(r.get('id')) is str for r in s['cases']) and set(ids)=={r['id'] for r in s['cases']},'input and suite case IDs differ')
    # A zero dummy result checks exact original manifest schema; never recorded or used as measured evidence.
    dummy=enc({'schema':'suitemill.predictions.v1','attribution':'schema check only','input_sha256':sha(ib),'weights_sha256':ZERO,'records':[{'id':x,'prediction':0} for x in ids]})
    original.run(sb,dummy)
    need(type(p['max_new_failures']) is int and 0<=p['max_new_failures']<=len(ids),'invalid max new failures')
    need(type(p['max_group_mae_increase']) is dict and set(p['max_group_mae_increase'])==set(s['requirements']) and all(type(v) in (int,float) and 0<=v<=1e6 for v in p['max_group_mae_increase'].values()),'invalid group delta limits')
    return p
def evaluated(sb,b):
    q=parse(b)
    need(type(q) is dict and type(q.get('attribution')) is str and 1<=len(q['attribution'])<=200 and q['attribution'].isprintable(),'invalid producer metadata')
    return original.run(sb,b)
def replay(c):
    head=ZERO;events=[];runs={};p=sb=None;inputs=None
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==head and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid event bytes')
        if seq==1:
            need(set(e)=={'plan','suite','inputs'} and all(type(v) is str for v in e.values()),'invalid plan event')
            pb,sb,inputs=(bytes.fromhex(e[k]) for k in ('plan','suite','inputs'))
            p=plan(pb,sb,inputs)
        else:
            need(p is not None and set(e)=={'label','predictions'} and e['label'] in [p['baseline'],*p['candidates']] and e['label'] not in runs and type(e['predictions']) is str,'invalid or duplicate run event')
            b=bytes.fromhex(e['predictions']);need(len(b)<=LIMIT,'oversized predictions')
            result=evaluated(sb,b);runs[e['label']]=result
        head=d;events.append(e)
    need(p is not None,'empty workspace');return head,p,sb,runs
def append(c,head,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;b=enc(e);d=sha(enc([seq,head,sha(b)]))
    c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,head,b,d));replay(c);return d
def diff(p,runs,candidate):
    need(candidate in p['candidates'] and p['baseline'] in runs and candidate in runs,'baseline or requested candidate missing')
    a,b=(runs[k] for k in (p['baseline'],candidate));rows=[]
    for x,y in zip(a['cases'],b['cases']):
        need(x['id']==y['id'] and x['group']==y['group'],'case alignment mismatch')
        state=('new-failure' if x['within_tolerance'] and not y['within_tolerance'] else 'recovered' if not x['within_tolerance'] and y['within_tolerance'] else 'still-pass' if y['within_tolerance'] else 'still-fail')
        rows.append({'id':x['id'],'group':x['group'],'baseline_error':x['absolute_error'],'candidate_error':y['absolute_error'],'state':state})
    n=sum(x['state']=='new-failure' for x in rows);gates={};reasons=[]
    if a['status']!='pass':reasons.append('baseline-not-passing')
    if b['status']!='pass':reasons.append('candidate-suite-failed')
    if n>p['max_new_failures']:reasons.append('new-failure-limit')
    for k in sorted(a['groups']):
        x,y=a['groups'][k],b['groups'][k]
        d=None if x['mean_absolute_error'] is None or y['mean_absolute_error'] is None else Decimal(str(y['mean_absolute_error']))-Decimal(str(x['mean_absolute_error']))
        fail=d is None or d>Decimal(str(p['max_group_mae_increase'][k]))
        if fail:reasons.append('group-mae-limit:'+k)
        gates[k]={'baseline':x,'candidate':y,'delta_mae':None if d is None else str(d),'allowed_increase':p['max_group_mae_increase'][k],'held':fail}
    return {'baseline':p['baseline'],'candidate':candidate,'baseline_predictions':a['predictions_sha256'],'candidate_predictions':b['predictions_sha256'],'new_failures':n,'recovered':sum(x['state']=='recovered' for x in rows),'rows':rows,'groups':gates,'gate':'hold' if reasons else 'pass','reasons':reasons}
def overview(p,runs):
    return [{'label':k,'status':runs[k]['status'] if k in runs else 'missing','comparison':diff(p,runs,k)['gate'] if k!=p['baseline'] and k in runs and p['baseline'] in runs else None} for k in [p['baseline'],*p['candidates']]]
def bundle(head,p,sb,runs):
    need(set(runs)=={p['baseline'],*p['candidates']},'campaign incomplete')
    results=[diff(p,runs,k) for k in p['candidates']]
    c=io.StringIO(newline='');w=csv.DictWriter(c,fieldnames=['candidate','id','group','baseline_error','candidate_error','state'],lineterminator='\n');w.writeheader()
    for r in results:w.writerows({'candidate':r['candidate'],**x} for x in r['rows'])
    h='<html lang="en"><meta charset="utf-8"><title>SuiteMill Studio report</title><h1>Offline numeric test campaign</h1><p>'+html.escape(CREDIT)+'</p><table><thead><tr><th scope="col">Run</th><th scope="col">Suite</th><th scope="col">Comparison gate</th></tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in r.values())+'</tr>' for r in overview(p,runs))+'</tbody></table></html>\n'
    files={'comparisons.csv':c.getvalue().encode(),'review.html':h.encode(),'receipt.json':enc({'schema':SCHEMA,'credit':CREDIT,'head':head,'suite_sha256':sha(sb),'plan':p,'run_receipts':runs,'comparisons':results,'overview':overview(p,runs)})}
    files['SHA256SUMS']=''.join(sha(b)+'  '+k+'\n' for k,b in sorted(files.items())).encode()
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,b in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
    return o.getvalue()
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--db',type=Path,required=True);s=cli.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init')
    for k in ('plan','suite','inputs'):a.add_argument(k,type=Path);a.add_argument('--'+k+'-pin',required=True)
    for n in ('record','status','compare','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n=='record':a.add_argument('label');a.add_argument('predictions',type=Path);a.add_argument('--pin',required=True)
        if n=='compare':a.add_argument('candidate')
        if n in ('export','verify'):a.add_argument('output',type=Path)
    q=cli.parse_args()
    try:
        if q.cmd=='init':
            pb,sb,ib=(read(getattr(q,k),getattr(q,k+'_pin')) for k in ('plan','suite','inputs'));plan(pb,sb,ib)
            fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':append(c,ZERO,{'plan':pb.hex(),'suite':sb.hex(),'inputs':ib.hex()})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd=='record':c.execute('BEGIN IMMEDIATE')
                head,p,sb,runs=replay(c);need(head==q.head,'stale workspace head')
                if q.cmd=='record':
                    b=read(q.predictions,q.pin);out={'head':append(c,head,{'label':q.label,'predictions':b.hex()})}
                elif q.cmd=='status':out={'head':head,'runs':overview(p,runs)}
                elif q.cmd=='compare':out=diff(p,runs,q.candidate)
                elif q.cmd=='export':
                    b=bundle(head,p,sb,runs)
                    with q.output.open('xb') as f:f.write(b)
                    out={'sha256':sha(b),'bytes':len(b)}
                else:
                    b=bundle(head,p,sb,runs);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(b) and q.output.read_bytes()==b,'export differs from exact replay');out={'verified':True,'sha256':sha(b)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,sqlite3.Error,ArithmeticError,RecursionError) as e:print('SuiteMill Studio: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
