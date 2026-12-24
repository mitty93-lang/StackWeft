"""SyntaxWeft Editor: local, explicit annotation-only draft corrections."""
import argparse,csv,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
import syntaxweft as original
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='syntaxweft.editor.v1'
ZERO='0'*64
LIMIT=2_000_000
FIELDS={'UPOS':3,'HEAD':6,'DEPREL':7}
def need(x,m):
    if not x:raise ValueError(m)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None
def parse(b):
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def read(path,h):
    need(pin(h) and path.is_file() and not path.is_symlink() and path.stat().st_size<=LIMIT,'invalid source/pin')
    b=path.read_bytes();need(sha(b)==h,'source pin mismatch');return b
def source(b):
    need(1<=len(b)<=LIMIT,'invalid source size')
    text=b.decode('utf-8');rows=text.split('\n')
    need(len(rows)<=10000 and all(len(r)<=4096 for r in rows) and '\r' not in text and '\x00' not in text,'source must be bounded LF text')
    result,_=original.audit(b)
    return rows,result
def patch(b,pb):
    rows,prior=source(b);q=parse(pb)
    need(type(q) is dict and set(q)=={'schema','source_sha256','changes'} and q['schema']==SCHEMA and q['source_sha256']==sha(b) and type(q['changes']) is list and 1<=len(q['changes'])<=5000,'invalid patch/source binding')
    seen=set();original_rows=rows.copy();details=[]
    for r in q['changes']:
        need(type(r) is dict and set(r)=={'line','token_id','field','before','after'} and type(r['line']) is int and 1<=r['line']<=len(rows) and type(r['field']) is str and r['field'] in FIELDS and type(r['token_id']) is str and re.fullmatch('[1-9][0-9]{0,5}',r['token_id']) and all(type(r[k]) is str and 1<=len(r[k])<=128 and r[k].isprintable() and '\t' not in r[k] for k in ('before','after')),'invalid patch entry')
        line=r['line']-1;col=FIELDS[r['field']];key=(line,col)
        fields=original_rows[line].split('\t')
        need(not original_rows[line].startswith('#') and len(fields)==10 and fields[0]==r['token_id'] and fields[col]==r['before'] and r['before']!=r['after'] and key not in seen,'mismatched line/token/old field, no-op or duplicate edit')
        v=r['after'];k=r['field']
        need((k=='UPOS' and v in original.TAGS) or (k=='HEAD' and re.fullmatch('0|[1-9][0-9]{0,5}',v)) or (k=='DEPREL' and re.fullmatch('[a-z]+(?::[a-z]+)*',v)),'invalid annotation value')
        edited=rows[line].split('\t');edited[col]=v;rows[line]='\t'.join(edited);seen.add(key);details.append(r)
    result='\n'.join(rows).encode('utf-8');need(len(result)<=LIMIT,'candidate exceeds size limit')
    # Independent preservation invariant: every unselected field and all nonword rows stay exact.
    for i,(a,z) in enumerate(zip(original_rows,rows)):
        if a==z:continue
        x,y=a.split('\t'),z.split('\t');need(len(x)==len(y)==10 and all(u==v or (i,j) in seen for j,(u,v) in enumerate(zip(x,y))),'unexpected nonselected change')
    after,_=original.audit(result)
    return result,sorted(details,key=lambda r:(r['line'],FIELDS[r['field']])),prior,after
def replay(c):
    head=ZERO;events=[];b=None;drafts=[];review=None
    for seq,parent,body,d in c.execute('SELECT seq,parent,body,digest FROM events ORDER BY seq'):
        need(seq==len(events)+1 and parent==head and type(body) is bytes and pin(d) and sha(enc([seq,parent,sha(body)]))==d,'ledger chain mismatch')
        e=parse(body);need(type(e) is dict and enc(e)==body,'invalid canonical event')
        if seq==1:
            need(set(e)=={'source'} and type(e['source']) is str,'invalid source event')
            b=bytes.fromhex(e['source']);source(b)
        elif e.get('kind')=='draft':
            need(b is not None and set(e)=={'kind','patch','patch_sha256'} and type(e['patch']) is str and pin(e['patch_sha256']),'invalid draft event')
            pb=bytes.fromhex(e['patch']);need(len(pb)<=LIMIT and sha(pb)==e['patch_sha256'],'patch pin mismatch')
            result,changes,prior,after=patch(b,pb);drafts.append((d,e,result,changes,prior,after));review=None
        elif e.get('kind')=='review':
            need(set(e)=={'kind','draft','decision'} and drafts and e['draft']==drafts[-1][0] and e['decision'] in ('ready','hold') and review is None,'invalid or repeated decision')
            need(e['decision']!='ready' or not drafts[-1][5]['issues'],'unresolved native audit findings');review=e['decision']
        else:raise ValueError('unknown event')
        head=d;events.append(e)
    need(b is not None,'empty workspace')
    return head,b,drafts,review
