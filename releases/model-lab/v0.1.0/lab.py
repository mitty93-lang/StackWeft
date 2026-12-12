"""Train and evaluate a deterministic text classifier on local labeled fixtures."""
import argparse,hashlib,json,math,platform,re,sys
from collections import Counter,defaultdict
from pathlib import Path

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate field: "+k)
        d[k]=v
    return d

def words(s):return re.findall(r"[^\W_]+",s.casefold(),re.UNICODE)

def read(path):
    if not path.is_file() or path.stat().st_size>4*1024*1024:raise ValueError("expected local JSONL up to 4 MiB")
    data=path.read_bytes();out=[];seen=set()
    for i,line in enumerate(data.decode("utf-8-sig").splitlines(),1):
        if not line.strip():continue
        d=json.loads(line,object_pairs_hook=unique)
        if not isinstance(d,dict) or set(d)!={"text","label"}:
            raise ValueError(f"expected text and label at line {i}")
        text,label=d["text"],d["label"]
        if not isinstance(text,str) or not isinstance(label,str) or not words(text) or not label.strip() or len(label)>80:
            raise ValueError(f"invalid example at line {i}")
        canon=tuple(words(text))
        if canon in seen:raise ValueError(f"duplicate normalized example at line {i}")
        seen.add(canon);out.append((canon,label))
        if len(out)>20000:raise ValueError("example limit exceeded")
    if not out:raise ValueError("empty split")
    return out,seen,hashlib.sha256(data).hexdigest()

def train(records,alpha):
    docs=Counter();counts=defaultdict(Counter);vocab=set()
    for tokens,label in records:
        docs[label]+=1;counts[label].update(tokens);vocab.update(tokens)
    if len(docs)<2:raise ValueError("training requires at least two labels")
    return {"schema":"stackweft.multinomial-nb.v1","alpha":alpha,"docs":dict(docs),
            "terms":{label:dict(c) for label,c in counts.items()},"vocabulary":sorted(vocab)}

def prepare(model):
    alpha=model["alpha"];vocab=set(model["vocabulary"])
    docs=model["docs"];n=sum(docs.values())
    return vocab,[(k,math.log(docs[k]/n),model["terms"][k],sum(model["terms"][k].values())+alpha*len(vocab)) for k in sorted(docs)]

def predict(prepared, tokens, alpha):
    vocab,stats=prepared;present=Counter(k for k in tokens if k in vocab)
    scores={k:prior+sum(n*math.log((counts.get(w,0)+alpha)/denom) for w,n in present.items())
            for k,prior,counts,denom in stats}
    return min(scores,key=lambda k:(-scores[k],k))

def run(train_path,eval_path,output,alpha):
    if not math.isfinite(alpha) or not .01<=alpha<=100:raise ValueError("alpha must be between .01 and 100")
    train_rows,tr_text,tr_hash=read(train_path);eval_rows,ev_text,ev_hash=read(eval_path)
    if tr_text & ev_text:raise ValueError("training and evaluation share examples")
    model=train(train_rows,alpha);labels=sorted(model["docs"])
    if {label for _,label in eval_rows}!=set(labels):raise ValueError("evaluation must cover every training label")
    prepared=prepare(model)
    baseline=min(labels,key=lambda label:(-model["docs"][label],label))
    matrix={label:{p:0 for p in labels} for label in labels}
    for tokens,truth in eval_rows:matrix[truth][predict(prepared,tokens,alpha)]+=1
    report={"model":"multinomial_naive_bayes","deterministic":True,"alpha":alpha,
            "train_sha256":tr_hash,"eval_sha256":ev_hash,"train_examples":len(train_rows),"eval_examples":len(eval_rows),
            "accuracy":sum(matrix[x][x] for x in labels)/len(eval_rows),
            "majority_baseline_accuracy":sum(truth==baseline for _,truth in eval_rows)/len(eval_rows),
            "labels":labels,"confusion_rows_actual":matrix,"python":platform.python_version(),
            "dataset":"bundled synthetic fixture or caller-supplied local fixture"}
    output.mkdir()
    (output/"weights.json").write_text(json.dumps(model,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    (output/"evaluation.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("train",type=Path);p.add_argument("eval",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--alpha",type=float,default=1.0);a=p.parse_args()
    try:r=run(a.train,a.eval,a.output,a.alpha)
    except (ValueError,OSError) as e:print(f"training error: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True));return 0

if __name__=="__main__":sys.exit(main())
