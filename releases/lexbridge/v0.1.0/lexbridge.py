"""Offline English–German Fluent translation memory and reviewed patch export."""
import argparse,collections,hashlib,itertools,json,math,re,sys,unicodedata,zipfile
from pathlib import Path
CREATOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN={'en':'a5f12639758c21705cce5a3291f7861703bb42f2','de':'3b8b172d86378ccef7c2748a4b7bc24859a0f7c1'}
ID=r'[A-Za-z][A-Za-z0-9-]*'
KEY=re.compile(r'^'+ID+r'(?:\.'+ID+r')?$')
BASE=re.compile(r'^('+ID+r')\s*=\s*(.*)$')
ATTR=re.compile(r'^\s+\.('+ID+r')\s*=\s*(.*)$')
HOME=Path(__file__).resolve().parent
def stable(x):return (json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
    def unique(kv):
        d={}
        for k,v in kv:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(Path(p).read_bytes(),object_pairs_hook=unique)
def plain(s):
    return type(s) is str and 1<=len(s)<=350 and s.strip()==s and not any(c in s for c in '{}<>\r\n') and s.isprintable()
def parse(text):
    rows={};name=None;key=None;value=None
    def save():
        if key is not None and plain(value):
            if key in rows:raise ValueError('duplicate supported Fluent key '+key)
            rows[key]=value
    for line in text.splitlines():
        b=BASE.fullmatch(line);a=ATTR.fullmatch(line)
        if b:
            save()
            name,value=b.groups();key=name
        elif a and name:
            save()
            attr,value=a.groups();key=name+'.'+attr
        elif not line or not line[0].isspace():
            save();name=key=value=None
        else:
            value=None
    save()
    return rows
def norm(x):
    return ' '.join(re.findall(r"[^\W_]+",unicodedata.normalize('NFKC',x).casefold()))
def grams(x):
    x=' '+x+' '
    return set(x[i:i+3] for i in range(len(x)-2))
def vocab(memory):
    gram=collections.Counter(g for r in memory for g in grams(norm(r['en'])))
    return {g:round(math.log((len(memory)+1)/(1+n))+1,8) for g,n in sorted(gram.items()) if n>=2}
def unpack(src):
    out={}
    with zipfile.ZipFile(src) as z:
        if len(z.namelist())>200 or not all(x.file_size<150000 for x in z.infolist()):raise ValueError('invalid corpus size')
        m=json.loads(z.read('SOURCE-MANIFEST.json'))
        if m['pins']!=PIN:raise ValueError('wrong corpus pins')
        paths=[p for group in m['groups'].values() for p in group]
        if len(paths)!=len(set(paths)) or set(m['groups'])!={'train','development','test'}:raise ValueError('overlapping release modules')
        for group,files in m['groups'].items():
            aligned=[]
            for p in files:
                pp={}
                for l in PIN:
                    key=l+'/'+p;data=z.read(key)
                    if sha(data)!=m['files'][key]['sha256']:raise ValueError('source byte mismatch '+key)
                    pp[l]=parse(data.decode('utf-8'))
                aligned.extend({'path':p,'key':id,'en':en,'de':pp['de'][id]} for id,en in pp['en'].items() if norm(en) and id in pp['de'] and norm(pp['de'][id]))
            out[group]=aligned
    return out
def prepared(memory,idf):
    if type(memory) is not list or not 1<=len(memory)<=6000:raise ValueError('invalid translation memory')
    out=[]
    for r in memory:
        if not plain(r['en']) or not plain(r['de']):continue
        n=norm(r['en']);g=grams(n)
        out.append((r,n,set(n.split()),g,math.fsum(idf.get(x,1) for x in g)))
    return out
def matrix(text,index,idf):
    n=norm(text);t=set(n.split());g=grams(n); gm=math.fsum(idf.get(x,1) for x in g); result=[]
    for r,n2,t2,g2,gm2 in index:
        common=t&t2
        common_g=g&g2
        if not common and not common_g:continue
        j=len(common)/max(1,len(t|t2))
        if common_g:
            wg=math.fsum(idf.get(x,1) for x in common_g)
            k=wg/(gm+gm2-wg)
        else:k=0
        bias=min(len(n),len(n2))/max(1,len(n),len(n2))
        result.append((r,j,k,bias,n==n2))
    return result
def rank(rows,mix,limit=3,floor=0):
    rated=sorted(rows,key=lambda v:(not v[4],-round((1-mix)*v[1]+mix*v[2],10),-v[3],v[0]['path'],v[0]['key']))
    seen=set();ret=[]
    for r,j,k,b,exact in rated:
        if not exact and (1-mix)*j+mix*k < floor:continue
        candidate=norm(r['de'])
        if candidate in seen:continue
        seen.add(candidate)
        ret.append({'translation':r['de'],'source_label':r['en'],'path':r['path'],'key':r['key'],'mode':'same_normalized_source' if exact else 'fuzzy_review','score':round((1-mix)*j+mix*k,8)})
        if len(ret)==limit:break
    return ret
def audit(w,messages,memory):
    if type(w) is not dict or w.get('creator')!=CREATOR or w.get('family')!='lexbridge-weighted-trigram-v1' or w.get('mix') not in (0,.25,.5,.75,1) or w.get('review_floor') not in (0,.25,.35,.45,.55,.65) or not isinstance(w.get('idf'),dict) or w.get('memory_sha256')!=sha(stable(memory)):
        raise ValueError('unknown weights format or translation-memory checksum mismatch')
    if type(messages) is not dict or not 1<=len(messages)<=2000:raise ValueError('expected 1 to 2000 source messages')
    ix=prepared(memory,w['idf']);out=[]
    for key,source in sorted(messages.items()):
        if not KEY.fullmatch(key) or not plain(source):
            raise ValueError('messages must have valid IDs and single-line plain-text values; unsupported Fluent syntax must stay in manual review')
        r=rank(matrix(source,ix,w['idf']),w['mix'],floor=w['review_floor'])
        out.append({'key':key,'source':source,'suggestions':r,'status':'review' if r else 'no_candidate'})
    return out
def export(messages,decisions):
    if type(messages) is not dict or type(decisions) is not list or len(decisions)>2000:raise ValueError('invalid export documents')
    accepted={};seen=set()
    for d in decisions:
        if type(d) is not dict or set(d)!={'key','source','translation','approved'} or type(d['approved']) is not bool:
            raise ValueError('invalid approval record')
        k=d['key']
        if type(k) is not str or not KEY.fullmatch(k) or k in seen or k not in messages or not plain(d['source']) or messages[k]!=d['source'] or not plain(d['translation']):
            raise ValueError('stale, duplicate, invalid or unsupported approval')
        seen.add(k)
        if d['approved']:accepted[k]=d['translation']
    if not accepted:raise ValueError('no explicitly approved translations')
    out=[]
    for base in sorted({k.split('.')[0] for k in accepted}):
        out.append(base+' ='+(' '+accepted[base] if base in accepted else ''))
        for k in sorted(k for k in accepted if k.startswith(base+'.')):
            out.append('    .'+k.split('.')[1]+' = '+accepted[k])
    return '\n'.join(out)+'\n'
def eval_matrix(ms,mix,floor=0):
    hit=first=exact=present=fuzzy_only=fuzzy_hit=0
    for q,rows in ms:
        truth=norm(q['de']);cc=rank(rows,mix,floor=floor)
        hit+=truth in {norm(a['translation']) for a in cc}
        first+=bool(cc and norm(cc[0]['translation'])==truth)
        exact+=bool(cc and cc[0]['mode']=='same_normalized_source' and norm(cc[0]['translation'])==truth)
        present+=bool(cc)
        fuzzy_only+=bool(cc and all(a['mode']=='fuzzy_review' for a in cc))
        fuzzy_hit+=bool(cc and all(a['mode']=='fuzzy_review' for a in cc) and truth in {norm(a['translation']) for a in cc})
    return dict(rows=len(ms),exact_source_top1_correct=exact,top1_reference=first,top3_reference=hit,rows_with_suggestion=present,fuzzy_only_rows=fuzzy_only,fuzzy_only_top3_reference=fuzzy_hit)
def train(src):
    g=unpack(src)
    # Keep at most one copy of identical English/German pairs, retaining verifiable provenance.
    seen={};memory=[]
    for q in g['train']:
        k=(norm(q['en']),norm(q['de']))
        if k not in seen:memory.append(q);seen[k]=True
    idf=vocab(memory);ix=prepared(memory,idf)
    m={k:[(q,matrix(q['en'],ix,idf)) for q in g[k]] for k in ('development','test')}
    dev={str(a):eval_matrix(m['development'],a) for a in (0,.25,.5,.75,1)}
    mix=max((0,.25,.5,.75,1),key=lambda x:(dev[str(x)]['top3_reference'],dev[str(x)]['top1_reference'],-x))
    floors=(0,.25,.35,.45,.55,.65)
    dev_floors={str(f):eval_matrix(m['development'],mix,f) for f in floors}
    target=max(v['top3_reference'] for v in dev_floors.values())-1
    floor=max(f for f in floors if dev_floors[str(f)]['top3_reference']>=target)
    w={'review_floor':floor,'creator':CREATOR,'family':'lexbridge-weighted-trigram-v1','mix':mix,'idf':idf,'memory_sha256':sha(stable(memory))}
    q=next(k for k,c in m['test'] if c and norm(k['de']) in {norm(j['translation']) for j in rank(c,mix,floor=floor)})
    example={q['key']:q['en']}
    aligned=dict(held_out_sha256=sha(stable(g['test'])),source_sha256=sha(Path(src).read_bytes()),rows={k:len(s) for k,s in g.items()},train_memory_rows=len(memory),
                 development=dev,development_floors=dev_floors,selected_mix=mix,selected_floor=floor,heldout={'selected':eval_matrix(m['test'],mix,floor),'unfiltered_weighted':eval_matrix(m['test'],mix),'token_jaccard':eval_matrix(m['test'],0)},holdout_split='disjoint source modules, naturally recurring interface phrases allowed')
    return {'weights':w,'memory':memory,'evaluation':aligned,'example':example,'example-result':audit(w,example,memory),'example-origin':q,'approval-example':[{'key':q['key'],'source':q['en'],'translation':q['de'],'approved':True}]}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    q=s.add_parser('train');q.add_argument('corpus');q.add_argument('output',type=Path)
    q=s.add_parser('extract');q.add_argument('fluent',type=Path)
    q=s.add_parser('review');q.add_argument('messages');q.add_argument('--weights',default=HOME/'verified-run/weights.json');q.add_argument('--memory',default=HOME/'verified-run/memory.json')
    q=s.add_parser('export');q.add_argument('messages');q.add_argument('decisions');q.add_argument('output',type=Path)
    a=p.parse_args()
    try:
        if a.cmd=='train':
            result=train(a.corpus);a.output.mkdir()
            for key,value in result.items():(a.output/(key+'.json')).write_bytes(stable(value))
        elif a.cmd=='extract':sys.stdout.write(stable(parse(a.fluent.read_text())).decode())
        elif a.cmd=='review':sys.stdout.write(stable(audit(read(a.weights),read(a.messages),read(a.memory))).decode())
        else:
            payload=export(read(a.messages),read(a.decisions))
            with a.output.open('x',encoding='utf8',newline='\n') as f:f.write(payload)
    except (OSError,TypeError,ValueError,KeyError,zipfile.BadZipFile) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