def append(c,head,e):
    seq=c.execute('SELECT count(*) FROM events').fetchone()[0]+1;body=enc(e);d=sha(enc([seq,head,sha(body)]))
    c.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,head,body,d));replay(c);return d
def describe(d):
    return {'draft_sha256':d[0],'patch_sha256':d[1]['patch_sha256'],'candidate_sha256':sha(d[2]),'changes':d[3],'source_audit':d[4],'candidate_audit':d[5]}
def compare(a,b):
    x={(r['line'],r['field']):r for r in a[3]};y={(r['line'],r['field']):r for r in b[3]}
    ans=[]
    for k in sorted(set(x)|set(y)):
        before=x.get(k);after=y.get(k)
        if before!=after:ans.append({'line':k[0],'field':k[1],'previous':before,'current':after,'change':'added' if before is None else 'removed' if after is None else 'revised'})
    return {'from':a[0],'to':b[0],'changes':ans,'previous_issues':a[5]['issues'],'current_issues':b[5]['issues']}
def bundle(head,b,drafts,review):
    need(drafts and review=='ready' and not drafts[-1][5]['issues'],'complete explicitly ready draft required')
    d=drafts[-1];receipt={'schema':SCHEMA,'credit':CREDIT,'head':head,'source_sha256':sha(b),'review':'ready',**describe(d)}
    h='<html lang="en"><meta charset="utf-8"><title>SyntaxWeft Editor</title><h1>Explicit annotation repair report</h1><p>'+html.escape(CREDIT)+'</p><table><thead><tr><th scope="col">Line</th><th scope="col">Token ID</th><th scope="col">Field</th><th scope="col">Before</th><th scope="col">After</th></tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(r[k]))+'</td>' for k in ('line','token_id','field','before','after'))+'</tr>' for r in d[3])+'</tbody></table></html>\n'
    files={'corrected.conllu':d[2],'receipt.json':enc(receipt),'review.html':h.encode()};files['SHA256SUMS']=''.join(sha(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode()
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w') as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,v,compresslevel=9)
    return o.getvalue()
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--db',required=True,type=Path);s=cli.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('source',type=Path);a.add_argument('--pin',required=True)
    for n in ('status','locate','draft','compare','review','export','verify'):
        a=s.add_parser(n);a.add_argument('--head',required=True)
        if n=='locate':a.add_argument('line',type=int)
        if n=='draft':a.add_argument('patch',type=Path);a.add_argument('--pin',required=True)
        if n=='review':a.add_argument('decision',choices=['ready','hold']);a.add_argument('--draft-pin',required=True)
        if n in ('export','verify'):a.add_argument('output',type=Path)
    q=cli.parse_args()
    try:
        if q.cmd=='init':
            b=read(q.source,q.pin);source(b);fd=os.open(q.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with sqlite3.connect(q.db) as c:
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,parent TEXT NOT NULL,body BLOB NOT NULL,digest TEXT NOT NULL UNIQUE)')
                out={'head':append(c,ZERO,{'source':b.hex()})}
        else:
            need(pin(q.head) and q.db.is_file() and not q.db.is_symlink(),'invalid workspace/head')
            with sqlite3.connect(q.db) as c:
                if q.cmd in ('draft','review'):c.execute('BEGIN IMMEDIATE')
                head,b,drafts,review=replay(c);need(head==q.head,'stale workspace head')
                if q.cmd=='status':out={'head':head,'source_sha256':sha(b),'source_audit':source(b)[1],'draft':describe(drafts[-1]) if drafts else None,'review':review}
                elif q.cmd=='locate':
                    rows,_=source(b);need(1<=q.line<=len(rows),'line outside source')
                    r=rows[q.line-1].split('\t');need(len(r)==10 and re.fullmatch('[1-9][0-9]{0,5}',r[0]),'not a regular word row')
                    out={'line':q.line,'token_id':r[0],'form':r[1],'fields':{k:r[j] for k,j in FIELDS.items()}}
                elif q.cmd=='draft':
                    pb=read(q.patch,q.pin);patch(b,pb);d=append(c,head,{'kind':'draft','patch':pb.hex(),'patch_sha256':sha(pb)})
                    out={'head':d,'draft_sha256':d}
                elif q.cmd=='compare':
                    need(len(drafts)>=2,'requires two drafts');out=compare(drafts[-2],drafts[-1])
                elif q.cmd=='review':out={'head':append(c,head,{'kind':'review','draft':q.draft_pin,'decision':q.decision})}
                elif q.cmd=='export':
                    raw=bundle(head,b,drafts,review)
                    with q.output.open('xb') as f:f.write(raw)
                    out={'sha256':sha(raw),'bytes':len(raw)}
                else:
                    raw=bundle(head,b,drafts,review);need(q.output.is_file() and not q.output.is_symlink() and q.output.stat().st_size==len(raw) and q.output.read_bytes()==raw,'export differs from exact replay');out={'verified':True,'sha256':sha(raw)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,IndexError,OSError,sqlite3.Error,UnicodeError,OverflowError,RecursionError) as e:print('SyntaxWeft Editor: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
