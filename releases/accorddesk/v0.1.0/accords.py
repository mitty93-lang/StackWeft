"""Offline dataset collection and change authorization register."""
import argparse,datetime,hashlib,json,re,sys
from pathlib import Path
P=re.compile("[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
H=re.compile("[a-f0-9]{64}")
OPS={"collect","retain","train","export-rows","export-aggregates"}
def valid(p,x):return isinstance(x,str) and bool(p.fullmatch(x))
def read(p,h):
 if p.is_symlink() or not p.is_file():raise ValueError("expected bounded regular input")
 with p.open("rb") as f:b=f.read(4_000_001)
 if len(b)>4_000_000 or not valid(H,h) or hashlib.sha256(b).hexdigest()!=h:raise ValueError("byte pin mismatch")
 return b
def load(p,h):
 def pairs(a):
  q={}
  for k,v in a:
   if k in q:raise ValueError("duplicate key")
   q[k]=v
  return q
 return json.loads(read(p,h),object_pairs_hook=pairs)
def date(s):
 t=datetime.date.fromisoformat(s)
 if t.isoformat()!=s:raise ValueError("date must use ISO yyyy-mm-dd")
 return t
def decide(policy,requests,root):
 if set(policy)!={"schema","agreements"} or policy["schema"]!="stackweft.collection-agreement.v1":raise ValueError("unknown policy")
 if set(requests)!={"schema","requests"} or requests["schema"]!="stackweft.collection-request.v1":raise ValueError("unknown request file")
 contracts={}
 for a in policy["agreements"]:
  if set(a)!={"dataset","revision","effective","expires","withdrawn","evidence_file","evidence_sha256","approve","obligations"}:
   raise ValueError("agreement fields mismatch")
  k=(a["dataset"],a["revision"])
  if not all(valid(P,x) for x in (*k,a["evidence_file"])) or not valid(H,a["evidence_sha256"]) or k in contracts:
   raise ValueError("duplicate or malformed agreement")
  start,end=date(a["effective"]),date(a["expires"])
  wd=date(a["withdrawn"]) if a["withdrawn"] is not None else None
  if start>end or (wd and wd<start) or not isinstance(a["obligations"],list) or not all(valid(P,x) for x in a["obligations"]):
   raise ValueError("invalid lifecycle or obligation")
  if not isinstance(a["approve"],dict) or not set(a["approve"])<=OPS or not all(isinstance(z,list) and z and all(valid(P,x) for x in z) for z in a["approve"].values()):
   raise ValueError("invalid operation audience")
  try:read(root/a["evidence_file"],a["evidence_sha256"]); proof=True
  except (OSError,ValueError): proof=False
  contracts[k]=(a,start,end,wd,proof)
 results=[]; seen=set()
 for r in requests["requests"]:
  if set(r)!={"id","dataset","revision","purpose","asof","completed"} or not all(valid(P,r[k]) for k in ("id","dataset","revision")) or not isinstance(r["purpose"],dict) or set(r["purpose"])!={"operation","audience"} or r["id"] in seen:
   raise ValueError("invalid or duplicate request")
  seen.add(r["id"]); k=r["dataset"],r["revision"]; t=date(r["asof"])
  o,g=r["purpose"]["operation"],r["purpose"]["audience"]
  if o not in OPS or not valid(P,g) or not isinstance(r["completed"],list) or not all(valid(P,z) for z in r["completed"]):
   raise ValueError("invalid purpose or completed obligations")
  why=[]; c=contracts.get(k)
  baseline=any(dataset==k[0] for dataset,rev in contracts)
  if c is None:why.append("exact-revision-not-reviewed")
  else:
   a,start,end,wd,proof=c
   if not proof:why.append("agreement-evidence-missing-or-changed")
   if not start<=t<=end:why.append("outside-effective-window")
   if wd and t>=wd:why.append("agreement-withdrawn")
   if g not in a["approve"].get(o,[]):why.append("operation-or-audience-absent")
   why.extend("missing-obligation:"+x for x in sorted(set(a["obligations"])-set(r["completed"])))
  results.append({"id":r["id"],"baseline_dataset_listed":baseline,"eligible_under_local_policy":not why,"holds":why})
 if not 1<=len(results)<=2000:raise ValueError("request count not supported")
 return {"results":results,"summary":{"requests":len(results),"dataset_list_baseline":sum(r["baseline_dataset_listed"] for r in results),
                                        "eligible":sum(r["eligible_under_local_policy"] for r in results)}}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("policy",type=Path);p.add_argument("requests",type=Path);p.add_argument("evidence",type=Path)
 p.add_argument("--policy-sha256",required=True);p.add_argument("--requests-sha256",required=True);a=p.parse_args()
 try:q=decide(load(a.policy,a.policy_sha256),load(a.requests,a.requests_sha256),a.evidence)
 except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:print("Input rejected:",e,file=sys.stderr);return 2
 print(json.dumps(q,sort_keys=True,indent=2))
 return int(q["summary"]["eligible"]!=q["summary"]["requests"])
if __name__=="__main__":sys.exit(main())
