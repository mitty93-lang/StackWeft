"""IndicatorGraph Workbench: local curated catalogue graph, no inferred edges."""
import argparse,collections,csv,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from lexical import tokens,text
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='indicatorgraph.workbench.v1'
ZERO='0'*64
LIMIT=2_000_000
REL={'contains':('collection','item'),'tagged':('item','topic'),'related':('item','item'),'broader':('topic','topic')}
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None
def ident(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',x) is not None
def parse(b):
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON field');d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def triple(e):return e['source'],e['relation'],e['target']
def edge(e,nodes):
    need(type(e) is dict and set(e)=={'id','source','relation','target','evidence'} and all(ident(e[k]) for k in ('id','source','target','evidence')) and type(e['relation']) is str and e['relation'] in REL,'invalid edge shape')
    a,k,b=triple(e)
    need(a in nodes and b in nodes and a!=b and (nodes[a]['kind'],nodes[b]['kind'])==REL[k],'invalid edge endpoint/type')
def acyclic(edges):
    g=collections.defaultdict(list);deg=collections.Counter()
    for e in edges:
        if e['relation']=='broader':
            a,_,b=triple(e);g[a].append(b);deg[b]+=1;deg.setdefault(a,0)
    todo=collections.deque(k for k in deg if deg[k]==0);visited=0
    while todo:
        a=todo.popleft();visited+=1
        for b in g[a]:
            deg[b]-=1
            if deg[b]==0:todo.append(b)
    need(visited==len(deg),'broader topic cycle')
def snapshot(b):
    need(len(b)<=LIMIT,'source exceeds limit');x=parse(b)
    need(type(x) is dict and set(x)=={'schema','nodes','edges'} and x['schema']==SCHEMA and type(x['nodes']) is list and 1<=len(x['nodes'])<=1000 and type(x['edges']) is list and len(x['edges'])<=5000,'invalid source graph')
    nodes={};edges={};triples=set()
    for n in x['nodes']:
        need(type(n) is dict and set(n)=={'id','kind','title'} and ident(n['id']) and n['kind'] in ('collection','item','topic') and n['id'] not in nodes,'invalid or repeated node')
        text(n['title']);nodes[n['id']]=n
    for e in x['edges']:
        edge(e,nodes);need(e['id'] not in edges and triple(e) not in triples,'duplicate baseline edge')
        edges[e['id']]=e;triples.add(triple(e))
    acyclic(list(edges.values()));return nodes,edges
def active(base,proposals):
    return {**base,**{k:v['edge'] for k,v in proposals.items() if v['state']=='accepted'}}
def replay(c):
    head=ZERO;events=[];nodes=None;base={};proposals={};data=None
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==head and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid canonical event')
        if seq==1:
            need(set(e)=={'source'} and type(e['source']) is str,'invalid source event')
            data=bytes.fromhex(e['source']);nodes,base=snapshot(data)
        elif e.get('kind')=='propose':
            need(set(e)=={'kind','edge'} and nodes is not None,'invalid proposal')
            r=e['edge'];edge(r,nodes)
            need(len(proposals)<5000 and r['id'] not in base and r['id'] not in proposals,'existing edge ID or proposal limit')
            live=list(base.values())+[v['edge'] for v in proposals.values() if v['state'] in ('pending','accepted')]
            need(triple(r) not in {triple(x) for x in live},'duplicate active or pending relation')
            proposals[r['id']]={'edge':r,'state':'pending','proposal_sha256':sha(enc(r))}
        elif e.get('kind')=='decision':
            need(set(e)=={'kind','id','proposal_sha256','action'} and e['id'] in proposals and e['action'] in ('accept','reject','withdraw'),'invalid decision')
            v=proposals[e['id']];need(e['proposal_sha256']==v['proposal_sha256'],'proposal pin mismatch')
            need((e['action'] in ('accept','reject') and v['state']=='pending') or (e['action']=='withdraw' and v['state']=='accepted'),'invalid state transition')
            v['state']={'accept':'accepted','reject':'rejected','withdraw':'withdrawn'}[e['action']]
            acyclic(list(active(base,proposals).values()))
        else:raise ValueError('unknown event')
        head=d;events.append(e)
    need(nodes is not None,'empty workspace');return head,nodes,base,proposals,data
def append(c,head,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;b=enc(e);d=sha(enc([seq,head,sha(b)]))
    c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,head,b,d));replay(c);return d
def search(nodes,q):
    terms=set(tokens(q));need(terms,'no indexable query words')
    out=[]
    for k,n in nodes.items():
        hits=sorted(terms&set(tokens(n['title'])))
        if hits:out.append({'id':k,'title':n['title'],'matched':hits})
    return sorted(out,key=lambda r:(-len(r['matched']),r['id']))[:50]
def path(nodes,edges,start,end,relations,maxh):
    need(start in nodes and end in nodes and type(maxh) is int and 0<=maxh<=12 and relations and len(set(relations))==len(relations) and all(r in REL for r in relations),'invalid path query')
    g=collections.defaultdict(list)
    for k,e in edges.items():
        if e['relation'] in relations:g[e['source']].append((e['target'],k))
    q=collections.deque([(start,[])]);seen={start}
    while q:
        n,steps=q.popleft()
        if n==end:return {'reachable':True,'hops':len(steps),'edges':[edges[k] for k in steps]}
        if len(steps)>=maxh:continue
        for v,k in sorted(g[n]):
            if v not in seen:seen.add(v);q.append((v,[*steps,k]))
    return {'reachable':False,'hops':None,'edges':[]}
