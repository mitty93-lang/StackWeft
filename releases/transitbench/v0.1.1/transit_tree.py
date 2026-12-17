"""One bounded data-only shallow tree for historical Kepler disposition comparison."""
from pathlib import Path
import hashlib,math,struct,sys
import transitbench as b

ROOT=Path(__file__).resolve().parent
WEIGHTS=ROOT/"evidence/tree-weights.json"
BASE=ROOT/"verified-run/weights.json"
TREE="transitbench-shallow-tree-v1"
GRID=(2,3,4,5)
THRESHOLDS=tuple(i/20 for i in range(2,19))

def options(s):
 t=s.add_parser("tree-fit");t.add_argument("source");t.add_argument("out",type=Path)
 for mode in ("tree-review","tree-verify"):
  f=s.add_parser(mode);f.add_argument("batch");f.add_argument("tree_sha256")
  f.add_argument("--tree",type=Path,default=WEIGHTS)
  if mode=="tree-verify":f.add_argument("receipt")

def native_float(v):
 return struct.unpack("f",struct.pack("f",v))[0]

def validate(w,base):
 if (type(w) is not dict or set(w)!={"schema","creator","source_sha256","baseline_sha256","depth","threshold","nodes"}
     or w["schema"]!=TREE or w["creator"]!=b.OWNER or w["source_sha256"]!=b.PIN or w["baseline_sha256"]!=b.sha(base)
     or type(w["depth"]) is not int or w["depth"] not in GRID or w["threshold"] not in THRESHOLDS):
  raise ValueError("invalid exact compact tree metadata")
 n=w["nodes"]
 if type(n) is not list or not 1<=len(n)<=2**(w["depth"]+1)-1:raise ValueError("invalid bounded tree size")
 visited=set()
 def walk(i,d):
  if type(i) is not int or not 0<=i<len(n) or i in visited or d>w["depth"]:
   raise ValueError("cycles, shared nodes and excess depth are not allowed")
  visited.add(i);v=n[i]
  if type(v) is not list:raise ValueError("invalid tree node")
  if len(v)==1:
   if type(v[0]) not in (int,float) or not 0<=v[0]<=1:raise ValueError("invalid fitted leaf score")
   return
  if (len(v)!=4 or type(v[0]) is not int or not 0<=v[0]<len(b.FEATURES) or type(v[1]) not in (int,float)
      or not math.isfinite(v[1]) or not all(type(x) is int and x>i for x in v[2:])):
   raise ValueError("invalid fixed native split")
  walk(v[2],d+1);walk(v[3],d+1)
 walk(0,0)
 if len(visited)!=len(n):raise ValueError("unreachable tree nodes")
 return w

def infer(w,r):
 vals=list(map(native_float,b.features(r)));ix=0;route=[]
 for _ in range(w["depth"]+1):
  nd=w["nodes"][ix]
  if len(nd)==1:return nd[0],route
  feature,threshold,left,right=nd
  take=vals[feature]<=threshold
  route.append({"observed_feature":b.FEATURES[feature],"transformed_branch":"at_or_below" if take else "above","cutoff":threshold})
  ix=left if take else right
 raise ValueError("tree exceeded approved path length")

def prediction(score,threshold):
 return "candidate_like" if score>=threshold else "false_positive_like"

def review(base,tree,doc):
 public=b.review(base,doc);out=[]
 for row,original in zip(doc["objects"],public["objects"],strict=True):
  entry={k:original[k] for k in ("kepid","kepoi_name","object_sha256","archive_model_status","archive_model_score","radius_baseline")}
  if original["archive_model_score"] is None:entry|={"tree_status":original["archive_model_status"],"tree_score":None,"split_path":[]}
  else:
   score,path=infer(tree,row);entry|={"tree_status":prediction(score,tree["threshold"]),"tree_score":score,"split_path":path}
  out.append(entry)
 return {"schema":"transitbench-paired-tree-review-v1","baseline_sha256":b.sha(base),"candidate_sha256":b.sha(tree),
    "batch_sha256":b.sha(doc),"scope":"historical automated dispositions only; not confirmed planets",
    "candidate_default":False,"objects":out}

