"""CriticalWeft portable temperature regression. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
import json
import math
from pathlib import Path
import struct

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"


def read(path):
    with Path(path).open('rb') as f: raw=f.read(6_000_001)
    if len(raw)>6_000_000: raise ValueError("JSON input too large")
    def dedup(ps):
        o={}
        for k,v in ps:
            if k in o: raise ValueError("Duplicate JSON field")
            o[k]=v
        return o
    return json.loads(raw,object_pairs_hook=dedup)


def valid_num(x): return type(x) in (float,int) and -1e20<=x<=1e20


def validate(m):
    if m['schema']!='stackweft.critical-weft.v1' or m['attribution']!=ATTR:
        raise ValueError("Invalid model metadata")
    fields=m['features'];trees=m['trees']
    if (not isinstance(fields,list) or len(fields)!=81 or not all(isinstance(k,str) for k in fields) or len(set(fields))!=81
        or not isinstance(trees,list) or not 1<=len(trees)<=128):
        raise ValueError("Invalid feature list or ensemble size")
    for t in trees:
        if not isinstance(t,list) or not 1<=len(t)<=511: raise ValueError("Invalid tree size")
        known=set()
        for i,n in enumerate(t):
            if not isinstance(n,list) or len(n) not in (1,4): raise ValueError("Invalid tree node")
            if len(n)==1:
                if not valid_num(n[0]) or not 0<=n[0]<=300: raise ValueError("Invalid temperature")
            else:
                f,q,l,r=n
                if (type(f) is not int or not 0<=f<len(fields) or not valid_num(q) or
                    any(type(a) is not int or not i<a<len(t) or a in known for a in (l,r)) or l==r):
                    raise ValueError("Invalid split")
                known.update((l,r))
        if len(known)!=len(t)-1: raise ValueError("Disconnected tree")
    return m


def predict(m,row):
    if not isinstance(row,dict) or set(row)!=set(m['features']): raise ValueError("Provide exactly 81 named feature values")
    vals=[row[k] for k in m['features']]
    if not all(valid_num(x) for x in vals): raise ValueError("Invalid feature value")
    vals=[struct.unpack('<f',struct.pack('<f',v))[0] for v in vals]  # matches training runtime tree inputs
    answer=[]
    for t in m['trees']:
        at=0
        while len(t[at])==4:
            f,q,l,r=t[at];at=l if vals[f]<=q else r
        answer.append(t[at][0])
    return {'critical_temperature_k':round(math.fsum(answer)/len(answer),8)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('features',type=Path)
    p.add_argument('--weights',type=Path,default=Path(__file__).parent/'verified-run/weights.json');a=p.parse_args()
    try:
        model=validate(read(a.weights));r=read(a.features)
        if isinstance(r,list):
            if not 1<=len(r)<=10000: raise ValueError("Use 1–10000 observations")
            response=[predict(model,x) for x in r]
        else: response=predict(model,r)
        print(json.dumps(response,indent=2,allow_nan=False))
    except (ValueError,OSError,KeyError,TypeError,OverflowError,RecursionError) as e:p.exit(2,'CriticalWeft: '+str(e)+'\n')


if __name__=='__main__':main()
