"""StoryGauge by Synthicsoft Labs LLC: classify historic article share counts."""
import argparse
import json
import math
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
COLS=("n_tokens_title","n_tokens_content","num_hrefs","num_self_hrefs","num_imgs","num_videos","average_token_length","num_keywords")


def read(path):
    with Path(path).open("rb") as f:
        b=f.read(4_194_305)
    if len(b)>4_194_304:
        raise ValueError("Input exceeds 4 MiB.")
    def unique(rows):
        d={}
        for k,v in rows:
            if k in d:
                raise ValueError("Duplicate JSON key.")
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=unique)


def number(x,lo,hi):
    return type(x) in (int,float) and lo<=x<=hi


def validate(model):
    if not isinstance(model,dict) or model.get("schema")!="stackweft.storygauge.v1" or model.get("columns")!=list(COLS):
        raise ValueError("Unexpected model schema.")
    for key,lo,hi in (("means",0,20),("scales",1e-7,30)):
        v=model[key]
        if len(v)!=len(COLS) or not all(number(x,lo,hi) for x in v):
            raise ValueError("Invalid model normalization.")
    if len(model["cuts"])!=len(COLS):
        raise ValueError("Invalid bins.")
    for group in model["cuts"]:
        if len(group)>32 or not all(number(x,0,1_000_000) for x in group) or group!=sorted(set(group)):
            raise ValueError("Invalid bins.")
    p=model["weights"]
    if (not isinstance(p,list) or len(p)!=1+len(COLS)+sum(map(len,model["cuts"])) or
        not all(type(x) is int and abs(x)<=10000000 for x in p)):
        raise ValueError("Invalid weight vector.")
    if model["scale"]!=100_000:
        raise ValueError("Invalid quantization scale.")
    return model


def score(m,row):
    if not isinstance(row,dict) or set(row)!=set(COLS):
        raise ValueError("Provide exactly the eight article metadata features.")
    x=[row[k] for k in COLS]
    if not all(number(v,0,1_000_000) for v in x) or any(not float(v).is_integer() for k,v in zip(COLS,x) if k!="average_token_length"):
        raise ValueError("Features must be finite nonnegative numbers; only token length permits fractions.")
    features=[(math.log1p(v)-a)/b for v,a,b in zip(x,m["means"],m["scales"])]
    features.extend(float(v>=cut) for v,cuts in zip(x,m["cuts"]) for cut in cuts)
    l=(m["weights"][0]+sum(w*v for w,v in zip(m["weights"][1:],features)))/m["scale"]
    l=max(-700.,min(700.,l))
    return {"historical_share_score":round(1/(1+math.exp(-l)),8)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("--weights",default=str(Path(__file__).parent/"verified-run/weights.json"))
    a=p.parse_args()
    try:
        m=validate(read(a.weights));row=read(a.input)
        if isinstance(row,list):
            if not 1<=len(row)<=10000:
                raise ValueError("Provide 1–10000 rows.")
            output=[score(m,r) for r in row]
        else:
            output=score(m,row)
        print(json.dumps(output,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as e:
        p.exit(2,"storygauge: "+str(e)+"\n")


if __name__=="__main__":
    main()
