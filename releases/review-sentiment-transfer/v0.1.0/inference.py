# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Classify English review sentiment with a compact Bernoulli model."""
import base64
import hashlib
import json
import math
import re
import struct
import sys
import unicodedata
import zlib
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DOMAINS=("amazon","imdb","yelp")
TOKEN=re.compile(r"[a-z]+")
DIRECT=re.compile(r"https?://\S+|www\.\S+|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}",re.I)


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)


def unique(items):
    d={}
    for k,v in items:
        if k in d: raise ValueError("duplicate JSON key")
        d[k]=v
    return d


def normalize(s):
    if not isinstance(s,str) or len(s)>8192: raise ValueError("expected a review up to 8,192 characters")
    return " ".join(TOKEN.findall(DIRECT.sub(" ",unicodedata.normalize("NFKC",s).casefold())))


def buckets(text,size,bigrams):
    words=text.split()
    seq=words+([" ".join(x) for x in zip(words,words[1:])] if bigrams else [])
    return sorted({zlib.crc32(x.encode("ascii"))%size for x in seq})


def data(root):
    rows=[];seen=set()
    for domain in DOMAINS:
        p=root/(domain+".tsv")
        if p.stat().st_size>256*1024: raise ValueError("oversized corpus")
        for line in p.read_text(encoding="utf-8").splitlines():
            label,text=line.split("\t",1)
            if label not in ("0","1") or not text or normalize(text)!=text or text in seen:
                raise ValueError("invalid or repeated normalized review")
            seen.add(text)
            rows.append((domain,text,int(label)))
    return rows


def split(rows):
    parts={"train":[],"validation":[],"test":[]}
    for d,x,y in rows:
        part=("test" if d=="yelp" else "validation" if
              hashlib.sha256(("stackweft-review-v1:"+x).encode()).digest()[0]<51 else "train")
        parts[part].append((d,x,y))
    if not all(parts.values()): raise ValueError("empty benchmark split")
    return parts


def fingerprint(rows):
    return hashlib.sha256(canonical(rows).encode()).hexdigest()


def load(path):
    if path.stat().st_size>65536: raise ValueError("oversized model")
    d=json.loads(path.read_bytes(),object_pairs_hook=unique)
    if (not isinstance(d,dict) or d.get("schema")!="stackweft.review-sentiment-transfer.v1"
            or d.get("attribution")!=ATTR or d.get("size") not in (512,1024,2048,4096)
            or type(d.get("size")) is not int or type(d.get("bigrams")) is not bool
            or d.get("tokenizer")!="nfkc-ascii-alpha-crc32-v1"):
        raise ValueError("unsupported model")
    for k,lo,hi in (("bias",-10000,10000),("step",0.0,16.0)):
        v=d.get(k)
        if type(v) not in (int,float) or not lo<=v<=hi or (k=="step" and v<=0):
            raise ValueError("invalid numeric parameters")
    if not isinstance(d.get("int8"),str): raise ValueError("invalid weight encoding")
    try:raw=base64.b64decode(d["int8"],validate=True)
    except ValueError as e:raise ValueError("invalid weight encoding") from e
    if len(raw)!=d["size"]: raise ValueError("invalid coefficient count")
    return dict(d,coefficients=struct.unpack(f"{len(raw)}b",raw))


def predict(d,text):
    s=normalize(text)
    if not s: raise ValueError("review has no usable English tokens")
    return int(d["bias"]+d["step"]*sum(d["coefficients"][i]
                            for i in buckets(s,d["size"],d["bigrams"]))>=0)


def scores(rows,fn):
    tn=tp=fp=fnr=0
    for _,x,y in rows:
        z=fn(x)
        if y:
            if z:tp+=1
            else:fnr+=1
        elif z:fp+=1
        else:tn+=1
    n=len(rows)
    return {"records":n,"correct":tn+tp,"accuracy":round((tn+tp)/n,6),
            "macro_f1":round(((2*tp/max(1,2*tp+fp+fnr))+(2*tn/max(1,2*tn+fp+fnr)))/2,6),
            "confusion":{"tn":tn,"tp":tp,"fp":fp,"fn":fnr}}


def replay(root):
    m=load(root/"weights.json")
    return {k:scores(v,lambda text:predict(m,text)) for k,v in split(data(root)).items()}


if __name__=="__main__":
    print(ATTR,file=sys.stderr)
    try:
        if len(sys.argv)!=3: raise ValueError("usage: inference.py weights.json example.json")
        m=load(Path(sys.argv[1])); p=Path(sys.argv[2])
        if p.stat().st_size>16384: raise ValueError("oversized example")
        print(canonical({"sentiment":"positive" if predict(m,json.loads(p.read_bytes())) else "negative"}))
    except (OSError,ValueError,RecursionError) as err:
        print("inference:",err,file=sys.stderr);sys.exit(2)
