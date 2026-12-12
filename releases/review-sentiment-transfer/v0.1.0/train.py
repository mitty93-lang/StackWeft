# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import base64
import hashlib
import math
import platform
import struct
import sys
from pathlib import Path
from inference import ATTR,DOMAINS,buckets,canonical,data,fingerprint,predict,scores,split


def fit(rows,dims,bigrams,alpha):
    c=[[0]*dims for _ in range(2)]; n=[0,0]
    for _,x,y in rows:
        n[y]+=1
        for k in buckets(x,dims,bigrams): c[y][k]+=1
    pr=[[(v+alpha)/(n[y]+2*alpha) for v in c[y]] for y in (0,1)]
    odds=lambda x:math.log(x/(1-x))
    bias=math.log(n[1]/n[0])+math.fsum(math.log1p(-b)-math.log1p(-a) for a,b in zip(*pr))
    w=[odds(b)-odds(a) for a,b in zip(*pr)]
    predictor=lambda x:int(bias+math.fsum(w[i] for i in buckets(x,dims,bigrams))>=0)
    return bias,w,predictor


def run(root,initial=False):
    rows=data(root);parts=split(rows);train,valid,test=(parts[k] for k in ("train","validation","test"))
    assert {x[1] for x in train+valid}.isdisjoint(x[1] for x in test)
    label=int(sum(x[2] for x in train)*2>len(train))
    most=lambda x:label
    base=fit(train,512,False,1)[-1]
    baselines={"majority":scores(valid,most),"unigram512":scores(valid,base)}
    if initial:
        print(canonical(baselines));return
    trials=[]
    for dims in (512,1024,2048,4096):
        for bg in (False,True):
            for alpha in (0.5,1.0):
                bias,w,fn=fit(train,dims,bg,alpha)
                v=scores(valid,fn)
                trials.append((-v["correct"],dims,bg,alpha,bias,w,fn))
    _,dims,bg,a,bias,w,fn=min(trials,key=lambda t:t[:4])
    step=max(map(abs,w))/127
    q=[round(v/step) for v in w]
    m={"schema":"stackweft.review-sentiment-transfer.v1","attribution":ATTR,
       "tokenizer":"nfkc-ascii-alpha-crc32-v1","size":dims,"bigrams":bg,"bias":bias,
       "step":step,"int8":base64.b64encode(struct.pack(f"{dims}b",*q)).decode()}
    qm=dict(m,coefficients=q); pred=lambda text:predict(qm,text)
    full=scores(valid,fn); compact=scores(valid,pred)
    if compact["correct"]<full["correct"]-2:raise ValueError("quantization changed validation accuracy beyond gate")
    evidence={"attribution":ATTR,"dataset_sha256":{d:hashlib.sha256((root/(d+".tsv")).read_bytes()).hexdigest() for d in DOMAINS},
      "splits":{k:{"records":len(rows),"domains":sorted({row[0] for row in rows}),"sha256":fingerprint(rows)} for k,rows in parts.items()},
      "majority":{k:scores(x,most) for k,x in parts.items()},
      "unigram512":{k:scores(x,base) for k,x in parts.items()},
      "model":{k:scores(x,pred) for k,x in parts.items()},
      "full_validation":full,"selection":{"dims":dims,"bigrams":bg,"alpha":a,
      "trials":[[d,b,a,-v] for v,d,b,a,*_ in trials]},
      "coefficients":{"int8_bytes":dims,"float64_bytes":dims*8,
                      "validation_prediction_changes":sum(pred(x)!=fn(x) for _,x,_ in valid)},
      "environment":{"python":platform.python_version(),"arch":platform.machine(),"compute":"CPU"}}
    for name,obj in (("weights",m),("evaluation",evidence),("example",test[0][1])):
        (root/(name+".json")).write_text(canonical(obj)+"\n",encoding="utf-8")
    print(canonical(evidence))


if __name__=="__main__":run(Path(sys.argv[1]),len(sys.argv)>2 and sys.argv[2]=="baseline")