def bundle(head,nodes,base,proposals,data):
    edges=active(base,proposals);rows=[{'id':k,**e,'status':'baseline' if k in base else 'curator-accepted-local'} for k,e in sorted(edges.items())]
    payload={'schema':SCHEMA,'credit':CREDIT,'head':head,'source_sha256':sha(data),'nodes':[v for _,v in sorted(nodes.items())],'edges':rows,'proposal_states':[v for _,v in sorted(proposals.items())]}
    root=ET.Element('graphml',{'xmlns':'http://graphml.graphdrawing.org/xmlns'})
    for id_,scope,name in [('nt','node','title'),('nk','node','kind'),('er','edge','relation'),('ee','edge','evidence'),('es','edge','status')]:
        ET.SubElement(root,'key',{'id':id_,'for':scope,'attr.name':name,'attr.type':'string'})
    g=ET.SubElement(root,'graph',{'id':'catalogue','edgedefault':'directed'})
    for k,n in sorted(nodes.items()):
        t=ET.SubElement(g,'node',{'id':k});ET.SubElement(t,'data',{'key':'nt'}).text=n['title'];ET.SubElement(t,'data',{'key':'nk'}).text=n['kind']
    for e in rows:
        t=ET.SubElement(g,'edge',{'id':e['id'],'source':e['source'],'target':e['target']})
        for k,f in [('er','relation'),('ee','evidence'),('es','status')]:ET.SubElement(t,'data',{'key':k}).text=e[f]
    buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=['id','source','relation','target','evidence','status'],lineterminator='\n');w.writeheader();w.writerows(rows)
    h='<html lang="en"><meta charset="utf-8"><title>IndicatorGraph Workbench</title><h1>Local catalogue graph</h1><p>'+html.escape(CREDIT)+'</p><table><thead><tr><th scope="col">Source</th><th scope="col">Relation</th><th scope="col">Target</th><th scope="col">Status</th></tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in (nodes[e['source']]['title'],e['relation'],nodes[e['target']]['title'],e['status']))+'</tr>' for e in rows)+'</tbody></table></html>\n'
    files={'graph.json':enc(payload),'graph.graphml':ET.tostring(root,encoding='utf-8',xml_declaration=True),'edges.csv':buf.getvalue().encode(),'review.html':h.encode()}
    files['SHA256SUMS']=''.join(sha(b)+'  '+k+'\n' for k,b in sorted(files.items())).encode()
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,b in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
    return o.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=Path,required=True);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('source',type=Path);a.add_argument('--pin',required=True)
    for n in ('status','find','path','propose','decide','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n=='find':a.add_argument('query')
        if n=='path':
            a.add_argument('start');a.add_argument('end');a.add_argument('--relation',action='append',choices=list(REL));a.add_argument('--max-hops',type=int,default=8)
        if n=='propose':
            for k in ('id','source','relation','target','evidence'):a.add_argument(k)
        if n=='decide':a.add_argument('id');a.add_argument('action',choices=['accept','reject','withdraw']);a.add_argument('--proposal-pin',required=True)
        if n in ('export','verify'):a.add_argument('output',type=Path)
    q=p.parse_args()
    try:
        if q.cmd=='init':
            need(pin(q.pin) and q.source.is_file() and not q.source.is_symlink() and q.source.stat().st_size<=LIMIT,'invalid source/pin')
            b=q.source.read_bytes();need(sha(b)==q.pin,'source pin mismatch');snapshot(b)
            fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':append(c,ZERO,{'source':b.hex()})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd in ('propose','decide'):c.execute('BEGIN IMMEDIATE')
                head,nodes,base,proposals,data=replay(c);need(head==q.head,'stale workspace head')
                if q.cmd=='status':out={'head':head,'nodes':len(nodes),'baseline_edges':len(base),'active_edges':len(active(base,proposals)),'proposals':[v for _,v in sorted(proposals.items())]}
                elif q.cmd=='find':out={'matches':search(nodes,q.query)}
                elif q.cmd=='path':out=path(nodes,active(base,proposals),q.start,q.end,q.relation or list(REL),q.max_hops)
                elif q.cmd=='propose':
                    e={k:getattr(q,k) for k in ('id','source','relation','target','evidence')};out={'head':append(c,head,{'kind':'propose','edge':e}),'proposal_sha256':sha(enc(e))}
                elif q.cmd=='decide':out={'head':append(c,head,{'kind':'decision','id':q.id,'action':q.action,'proposal_sha256':q.proposal_pin})}
                elif q.cmd=='export':
                    b=bundle(head,nodes,base,proposals,data)
                    with q.output.open('xb') as f:f.write(b)
                    out={'sha256':sha(b),'bytes':len(b)}
                else:
                    b=bundle(head,nodes,base,proposals,data);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(b) and q.output.read_bytes()==b,'export differs from exact replay');out={'verified':True,'sha256':sha(b)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,sqlite3.Error,OverflowError,RecursionError) as e:print('IndicatorGraph Workbench: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
