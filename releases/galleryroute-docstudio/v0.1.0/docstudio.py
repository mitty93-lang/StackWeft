"""GalleryRoute DocStudio: offline authored local documentation gallery."""
import argparse,collections,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
from galleryroute import clean
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='galleryroute.docstudio.v1'
ZERO='0'*64
LIMIT=2_000_000
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None
def ident(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',x) is not None
def text(x,limit=1000):return type(x) is str and 1<=len(x)<=limit and bool(x.strip()) and x.isprintable()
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
    need(type(q) is dict and set(q)=={'schema','title','sections','pages'} and q['schema']==SCHEMA and text(q['title']) and type(q['sections']) is list and 1<=len(q['sections'])<=50 and type(q['pages']) is list and 1<=len(q['pages'])<=300,'invalid documentation source')
    sections={};pages={}
    for r in q['sections']:
        need(type(r) is dict and set(r)=={'id','title'} and ident(r['id']) and r['id'] not in sections and text(r['title']),'invalid or repeated section')
        sections[r['id']]=r
    for r in q['pages']:
        need(type(r) is dict and set(r)=={'id','title','summary','body','links'} and ident(r['id']) and r['id'] not in pages and text(r['title']) and text(r['summary'],2000) and type(r['body']) is str and 1<=len(r['body'])<=12000 and bool(r['body'].strip()) and all(x in '\n\t' or x.isprintable() for x in r['body']) and type(r['links']) is list and len(r['links'])<=50 and all(ident(x) for x in r['links']) and len(set(r['links']))==len(r['links']) and r['id'] not in r['links'],'invalid page or duplicate/self link')
        pages[r['id']]=r
    # Broken source references are retained as review findings; they cannot appear in an exported selected page.
    return q,sections,pages
def layout(b,lb):
    q,sections,pages=source(b);p=parse(lb)
    need(type(p) is dict and set(p)=={'schema','source_sha256','sections','excluded'} and p['schema']==SCHEMA and p['source_sha256']==sha(b) and type(p['sections']) is list and type(p['excluded']) is list and all(ident(k) and k in pages for k in p['excluded']) and len(set(p['excluded']))==len(p['excluded']),'invalid layout/source anchor')
    seen=set();assigned={};ordered=[]
    for r in p['sections']:
        need(type(r) is dict and set(r)=={'section','pages'} and ident(r['section']) and r['section'] in sections and r['section'] not in seen and type(r['pages']) is list and all(ident(k) and k in pages for k in r['pages']),'invalid layout section/page')
        seen.add(r['section'])
        for k in r['pages']:
            need(k not in assigned and k not in p['excluded'],'duplicate/excluded page assignment')
            assigned[k]=r['section'];ordered.append(k)
    findings=[]
    if set(sections)!=seen:findings.append({'kind':'omitted-sections','ids':sorted(set(sections)-seen)})
    missing=sorted(set(pages)-set(assigned)-set(p['excluded']))
    if missing:findings.append({'kind':'undecided-pages','ids':missing})
    if not assigned:findings.append({'kind':'empty-gallery'})
    for k in ordered:
        for dest in pages[k]['links']:
            if dest not in assigned:findings.append({'kind':'link-target-not-selected','page':k,'target':dest,'target_state':'excluded' if dest in p['excluded'] else 'undecided' if dest in pages else 'missing'})
    return p,{'assigned':assigned,'order':ordered,'excluded':p['excluded'],'findings':findings,'complete':not findings}
def replay(c):
    head=ZERO;events=[];sources=[];designs=[];review=None
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==head and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid event bytes')
        if e.get('kind')=='source':
            need(set(e)=={'kind','source'} and type(e['source']) is str,'invalid source event')
            b=bytes.fromhex(e['source']);source(b);sources.append((d,b));designs=[];review=None
        elif e.get('kind')=='layout':
            need(sources and set(e)=={'kind','layout','layout_sha256'} and type(e['layout']) is str and pin(e['layout_sha256']),'invalid layout event')
            lb=bytes.fromhex(e['layout']);need(len(lb)<=LIMIT and sha(lb)==e['layout_sha256'],'layout pin mismatch')
            p,r=layout(sources[-1][1],lb);designs.append((d,e,p,r));review=None
        elif e.get('kind')=='review':
            need(set(e)=={'kind','layout','decision'} and designs and e['layout']==designs[-1][0] and e['decision'] in ('ready','hold') and review is None,'invalid or repeated review')
            need(e['decision']!='ready' or designs[-1][3]['complete'],'incomplete/broken layout cannot be ready');review=e['decision']
        else:raise ValueError('unknown event')
        head=d;events.append(e)
    need(sources,'empty workspace');return head,sources,designs,review
def append(c,head,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;b=enc(e);d=sha(enc([seq,head,sha(b)]))
    c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,head,b,d));replay(c);return d
def search(pages,query):
    need(text(query,300),'invalid query');terms=set(clean(query));need(terms,'no search terms')
    ans=[]
    for k,r in pages.items():
        hits=sorted(terms&set(clean(r['title']+' '+r['summary']+' '+r['body'])))
        if hits:ans.append({'id':k,'title':r['title'],'matched':hits})
    return sorted(ans,key=lambda r:(-len(r['matched']),r['id']))[:50]
