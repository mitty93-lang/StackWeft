"""LexWeft: local embeddings and evidence-linked text search."""
import argparse,base64,gzip,struct,json,math,re,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent
WORD=re.compile(r"[a-z][a-z0-9_]{1,39}")
STOP=set("a about an and are as at be because by can could did do does for from had has have how i if in into is it its may of on or our so some than that the their them then there these they this those to up use used was we were what when where which who will with would you your".split())
def tokens(text):
    return [x for x in WORD.findall(text.lower()) if x not in STOP]

def bounded_bytes(path,limit):
    with (gzip.open(path,"rb") if path.suffix==".gz" else path.open("rb")) as f:
        raw=f.read(limit+1)
    if len(raw)>limit:
        raise ValueError(f"{path.name} exceeds {limit} unpacked bytes")
    return raw

def mul(a,b):
    return math.fsum(x*y for x,y in zip(a,b,strict=True))

def norm(v):
    d=math.sqrt(mul(v,v))
    return [x/d for x in v] if d else v

def load_model(path):
    m=json.loads(bounded_bytes(path,4_000_000))
    if not isinstance(m,dict):
        raise ValueError("invalid model root")
    dim=m.get("dimensions")
    vocab=m.get("terms")
    if m.get("schema")!="lexweft.embedding.v1" or type(dim) is not int or not 4<=dim<=96 or not isinstance(vocab,list) or not 10<=len(vocab)<=5000:
        raise ValueError("invalid model schema")
    if any(not isinstance(t,str) or WORD.fullmatch(t) is None for t in vocab) or len(set(vocab))!=len(vocab):
        raise ValueError("duplicate or invalid model terms")
    weight=m.get("idf")
    if not isinstance(weight,list) or len(weight)!=len(vocab) or any(type(w) not in (float,int) or not 0<float(w)<=32 for w in weight):
        raise ValueError("invalid IDF scaling")
    raw=base64.b64decode(m["matrix_i16_le"],validate=True)
    if len(raw)!=2*dim*len(vocab):
        raise ValueError("invalid matrix shape")
    rows=zip(vocab,weight,struct.iter_unpack("<"+"h"*dim,raw),strict=True)
    return dim,{term:(idf,row) for term,idf,row in rows}

def vector(model,text):
    dim,rows=model
    v=[0.0]*dim
    count=Counter(tokens(text))
    known=0
    for term,n in sorted(count.items()):
        if term not in rows: continue
        known+=n
        idf,row=rows[term]
        factor=(1+math.log(n))*idf
        for i,w in enumerate(row): v[i]+=factor*w
    return norm(v),known,sum(count.values())

def parse_records(path):
    lines=bounded_bytes(path,4_000_000).decode("utf-8").splitlines()
    if not 1<=len(lines)<=1500:
        raise ValueError("corpus must contain 1–1500 nonempty JSONL records")
    ids=set(); docs=[]
    for num,line in enumerate(lines,1):
        r=json.loads(line)
        if not isinstance(r,dict) or not all(isinstance(r.get(k),str) and r[k].strip() for k in ("id","source","text")):
            raise ValueError(f"record {num}: need nonempty id, source and text strings")
        if r["id"] in ids or len(r["id"])>200 or len(r["source"])>500 or len(r["text"])>15000:
            raise ValueError(f"record {num}: duplicate id or field limit exceeded")
        ids.add(r["id"]);docs.append({k:r[k] for k in ("id","source","text")})
    return docs

