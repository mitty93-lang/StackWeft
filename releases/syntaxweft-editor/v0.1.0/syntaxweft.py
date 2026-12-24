"""SyntaxWeft: offline corpus QA and sequence labelling."""
import argparse, gzip, hashlib, json, math, re, sys, unicodedata
from collections import Counter
from pathlib import Path

TAGS = tuple("ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X".split())
WORD_ID = re.compile(r"[1-9][0-9]*$")
RANGE_ID = re.compile(r"([1-9][0-9]*)-([1-9][0-9]*)$")
EMPTY_ID = re.compile(r"([0-9]+)\.([1-9][0-9]*)$")
LIMIT = 48 * 1024 * 1024

def load(path, limit=LIMIT):
    with open(path, 'rb') as stream:
        data = stream.read(limit+1)
    if len(data)>limit:
        raise ValueError("input exceeds size limit")
    return data

def audit(data):
    text = data.decode('utf-8')
    issues, sentences, block = [], [], []
    def issue(line, code):
        issues.append({"line":line,"code":code})
    if not text or not text.endswith('\n\n'):
        issue(0,'final_sentence_boundary')
    if '\r' in text or '\x00' in text or not unicodedata.is_normalized('NFC',text):
        issue(0,'noncanonical_encoding')
    def process(rows):
        words, spans, empty, last, seen = {}, [], {}, 0, set()
        for line, raw in rows:
            if raw.startswith('#'):
                if seen: issue(line,'late_comment')
                continue
            f=raw.split('\t')
            if len(f)!=10 or not all(f):
                issue(line,'field_count_or_empty'); continue
            if any(' ' in f[k] for k in (0,3,4,5,6,7,8)):
                issue(line,'space_in_structured_field')
            if f[0] in seen:
                issue(line,'duplicate_id'); continue
            seen.add(f[0])
            if WORD_ID.fullmatch(f[0]):
                n=int(f[0])
                if n!=last+1: issue(line,'word_order')
                last=n; words[n]=(line,f)
            elif (m:=RANGE_ID.fullmatch(f[0])):
                a,b=map(int,m.groups())
                spans.append((a,b,line))
                if not (a==last+1 and b>a and f[2:9]==['_']*7):
                    issue(line,'range_order_or_fields')
            elif (m:=EMPTY_ID.fullmatch(f[0])):
                a,b=map(int,m.groups())
                if a!=last or b!=empty.get(a,0)+1 or f[6:8]!=['_','_'] or f[8]=='_':
                    issue(line,'empty_node_order_or_fields')
                empty[a]=b
            else:
                issue(line,'invalid_id')
        if not words: issue(rows[0][0],'no_words')
        end=0
        for a,b,line in spans:
            if a<=end or a not in words or b not in words: issue(line,'range_overlap_or_missing')
            end=b
        graph={}
        for n,(line,f) in words.items():
            if f[3] not in TAGS: issue(line,'unknown_upos')
            if f[6]=='0' or WORD_ID.fullmatch(f[6]):
                h=int(f[6])
                if h and h not in words: issue(line,'missing_head')
                graph[n]=h
                if (h==0)!=(f[7]=='root'): issue(line,'root_relation_mismatch')
            else: issue(line,'invalid_head')
        if graph and sum(h==0 for h in graph.values())!=1: issue(rows[0][0],'root_count')
        done=set()
        for n in graph:
            trail=set(); q=n
            while q in graph and q not in done:
                if q in trail:
                    issue(words[q][0],'dependency_cycle'); break
                trail.add(q); q=graph[q]
            done.update(trail)
        sentences.append([(f[1],f[3]) for _,f in words.values()])
    for line,row in enumerate(text.split('\n'),1):
        if row: block.append((line,row))
        elif block: process(block); block=[]
    if block: process(block)
    return {"sentences":len(sentences),"word_tokens":sum(map(len,sentences)),"issues":issues},sentences

def features(tokens,i):
    word=tokens[i]
    w=word.casefold()
    def key(k,s):
        return hashlib.blake2b((k+'\0'+s).encode(),digest_size=8).hexdigest()
    return (key('w',w), key('s2',w[-2:]),key('s3',w[-3:]),key('p2',w[:2]),
            key('f',str((word.isupper(),word.istitle(),any(c.isdecimal() for c in word), '-' in word,
                           unicodedata.category(word[0]),min(len(word),10)))),
            key('l',tokens[i-1].casefold() if i else '\0'),key('r',tokens[i+1].casefold() if i+1<len(tokens) else '\0'))

