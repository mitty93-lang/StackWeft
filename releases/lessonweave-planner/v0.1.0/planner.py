"""LessonWeave Planner: offline authored curriculum sequencing and separated editions."""
import argparse,collections,csv,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
from lessonweave import ACTIONS
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='lessonweave.planner.v1'
ZERO='0'*64
LIMIT=2_000_000
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None
def ident(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',x) is not None
def txt(x):return type(x) is str and 1<=len(x)<=1000 and x.isprintable() and bool(x.strip())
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
    need(len(b)<=LIMIT,'source size exceeds limit');q=parse(b)
    need(type(q) is dict and set(q)=={'schema','title','budget_minutes','objectives','activities'} and q['schema']==SCHEMA and txt(q['title']) and type(q['budget_minutes']) is int and 1<=q['budget_minutes']<=600,'invalid curriculum')
    need(type(q['objectives']) is list and 1<=len(q['objectives'])<=100 and type(q['activities']) is list and 1<=len(q['activities'])<=500,'invalid objectives/activities')
    goals={};acts={}
    for r in q['objectives']:
        need(type(r) is dict and set(r)=={'id','title','required','requires'} and ident(r['id']) and r['id'] not in goals and txt(r['title']) and type(r['required']) is bool and type(r['requires']) is list and all(ident(x) for x in r['requires']) and len(set(r['requires']))==len(r['requires']),'invalid or duplicate objective')
        goals[r['id']]=r
    deg={k:len(v['requires']) for k,v in goals.items()};out=collections.defaultdict(list)
    for k,r in goals.items():
        for dep in r['requires']:
            need(dep in goals and dep!=k,'unknown/self prerequisite');out[dep].append(k)
    todo=collections.deque(k for k,v in deg.items() if v==0);seen=0
    while todo:
        k=todo.popleft();seen+=1
        for z in out[k]:
            deg[z]-=1
            if deg[z]==0:todo.append(z)
    need(seen==len(goals),'prerequisite cycle')
    for r in q['activities']:
        need(type(r) is dict and set(r)=={'id','objective','action','minutes','prompt','answer','facilitator_note'} and ident(r['id']) and r['id'] not in acts and r['objective'] in goals and type(r['action']) is str and r['action'] in ACTIONS and type(r['minutes']) is int and 1<=r['minutes']<=600 and all(txt(r[k]) for k in ('prompt','answer','facilitator_note')),'invalid or repeated activity')
        acts[r['id']]=r
    need(set(goals)<={r['objective'] for r in acts.values()},'objective lacks an authored activity')
    return q,goals,acts
def evaluate(goals,acts,budget,selected):
    need(type(selected) is list and 1<=len(selected)<=500 and all(ident(k) and k in acts for k in selected) and len(set(selected))==len(selected),'unknown, repeated or empty activity selection')
    rows=[];covered=set();minutes=0;findings=[]
    for k in selected:
        a=acts[k];g=goals[a['objective']]
        missing=sorted(set(g['requires'])-covered)
        if missing:findings.append({'kind':'prerequisite-not-earlier','activity':k,'objectives':missing})
        minutes+=a['minutes'];covered.add(g['id'])
        rows.append({'activity':k,'objective':g['id'],'action':a['action'],'minutes':a['minutes'],'end_minute':minutes})
    if minutes>budget:findings.append({'kind':'budget-exceeded','minutes':minutes,'budget':budget})
    missing=sorted(k for k,r in goals.items() if r['required'] and k not in covered)
    if missing:findings.append({'kind':'required-objectives-missing','objectives':missing})
    return {'rows':rows,'total_minutes':minutes,'budget_minutes':budget,'covered':sorted(covered),'findings':findings,'complete':not findings}
def replay(c):
    head=ZERO;events=[];q=goals=acts=data=None;plans=[];review=None
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==head and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid canonical event')
        if seq==1:
            need(set(e)=={'source'} and type(e['source']) is str,'invalid source event');data=bytes.fromhex(e['source']);q,goals,acts=source(data)
        elif e.get('kind')=='draft':
            need(set(e)=={'kind','selected','selection_sha256','selection_bytes'} and pin(e['selection_sha256']) and type(e['selection_bytes']) is str and q is not None,'draft evidence invalid')
            raw=bytes.fromhex(e['selection_bytes']);need(len(raw)<=LIMIT and sha(raw)==e['selection_sha256'] and parse(raw)==e['selected'],'selection source replay mismatch')
            plans.append((d,e,evaluate(goals,acts,q['budget_minutes'],e['selected'])));review=None
        elif e.get('kind')=='review':
            need(set(e)=={'kind','plan','decision'} and plans and e['plan']==plans[-1][0] and e['decision'] in ('ready','hold') and review is None,'invalid or repeated review')
            need(e['decision']!='ready' or plans[-1][2]['complete'],'incomplete plan cannot be marked ready');review=e['decision']
        else:raise ValueError('unknown event')
        head=d;events.append(e)
    need(q is not None,'empty workspace');return head,q,goals,acts,data,plans,review
def append(c,head,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;b=enc(e);d=sha(enc([seq,head,sha(b)]))
    c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,head,b,d));replay(c);return d