def compare(a,b):
    _,sa,pa=source(a);_,sb,pb=source(b);ans=[]
    for k in sorted(set(pa)|set(pb)):
        x=pa.get(k);y=pb.get(k);h1=None if x is None else sha(enc(x));h2=None if y is None else sha(enc(y))
        ans.append({'id':k,'state':'added' if x is None else 'removed' if y is None else 'unchanged' if h1==h2 else 'changed','before':h1,'after':h2})
    return {'before_source':sha(a),'after_source':sha(b),'pages':ans,'section_changes':sorted(k for k in set(sa)|set(sb) if sa.get(k)!=sb.get(k))}
def bundle(head,sources,designs,review):
    need(designs and designs[-1][3]['complete'] and review=='ready','complete explicitly ready layout needed')
    b=sources[-1][1];q,sections,pages=source(b);d=designs[-1];p=d[2];selected=d[3]['assigned'];title=html.escape(q['title'])
    prefix='<html lang="en"><meta charset="utf-8"><title>'+title+'</title>'
    index=prefix+'<h1>'+title+'</h1><p>'+html.escape(CREDIT)+'</p>'
    files={}
    for sect in p['sections']:
        index+='<h2>'+html.escape(sections[sect['section']]['title'])+'</h2><ul>'
        for k in sect['pages']:
            r=pages[k];index+='<li><a href="pages/'+k+'.html">'+html.escape(r['title'])+'</a>: '+html.escape(r['summary'])+'</li>'
            page=prefix+'<nav><a href="../index.html">Contents</a></nav><h1>'+html.escape(r['title'])+'</h1><p>'+html.escape(r['summary'])+'</p><pre>'+html.escape(r['body'])+'</pre><h2>Related pages</h2><ul>'
            for dest in r['links']:page+='<li><a href="'+dest+'.html">'+html.escape(pages[dest]['title'])+'</a></li>'
            files['pages/'+k+'.html']=(page+'</ul></html>\n').encode()
        index+='</ul>'
    files['index.html']=(index+'</html>\n').encode()
    files['search-index.json']=enc([{'id':k,'section':selected[k],'title':pages[k]['title'],'summary':pages[k]['summary'],'terms':sorted(set(clean(pages[k]['title']+' '+pages[k]['summary']+' '+pages[k]['body'])))} for k in d[3]['order']])
    files['receipt.json']=enc({'schema':SCHEMA,'credit':CREDIT,'head':head,'source_sha256':sha(b),'layout_sha256':d[1]['layout_sha256'],'draft_sha256':d[0],'sections':p['sections'],'excluded':p['excluded'],'page_hashes':{k:sha(enc(pages[k])) for k in sorted(selected)}})
    files['SHA256SUMS']=''.join(sha(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode()
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,v,compresslevel=9)
    return o.getvalue()
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--db',type=Path,required=True);s=cli.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('source',type=Path);a.add_argument('--pin',required=True)
    for n in ('import','status','find','layout','review','compare','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n in ('import','layout'):a.add_argument('input',type=Path);a.add_argument('--pin',required=True)
        if n=='find':a.add_argument('query')
        if n=='review':a.add_argument('decision',choices=['ready','hold']);a.add_argument('--layout-pin',required=True)
        if n in ('export','verify'):a.add_argument('output',type=Path)
    q=cli.parse_args()
    try:
        if q.cmd=='init':
            b=read(q.source,q.pin);source(b)
            fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':append(c,ZERO,{'kind':'source','source':b.hex()})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd in ('import','layout','review'):c.execute('BEGIN IMMEDIATE')
                head,sources,designs,review=replay(c);need(head==q.head,'stale workspace head')
                b=sources[-1][1];src,sections,pages=source(b)
                if q.cmd=='import':
                    v=read(q.input,q.pin);source(v);out={'head':append(c,head,{'kind':'source','source':v.hex()})}
                elif q.cmd=='status':out={'head':head,'source_sha256':sha(b),'sections':list(sections.values()),'pages':[{'id':k,'title':v['title'],'links':v['links']} for k,v in sorted(pages.items())],'layout':None if not designs else {'draft_sha256':designs[-1][0],**designs[-1][3]},'review':review}
                elif q.cmd=='find':out={'matches':search(pages,q.query)}
                elif q.cmd=='layout':
                    v=read(q.input,q.pin);layout(b,v);d=append(c,head,{'kind':'layout','layout':v.hex(),'layout_sha256':sha(v)})
                    out={'head':d,'draft_sha256':d}
                elif q.cmd=='review':out={'head':append(c,head,{'kind':'review','layout':q.layout_pin,'decision':q.decision})}
                elif q.cmd=='compare':
                    need(len(sources)>=2,'requires two source versions');out=compare(sources[-2][1],b)
                elif q.cmd=='export':
                    raw=bundle(head,sources,designs,review)
                    with q.output.open('xb') as f:f.write(raw)
                    out={'sha256':sha(raw),'bytes':len(raw)}
                else:
                    raw=bundle(head,sources,designs,review);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(raw) and q.output.read_bytes()==raw,'export differs from exact replay');out={'verified':True,'sha256':sha(raw)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,sqlite3.Error,OverflowError,RecursionError) as e:print('GalleryRoute DocStudio: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
