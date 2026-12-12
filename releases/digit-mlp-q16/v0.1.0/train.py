# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Train a deterministic supervised MLP on the original UCI digits split."""
import argparse,base64,hashlib,json,os,platform
from pathlib import Path
for var in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[var]="1"
import numpy as np
from data import arrays, partitions, fingerprint, CREDIT, DATASETS, DOI

SHAPES=((64,48),(48,),(48,10),(10,))
MODEL_ID="digit-mlp-q16-v0.1.0"


def fit(rows,hidden):
    x,y=arrays(rows)
    rng=np.random.default_rng(811)
    if hidden:
        params=[rng.normal(0,0.12,(64,48)),np.zeros(48),rng.normal(0,0.12,(48,10)),np.zeros(10)]
    else:
        params=[np.zeros((64,10)),np.zeros(10)]
    means=[np.zeros_like(w) for w in params]
    variances=[np.zeros_like(w) for w in params]
    step=0
    for _ in range(100 if hidden else 65):
        order=rng.permutation(len(x))
        for start in range(0,len(x),128):
            i=order[start:start+128]; xb,labels=x[i],y[i]
            if hidden:
                h=np.tanh(xb@params[0]+params[1])
                z=h@params[2]+params[3]
            else:
                z=xb@params[0]+params[1]
            z-=z.max(axis=1,keepdims=True)
            d=np.exp(z)
            d/=d.sum(axis=1,keepdims=True)
            d[np.arange(len(i)),labels]-=1
            d/=len(i)
            if hidden:
                dh=(d@params[2].T)*(1-h*h)
                grads=[xb.T@dh,dh.sum(axis=0),h.T@d,d.sum(axis=0)]
            else:
                grads=[xb.T@d,d.sum(axis=0)]
            step+=1
            for j,(w,g) in enumerate(zip(params,grads)):
                if w.ndim==2:
                    g=g+0.00015*w
                means[j]=.9*means[j]+.1*g
                variances[j]=.999*variances[j]+.001*g*g
                w-=.007*(means[j]/(1-.9**step))/(np.sqrt(variances[j]/(1-.999**step))+1e-8)
    return params


def predict(params,rows):
    x,y=arrays(rows)
    z=(np.tanh(x@params[0]+params[1])@params[2]+params[3] if len(params)==4 else x@params[0]+params[1])
    return z.argmax(axis=1),y


def counts(pair):
    yp,y=pair
    matrix=[[int(((y==a)&(yp==b)).sum()) for b in range(10)] for a in range(10)]
    return {"correct":int((y==yp).sum()),"total":len(y),"confusion_actual_first":matrix}


def encode(params):
    packed=[]
    for a in params:
        scale=float(np.max(np.abs(a)))/32767 or 1.
        raw=np.clip(np.rint(a/scale),-32767,32767).astype("<i2").tobytes()
        packed.append({"scale":scale,"values":base64.b64encode(raw).decode("ascii")})
    return {"schema":"stackweft.digit-mlp-q16.v1","attribution":CREDIT,"model_id":MODEL_ID,"tensors":packed}


def decode_for_training_compare(weights):
    return [np.frombuffer(base64.b64decode(p["values"]),dtype="<i2").reshape(shape)*p["scale"] for p,shape in zip(weights["tensors"],SHAPES)]


def fingerprint_predictions(pair):
    return hashlib.sha256(bytes(pair[0].tolist())).hexdigest()


def run(data,mode):
    tr,va,te,clean=partitions(data)
    params=fit(tr,mode!="initial")
    pred=predict(params,va)
    report={"attribution":CREDIT,"doi":DOI,"data_sha256":DATASETS,"seed":811,
            "cleaning":clean,"runtime":{"python":platform.python_version(),"numpy":np.__version__},
            "splits":{k:{"rows":len(rows),"sha256":fingerprint(rows)} for k,rows in (("train",tr),("validation",va),("test",te))},
            "validation":counts(pred),"validation_predictions_sha256":fingerprint_predictions(pred),"test_evaluated":False}
    if mode=="initial":
        return None,report
    model=encode(params);q=decode_for_training_compare(model);qpred=predict(q,va)
    report.update(quantized_validation=counts(qpred),
                  validation_label_changes=int((pred[0]!=qpred[0]).sum()),
                  raw_float_bytes=sum(p.nbytes for p in params),
                  raw_weight_bytes=sum(p.size*2 for p in params),
                  training=counts(predict(q,tr)))
    if mode=="final":
        report.update(test_evaluated=True,test=counts(predict(q,te)))
    return model,report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("mode",choices=("initial","validation","final"))
    p.add_argument("output",type=Path)
    a=p.parse_args()
    model,report=run(a.data,a.mode)
    a.output.mkdir(parents=True,exist_ok=False)
    for filename,obj in (("weights.json",model),("evaluation.json",report)):
        if obj is not None:
            (a.output/filename).write_text(json.dumps(obj,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:(v["correct"],v["total"]) if isinstance(v,dict) else v for k,v in report.items() if k in {"validation","quantized_validation","test","training","validation_label_changes","raw_float_bytes","raw_weight_bytes"}}))


if __name__=="__main__":
    main()