def bundle(head,q,goals,acts,data,plans,review,edition):
    need(plans and review=='ready' and plans[-1][2]['complete'] and edition in ('teacher','learner'),'a complete explicitly ready plan is required')
    pid,e,result=plans[-1]
    rows=[]
    for k in e['selected']:
        a=acts[k];r={x:a[x] for x in ('id','objective','action','minutes','prompt')};r['objective_title']=goals[a['objective']]['title']
        if edition=='teacher':r.update(answer=a['answer'],facilitator_note=a['facilitator_note'])
        rows.append(r)
    obj={'schema':SCHEMA,'credit':CREDIT,'edition':edition,'title':q['title'],'head':head,'source_sha256':sha(data),'plan_sha256':pid,'total_minutes':result['total_minutes'],'activities':rows}
    h='<html lang="en"><meta charset="utf-8"><title>LessonWeave '+edition+'</title><h1>'+html.escape(q['title'])+'</h1><p>'+html.escape(CREDIT)+'</p><p>'+edition+' edition. '+str(result['total_minutes'])+' minutes.</p><ol>'
    for r in rows:
        h+='<li><h2>'+html.escape(r['objective_title'])+'</h2><p>'+html.escape(r['prompt'])+'</p><p>'+str(r['minutes'])+' minutes</p>'
        if edition=='teacher':h+='<p>Answer: '+html.escape(r['answer'])+'</p><p>Facilitator: '+html.escape(r['facilitator_note'])+'</p>'
        h+='</li>'
    files={edition+'.json':enc(obj),edition+'.html':(h+'</ol></html>\n').encode()}
    files['SHA256SUMS']=''.join(sha(b)+'  '+k+'\n' for k,b in sorted(files.items())).encode()
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,b in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
    return o.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=Path,required=True);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('source',type=Path);a.add_argument('--pin',required=True)
    for n in ('catalogue','draft','status','compare','review','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n=='draft':a.add_argument('selection',type=Path);a.add_argument('--pin',required=True)
        if n=='review':a.add_argument('decision',choices=['ready','hold']);a.add_argument('--plan-pin',required=True)
        if n in ('export','verify'):a.add_argument('edition',choices=['learner','teacher']);a.add_argument('output',type=Path)
    q=p.parse_args()
    try:
        if q.cmd=='init':
            b=read(q.source,q.pin);source(b)
            fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':append(c,ZERO,{'source':b.hex()})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd in ('draft','review'):c.execute('BEGIN IMMEDIATE')
                head,src,goals,acts,data,plans,review=replay(c);need(head==q.head,'stale workspace head')
                if q.cmd=='catalogue':out={'title':src['title'],'budget_minutes':src['budget_minutes'],'objectives':list(goals.values()),'activities':[{k:v for k,v in a.items() if k not in ('answer','facilitator_note')} for a in acts.values()]}
                elif q.cmd=='draft':
                    b=read(q.selection,q.pin);selected=parse(b)
                    e={'kind':'draft','selected':selected,'selection_sha256':sha(b),'selection_bytes':b.hex()}
                    out={'head':append(c,head,e)}
                    out['plan_sha256']=out['head']
                elif q.cmd=='status':
                    need(plans,'no draft');out={'head':head,'plan_sha256':plans[-1][0],'review':review,'assessment':plans[-1][2]}
                elif q.cmd=='compare':
                    need(len(plans)>=2,'requires two drafts');a,b=plans[-2:];old,new=a[1]['selected'],b[1]['selected']
                    out={'before':a[0],'after':b[0],'added':[x for x in new if x not in old],'removed':[x for x in old if x not in new],'retained_position_changed':[x for x in new if x in old and old.index(x)!=new.index(x)],'before_minutes':a[2]['total_minutes'],'after_minutes':b[2]['total_minutes'],'before_findings':a[2]['findings'],'after_findings':b[2]['findings']}
                elif q.cmd=='review':out={'head':append(c,head,{'kind':'review','plan':q.plan_pin,'decision':q.decision})}
                elif q.cmd=='export':
                    b=bundle(head,src,goals,acts,data,plans,review,q.edition)
                    with q.output.open('xb') as f:f.write(b)
                    out={'sha256':sha(b),'bytes':len(b)}
                else:
                    b=bundle(head,src,goals,acts,data,plans,review,q.edition);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(b) and q.output.read_bytes()==b,'edition differs from exact replay');out={'verified':True,'sha256':sha(b)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,sqlite3.Error,OverflowError,RecursionError) as e:print('LessonWeave Planner: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