def train(source,out,base):
 import numpy as np
 import sklearn
 from sklearn.tree import DecisionTreeClassifier
 if (sklearn.__version__,np.__version__)!=("1.8.0","2.3.5"):raise ValueError("qualification requires scikit-learn 1.8.0 and NumPy 2.3.5")
 rows,_=b.source(source)
 tr,dv,te=([q for q in rows if b.fold(q[0]["kepid"])==k] for k in ("fit","dev","test"))
 shape=lambda q:np.array([b.features(r) for r,_ in q],dtype=np.float32)
 yfit=[y for _,y in tr];X=shape(tr);D=shape(dv);choices=[]
 for depth in GRID:
  clf=DecisionTreeClassifier(max_depth=depth,min_samples_leaf=40,class_weight="balanced",random_state=20261217)
  clf.fit(X,yfit)
  scores=clf.predict_proba(D)[:,1]
  m,threshold=b.tuning(dv,scores,THRESHOLDS)
  choices.append((m,depth,threshold,clf))
 kept,depth,threshold,clf=max(choices,key=lambda z:(z[0]["balanced_accuracy"],z[0]["correct"],-z[1],-z[2]))
 raw=clf.tree_;nodes=[]
 for i in range(raw.node_count):
  if raw.children_left[i]<0:
   leaf=raw.value[i][0];nodes.append([float(leaf[1]/sum(leaf))])
  else:
   nodes.append([int(raw.feature[i]),float(raw.threshold[i]),int(raw.children_left[i]),int(raw.children_right[i])])
 tree=validate({"schema":TREE,"creator":b.OWNER,"source_sha256":b.PIN,"baseline_sha256":b.sha(base),
   "depth":depth,"threshold":threshold,"nodes":nodes},base)
 support=[q for q in te if all(a-1e-8<=v<=c+1e-8 for v,(a,c) in zip(b.features(q[0]),base["ranges"]))]
 candidate=[infer(tree,r)[0] for r,y in support]
 if any(abs(float(q)-p)>1e-13 for p,q in zip(candidate,clf.predict_proba(shape(support))[:,1],strict=True)):
  raise ValueError("portable runtime differed from the actual training runtime")
 older=[b.predict(base,r) for r,_ in support]
 yh=[y for r,y in support];pair=[(int(p>=threshold)==y,int(q>=base["candidate_threshold"])==y) for p,q,y in zip(candidate,older,yh)]
 notes={"source_sha256":b.PIN,"split_reused_from_prior_release":True,"host_groups_disjoint":not any(
    {r["kepid"] for r,y in x}&{r["kepid"] for r,y in z} for x,z in ((tr,dv),(tr,te),(dv,te))),
    "supported_holdout_sha256":b.sha(support),"rows":{"fit":len(tr),"development":len(dv),"total_holdout":len(te),"supported_matched_holdout":len(support)},
    "development_grid":[{"depth":i,"threshold":t,"result":m} for m,i,t,_ in choices],"selected_development":kept,"selected_depth":depth,
    "selected_threshold":threshold,"portable_exact":len(candidate),"candidate_default":False,
    "holdout":{"tree":b.metric(support,candidate,threshold),"frozen_logistic":b.metric(support,older,base["candidate_threshold"]),
               "frozen_radius":b.metric(support,[-r["koi_prad"] for r,y in support],-base["reference_radius_threshold"]),
               "correct_tree_only":sum(x and not y for x,y in pair),"correct_logistic_only":sum(y and not x for x,y in pair)},
    "author":b.OWNER,"training_versions":{"scikit-learn":sklearn.__version__,"numpy":np.__version__}}
 out.mkdir()
 b.once(out/"tree-weights.json",tree);b.once(out/"tree-evaluation.json",notes)
 doc=b.read(ROOT/"verified-run/example.json")
 b.once(out/"tree-example-review.json",review(base,tree,doc))
 return notes

def execute(a):
 base=b.read(BASE);b.validate(base)
 if a.cmd=="tree-fit":return train(a.source,a.out,base)
 tree=validate(b.read(a.tree),base)
 if (hashlib.sha256(a.tree.read_bytes()).hexdigest()!=a.tree_sha256 or
     hashlib.sha256(WEIGHTS.read_bytes()).hexdigest()!=a.tree_sha256):
  raise ValueError("independent pin and exact shipped candidate bytes required")
 out=review(base,tree,b.read(a.batch))
 if a.cmd=="tree-verify":
  if b.read(a.receipt)!=out:raise ValueError("paired review does not match exact input and both models")
  return {"status":"exact_paired_tree_review_verified","receipt_sha256":b.sha(out),"rows":len(out["objects"])}
 return out
