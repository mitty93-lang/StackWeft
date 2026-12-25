"""CoursePulse Coverage Desk: fictional aggregate classroom coverage archives only."""
import argparse,csv,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
import coursepulse as native
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='coursepulse.coverage.v1'
ZERO='0'*64
LIMIT=2_000_000
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None
def ident(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,49}',x) is not None
def parse(b):
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def read(p,h):
    need(pin(h) and p.is_file() and not p.is_symlink() and p.stat().st_size<=LIMIT,'invalid source or pin')
    b=p.read_bytes();need(sha(b)==h,'source pin mismatch');return b
def plan(b):
    need(len(b)<=LIMIT,'plan size exceeded');q=parse(b)
    need(type(q) is dict and set(q)=={'schema','presentations'} and q['schema']==SCHEMA and type(q['presentations']) is list and 1<=len(q['presentations'])<=30,'invalid plan')
    g={}
    for r in q['presentations']:
        need(type(r) is dict and set(r)=={'course','presentation','weeks'} and ident(r['course']) and ident(r['presentation']) and type(r['weeks']) is int and 1<=r['weeks']<=30,'invalid presentation')
        k=r['course'],r['presentation'];need(k not in g,'duplicate presentation');g[k]=r['weeks']
    return g
def snapshot(b,g):
    need(len(b)<=LIMIT,'snapshot size exceeded');t=b.decode('utf-8');r=csv.reader(io.StringIO(t,newline=''),strict=True)
    need(next(r,None)==native.HEADER,'exact aggregate header required')
    rows=list(r);need(1<=len(rows)<=6300,'invalid snapshot row count')
    for x in rows:
        need(len(x)==4 and ident(x[0]) and ident(x[1]) and re.fullmatch('0|[1-9][0-9]{0,2}',x[2]) and re.fullmatch('0|[1-9][0-9]{0,9}',x[3]),'invalid aggregate row')
        k=x[0],x[1];need(k in g and int(x[2])<7*g[k],'row outside declared presentation/week')
    return native.parse(t)
def weeks(data,g,source_sha,marks):
    out=[]
    for k,n in sorted(g.items()):
        d=data.get(k,{})
        totals=native.weekly(d) if d else []
        for week in range(n):
            days=[{'day':j,'count':d.get(j)} for j in range(week*7,week*7+7)]
            total=totals[week] if week<len(totals) else None
            missing=[r['day'] for r in days if r['count'] is None]
            need((total is None)==bool(missing),'native weekly shape mismatch')
            r={'course':k[0],'presentation':k[1],'week':week,'days':days,'missing_days':missing,'complete_total':total}
            h=sha(enc([source_sha,r]));state=marks.get((k[0],k[1],week))
            out.append({**r,'status':'incomplete' if missing else 'complete','evidence_sha256':h,'mark':state if state else 'unmarked'})
    return out
def replay(c):
    h=ZERO;events=[];g=None;versions=[];marks={};pb=None
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==h and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid event')
        if seq==1:
            need(set(e)=={'plan'} and type(e['plan']) is str,'invalid plan event')
            pb=bytes.fromhex(e['plan']);g=plan(pb)
        elif e.get('kind')=='snapshot':
            need(g is not None and set(e)=={'kind','source'} and type(e['source']) is str,'invalid snapshot event')
            b=bytes.fromhex(e['source']);versions.append((d,b,snapshot(b,g)));marks={}
        elif e.get('kind')=='mark':
            need(set(e)=={'kind','course','presentation','week','evidence_sha256','state'} and versions and type(e['week']) is int and e['state'] in ('checked','deferred') and pin(e['evidence_sha256']),'invalid mark')
            k=e['course'],e['presentation'],e['week'];need(k not in marks,'weekly mark already recorded')
            row=next((q for q in weeks(versions[-1][2],g,sha(versions[-1][1]),marks) if (q['course'],q['presentation'],q['week'])==k),None)
            need(row is not None and row['evidence_sha256']==e['evidence_sha256'] and (e['state']!='checked' or row['status']=='complete'),'week pin mismatch or incomplete week requires defer')
            marks[k]=e['state']
        else:raise ValueError('unknown event')
        h=d;events.append(e)
    need(g is not None,'empty workspace');return h,pb,g,versions,marks
def append(c,h,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;b=enc(e);d=sha(enc([seq,h,sha(b)]))
    c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,h,b,d));replay(c);return d