def validate(m):
    if type(m) is not dict or m.get('schema')!='syntaxweft.pos.v1' or tuple(m.get('tags',()))!=TAGS:
        raise ValueError('invalid model schema')
    n=len(TAGS)
    def valid(v):
        return isinstance(v,list) and len(v)==n and all(type(x) is int and 0<=x<100000000 for x in v)
    if not valid(m.get('prior')) or min(m['prior'])<1 or not isinstance(m.get('trans'),list) or len(m['trans'])!=n+1 or not all(map(valid,m['trans'])):
        raise ValueError('invalid model counts')
    for key in ('emissions','lexicon'):
        d=m.get(key)
        if not isinstance(d,dict) or len(d)>1000000 or not all(re.fullmatch(r'[0-9a-f]{16}',k) and valid(v) for k,v in d.items()):
            raise ValueError('invalid feature counts')
    scales=m.get('scales')
    if not isinstance(scales,list) or len(scales)!=8 or not all(type(x) in (int,float) and math.isfinite(x) and 0<=x<=10 for x in scales):
        raise ValueError('invalid model scales')
    return m

def decoder(m):
    n=len(TAGS)
    prior=[(c+1)/(sum(m['prior'])+n) for c in m['prior']]
    tr=[[m['scales'][7]*math.log((v+1)/(sum(row)+n)) for v in row] for row in m['trans']]
    def decode(keys, baseline=False):
        if baseline:
            return [max(range(n),key=(m['lexicon'].get(k[0],m['prior'])).__getitem__) for k in keys]
        backs=[]; prev=None
        for f in keys:
            scores=[math.log(p) for p in prior]
            for k,s in zip(f,m['scales'][:7]):
                c=m['emissions'].get(k)
                if c and s:
                    mass=sum(c)+8
                    for idx in range(n):
                        scores[idx]+=s*math.log((c[idx]+8*prior[idx])/(mass*prior[idx]))
            if prev is None: prev=[s+t for s,t in zip(scores,tr[n])]; continue
            choices=[]; nxt=[]
            for j in range(n):
                q=max(range(n),key=lambda k: prev[k]+tr[k][j])
                choices.append(q); nxt.append(scores[j]+prev[q]+tr[q][j])
            prev=nxt; backs.append(choices)
        if prev is None: return []
        out=[max(range(n),key=prev.__getitem__)]
        for back in reversed(backs): out.append(back[out[-1]])
        return out[::-1]
    return decode

def predict(model, request):
    if not isinstance(request,dict) or set(request)!={'tokens'} or not isinstance(request['tokens'],list):
        raise ValueError("input must be an object with tokens array")
    tokens=request['tokens']
    if not 1<=len(tokens)<=512 or any(type(t) is not str or not 1<=len(t)<=128 or not t.strip() or any(unicodedata.category(c) in ('Cs','Cc') for c in t) for t in tokens):
        raise ValueError("provide 1–512 nonblank tokens, up to 128 characters each without control characters")
    pred=decoder(model)([features(tokens,i) for i in range(len(tokens))])
    return {'tags':[{'token':x,'upos':TAGS[t]} for x,t in zip(tokens,pred)]}

def read_model(path):
    raw=load(path,24*1024*1024)
    if raw.startswith(b'\x1f\x8b'):
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            raw=stream.read(24*1024*1024+1)
        if len(raw)>24*1024*1024: raise ValueError('expanded weights exceed size limit')
    return validate(json.loads(raw))

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    qa=sub.add_parser('audit');qa.add_argument('input')
    tag=sub.add_parser('tag');tag.add_argument('input');tag.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json.gz')
    a=parser.parse_args(argv)
    try:
        if a.command=='audit':
            result,_=audit(load(a.input))
            print(json.dumps(result,ensure_ascii=False,sort_keys=True))
            return 2 if result['issues'] else 0
        model=read_model(a.weights)
        print(json.dumps(predict(model,json.loads(load(a.input,1024*1024))),ensure_ascii=False,sort_keys=True))
        return 0
    except (ValueError,OSError,UnicodeError,EOFError) as exc:
        print(str(exc),file=sys.stderr); return 2

if __name__=='__main__': raise SystemExit(main())
