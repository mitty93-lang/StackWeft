"""Materialize the CPython FAQ benchmark and fit/reproduce complete LexWeft weights."""
import argparse,base64,gzip,hashlib,json,math,re,sys
from pathlib import Path
from collections import Counter
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from lexweft import Index,load_model,parse_records,tokens
PIN="627894459a84be3488a1789919679c997056a03c"
VALID=("faq/general.rst","faq/design.rst")
TEST=("faq/library.rst","faq/programming.rst")
BORDER=re.compile(r"^(?P<a>[-=~^\"#*+])(?P=a){2,}$")

def digest(raw):return hashlib.sha256(raw).hexdigest()

def dump(path,value):
    path.write_text(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n",encoding="utf-8")

def compact(s):
    return " ".join(re.sub(r"(?m)^\s*\.\..*$","",s).split())

def source_text(src,key):
    return gzip.decompress((src/(key.replace("/","_")+".gz")).read_bytes()).decode()

def qa(src,key):
    lines=source_text(src,key).splitlines()
    headings=[(i,line.strip()) for i,line in enumerate(lines[:-1]) if line.strip() and not line.startswith((" ","\t")) and BORDER.fullmatch(lines[i+1].strip()) and len(lines[i+1].strip())>=len(line.strip())]
    for n,(i,h) in enumerate(headings):
        if not h.endswith("?"): continue
        last=headings[n+1][0] if n+1<len(headings) else len(lines)
        body=compact("\n".join(lines[i+2:last]))
        if len(tokens(body))<8: continue
        yield ({"id":f"{key}:{i+1}","source":f"https://github.com/python/cpython/blob/{PIN}/Doc/{key}#L{i+1}",
                "text":body[:15000]},h)

def rows(src,keys):
    return [r for name in keys for r in qa(src,name)]

def corpus(src,out):
    pin=json.loads((src/"pins.json").read_text())
    for key,expected in pin.items():
        z=src/(key.replace("/","_")+".gz")
        if digest(gzip.decompress(z.read_bytes()))!=expected:
            raise ValueError("source hash mismatch: "+key)
    for title,keys in (("validation",VALID),("test",TEST)):
        pairs=rows(src,keys)
        lines="".join(json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n" for r,_ in pairs)
        (out/f"faq-{title}.jsonl.gz").write_bytes(gzip.compress(lines.encode(),compresslevel=9,mtime=0))
        dump(out/f"queries-{title}.json",[{"record":r["id"],"query":q} for r,q in pairs])
    train=[]
    for k in sorted(pin):
        if k in VALID+TEST: continue
        if k.startswith("faq/"):
            train.extend(q+"\n"+r["text"] for r,q in rows(src,[k]))
        else:
            current=[]
            for p in source_text(src,k).split("\n\n"):
                p=compact(p)
                if len(tokens(p))>=8: current.append(p)
            train.extend("\n".join(current[i:i+3]) for i in range(0,len(current),3))
    return train

def scores(model,path,keys,alpha,method):
    idx=Index(model,parse_records(path))
    z=[]
    for r in keys:
        hit,_,_=idx.ranked(r["query"],alpha,method)
        order=[d[1] for d in hit]
        rank=(order.index(r["record"])+1) if r["record"] in order else None
        z.append(rank)
    n=len(z)
    return {"count":n,"hit1":sum(r==1 for r in z),"hit5":sum(r is not None and r<=5 for r in z),
            "mrr":round(math.fsum(1/r for r in z if r)/n,8)}

def candidate(x,vectorizer,dim):
    f=TruncatedSVD(n_components=dim,random_state=27011,n_iter=8).fit(x)
    floats=(f.components_.T).copy()
    # Deterministic integer export. A global scale cancels under normalization.
    ratio=32767.0/np.max(np.abs(floats))
    raw=np.rint(floats*ratio).astype("<i2")
    return {"schema":"lexweft.embedding.v1","dimensions":dim,"terms":list(vectorizer.get_feature_names_out()),
            "idf":[round(v,9) for v in vectorizer.idf_],
            "matrix_i16_le":base64.b64encode(raw.tobytes()).decode("ascii"),
            "architecture":"TF-IDF → fitted truncated SVD projection → unit normalization"}

def train(root,output):
    output.mkdir(parents=True,exist_ok=True)
    docs=corpus(root/"data/upstream",output)
    vec=TfidfVectorizer(tokenizer=tokens,token_pattern=None,lowercase=False,max_features=1700,min_df=2,sublinear_tf=True)
    features=vec.fit_transform(docs)
    val=json.loads((output/"queries-validation.json").read_text())
    test=json.loads((output/"queries-test.json").read_text())
    valid_doc=output/"faq-validation.jsonl.gz";test_doc=output/"faq-test.jsonl.gz"
    assert len(val)>12 and len(test)>30
    options=[]
    caps=[]
    weights=output/"weights.json"
    for d in (24,48):
        model=candidate(features,vec,d)
        dump(weights,model)
        runtime=load_model(weights)
        caps.append(model)
        for a in (.15,.3,.5):
            options.append({"dim":d,"dense_share":a,**scores(runtime,valid_doc,val,a,"hybrid")})
    selection=max(options,key=lambda o:(o["mrr"],o["hit5"],-o["dim"],-o["dense_share"]))
    model=next(m for m in caps if m["dimensions"]==selection["dim"])
    model["hybrid_dense_share"]=selection["dense_share"]
    dump(weights,model)
    runtime=load_model(weights)
    evidence={"training_passages":len(docs),"vocabulary":len(model["terms"]),"source_commit":PIN,
              "validation":options,"selected":selection,
              "holdout":{m:scores(runtime,test_doc,test,selection["dense_share"],m) for m in ("hybrid","dense","lexical")},
              "validation_source_files":list(VALID),"held_out_source_files":list(TEST),
              "corpus_sha256":digest(test_doc.read_bytes()),"queries_sha256":digest((output/"queries-test.json").read_bytes())}
    dump(output/"evaluation.json",evidence)
    return evidence

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    print(json.dumps(train(Path(__file__).resolve().parent,p.parse_args().output),sort_keys=True))