class Index:
    def __init__(self,model,docs):
        self.model=model
        self.docs=docs
        self.count=[Counter(tokens(d["text"])) for d in docs]
        self.length=[sum(c.values()) for c in self.count]
        self.mean=max(sum(self.length)/len(docs),1)
        self.df=Counter(w for c in self.count for w in c)
        self.v=[vector(model,d["text"])[0] for d in docs]

    def ranked(self,text,alpha,mode):
        qvec,known,count=vector(self.model,text)
        q=Counter(tokens(text))
        lex=[]
        dense=[]
        for frequency,length,embedding in zip(self.count,self.length,self.v,strict=True):
            saturation=1.2*(0.25+0.75*length/self.mean)
            terms=[]
            for w in sorted(q):
                if w in frequency:
                    tf=frequency[w]
                    inverse=math.log1p((len(self.docs)-self.df[w]+0.5)/(self.df[w]+0.5))
                    terms.append(inverse*tf*2.2/(tf+saturation))
            lex.append(math.fsum(terms))
            dense.append(max(mul(qvec,embedding),0.0) if known else 0.0)
        scale=max(lex,default=0) or 1
        if not known and not any(lex):
            return [],known,count
        if mode=="dense" and not known:
            return [],known,count
        scores=[]
        for i,(l,d) in enumerate(zip(lex,dense,strict=True)):
            value=l if mode=="lexical" else d if mode=="dense" else alpha*d+(1-alpha)*l/scale
            if value>0:
                scores.append((value,self.docs[i]["id"],i,l,d))
        return sorted(scores,key=lambda s:(-s[0],s[1])),known,count

    def search(self,text,alpha,mode,limit):
        results,known,count=self.ranked(text,alpha,mode)
        selected=[{"id":doc["id"],"source":doc["source"],
                   "excerpt":doc["text"][:240],"score":round(s,8),
                   "lexical":round(l,8),"dense_cosine_positive":round(d,8)}
                  for s,_,i,l,d in results[:limit] for doc in [self.docs[i]]]
        return {"method":mode,"known_tokens":known,"filtered_tokens":count,"results":selected}

def query_batch(path):
    rows=json.loads(bounded_bytes(path,300_000))
    if not isinstance(rows,list) or not 1<=len(rows)<=300:
        raise ValueError("expected 1–300 query strings or query records")
    result = [x.get("query") if isinstance(x,dict) else x for x in rows]
    if any(not isinstance(q,str) or not q.strip() or len(q)>8000 for q in result):
        raise ValueError("invalid batch query")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weights",type=Path,default=ROOT/"verified-run/weights.json")
    s=p.add_subparsers(dest="mode",required=True)
    e=s.add_parser("embed",help="display a normalized vector and in-vocabulary count")
    e.add_argument("query")
    q=s.add_parser("search",help="rank supplied JSONL documents; never fetch their source fields")
    q.add_argument("query")
    q.add_argument("--corpus",type=Path,default=ROOT/"data/faq-test.jsonl.gz")
    q.add_argument("--top",type=int,default=5)
    q.add_argument("--method",choices=["hybrid","dense","lexical"],default="hybrid")
    b=s.add_parser("batch",help="search several queries against one in-memory index")
    b.add_argument("queries",type=Path)
    b.add_argument("--corpus",type=Path,default=ROOT/"data/faq-test.jsonl.gz")
    b.add_argument("--top",type=int,default=3)
    b.add_argument("--method",choices=["hybrid","dense","lexical"],default="hybrid")
    a=p.parse_args()
    if (a.mode!="batch" and not 1<=len(a.query.strip())<=8000) or (a.mode in ("search","batch") and not 1<=a.top<=40):
        p.error("query or top limit out of range")
    try:
        model=load_model(a.weights)
        if a.mode=="embed":
            v,known,count=vector(model,a.query)
            result={"dimensions":model[0],"embedding":[round(x,8) for x in v],
                    "filtered_tokens":count,"known_tokens":known}
        else:
            params=json.loads(bounded_bytes(a.weights,4_000_000))
            alpha=params["hybrid_dense_share"]
            if type(alpha) not in (float,int) or not 0<=alpha<=1:
                raise ValueError("invalid hybrid weight")
            index=Index(model,parse_records(a.corpus))
            if a.mode=="search":
                result=index.search(a.query,alpha,a.method,a.top)
            else:
                result={"searches":[{"query_number":i,**index.search(q,alpha,a.method,a.top)} for i,q in enumerate(query_batch(a.queries),1)]}
        print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,RecursionError) as exc:
        p.exit(2,f"lexweft: {exc}\n")
    return 0

if __name__=="__main__":
    sys.exit(main())