def changes(g,a,b):
    x=weeks(a[2],g,sha(a[1]),{});y=weeks(b[2],g,sha(b[1]),{});out=[]
    for l,r in zip(x,y):
        delta=[]
        for u,v in zip(l['days'],r['days']):
            if u['count']!=v['count']:delta.append({'day':u['day'],'before':u['count'],'after':v['count'],'state':'arrived' if u['count'] is None else 'missing-now' if v['count'] is None else 'changed'})
        out.append({'course':l['course'],'presentation':l['presentation'],'week':l['week'],'before_total':l['complete_total'],'after_total':r['complete_total'],'before_status':l['status'],'after_status':r['status'],'day_changes':delta})
    return {'before':sha(a[1]),'after':sha(b[1]),'weeks':out}
def bundle(h,pb,g,versions,marks):
    need(versions,'no snapshot');v=versions[-1];rows=weeks(v[2],g,sha(v[1]),marks)
    need(all(r['mark']!='unmarked' for r in rows),'every planned week must be explicitly marked')
    buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\n');w.writerow(['course','presentation','week','status','complete_total','missing_days','mark','evidence_sha256'])
    for r in rows:w.writerow([r['course'],r['presentation'],r['week'],r['status'],'' if r['complete_total'] is None else r['complete_total'],';'.join(map(str,r['missing_days'])),r['mark'],r['evidence_sha256']])
    htm='<html lang="en"><meta charset="utf-8"><title>CoursePulse Coverage Desk</title><h1>Fictional weekly aggregate coverage</h1><p>'+html.escape(CREDIT)+'</p><table><thead><tr><th scope="col">Course</th><th scope="col">Presentation</th><th scope="col">Week</th><th scope="col">Complete total</th><th scope="col">Missing days</th><th scope="col">Mark</th></tr></thead><tbody>'
    for r in rows:htm+='<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in (r['course'],r['presentation'],r['week'],'Missing' if r['complete_total'] is None else r['complete_total'],r['missing_days'],r['mark']))+'</tr>'
    files={'weeks.csv':buf.getvalue().encode(),'evidence.json':enc({'schema':SCHEMA,'credit':CREDIT,'head':h,'plan_sha256':sha(pb),'source_sha256':sha(v[1]),'weeks':rows,'comparison':changes(g,versions[-2],v) if len(versions)>1 else None}),'review.html':(htm+'</tbody></table></html>\n').encode()}
    files['SHA256SUMS']=''.join(sha(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode();o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,v,compresslevel=9)
    return o.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=Path,required=True);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('plan',type=Path);a.add_argument('--pin',required=True)
    for n in ('import','status','mark','compare','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n=='import':a.add_argument('source',type=Path);a.add_argument('--pin',required=True)
        if n=='mark':
            a.add_argument('course');a.add_argument('presentation');a.add_argument('week',type=int);a.add_argument('--state',choices=['checked','deferred'],required=True);a.add_argument('--evidence-pin',required=True)
        if n in ('export','verify'):a.add_argument('output',type=Path)
    q=p.parse_args()
    try:
        if q.cmd=='init':
            b=read(q.plan,q.pin);plan(b);fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':append(c,ZERO,{'plan':b.hex()})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd in ('import','mark'):c.execute('BEGIN IMMEDIATE')
                h,pb,g,versions,marks=replay(c);need(h==q.head,'stale workspace head')
                if q.cmd=='import':
                    b=read(q.source,q.pin);snapshot(b,g);out={'head':append(c,h,{'kind':'snapshot','source':b.hex()})}
                elif q.cmd=='status':
                    need(versions,'no snapshot');out={'head':h,'source_sha256':sha(versions[-1][1]),'weeks':weeks(versions[-1][2],g,sha(versions[-1][1]),marks)}
                elif q.cmd=='mark':out={'head':append(c,h,{'kind':'mark','course':q.course,'presentation':q.presentation,'week':q.week,'evidence_sha256':q.evidence_pin,'state':q.state})}
                elif q.cmd=='compare':need(len(versions)>=2,'requires two snapshots');out=changes(g,versions[-2],versions[-1])
                elif q.cmd=='export':
                    raw=bundle(h,pb,g,versions,marks)
                    with q.output.open('xb') as f:f.write(raw)
                    out={'sha256':sha(raw),'bytes':len(raw)}
                else:
                    raw=bundle(h,pb,g,versions,marks);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(raw) and q.output.read_bytes()==raw,'archive differs from exact replay');out={'verified':True,'sha256':sha(raw)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,sqlite3.Error,csv.Error,UnicodeError,OverflowError,RecursionError) as e:print('CoursePulse Coverage Desk: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
