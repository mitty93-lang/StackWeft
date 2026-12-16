"""Offline CI incident dispatch from a fixed, pinned repository run snapshot."""
import argparse,hashlib,json,re,sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
SHA=re.compile("[a-f0-9]{64}")
GIT=re.compile("[a-f0-9]{40}")
TAG=re.compile("[A-Za-z0-9 _,./-]{1,96}")
RESULTS={"success","failure","cancelled","timed_out","action_required","neutral","skipped","startup_failure","stale"}
REPO="mitty93-lang/StackWeft"
def safe(path,h):
 if path.is_symlink() or not path.is_file():raise ValueError("not a regular file")
 with path.open("rb") as f:b=f.read(2_000_001)
 if len(b)>2_000_000 or not SHA.fullmatch(h) or hashlib.sha256(b).hexdigest()!=h:raise ValueError("bad snapshot pin or size")
 def pairs(items):
  d={}
  for k,v in items:
   if k in d:raise ValueError("duplicate snapshot field")
   d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs)
def time(s):
 if not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",s):raise ValueError("invalid workflow timestamp")
 return datetime.strptime(s,"%Y-%m-%dT%H:%M:%SZ")
def analyse(doc):
 if set(doc)!={"repository","runs"} or doc["repository"]!=REPO or not isinstance(doc["runs"],list) or not 1<=len(doc["runs"])<=1000:
  raise ValueError("invalid scoped snapshot")
 groups=defaultdict(list); unique=set()
 for r in doc["runs"]:
  if set(r)!={"id","attempt","sha","branch","workflow","event","started","finished","conclusion","failed_steps"}:raise ValueError("unknown fields")
  k=(r["id"],r["attempt"]); g=tuple(r[x] for x in ["workflow","branch","event"])
  if not all(type(x) is int and 0<x<2**63 for x in k) or k in unique or not GIT.fullmatch(r["sha"]):raise ValueError("invalid or duplicate attempt")
  if not all(TAG.fullmatch(x) for x in g) or r["conclusion"] not in RESULTS:raise ValueError("invalid workflow metadata")
  if time(r["finished"])<time(r["started"]):raise ValueError("reversed timestamps")
  steps=r["failed_steps"]
  if len(steps)>40 or not isinstance(steps,list) or not all(TAG.fullmatch(x) for x in steps):raise ValueError("invalid step names")
  if r["conclusion"]=="success" and steps:raise ValueError("successful attempts cannot have failed step evidence")
  unique.add(k);groups[g].append(r)
 q=[];badge_success=0
 for g,rows in sorted(groups.items()):
  x=sorted(rows,key=lambda r:(r["started"],r["id"],r["attempt"]))
  badge_success+=x[-1]["conclusion"]=="success"
  for r in x:
   if r["conclusion"] not in {"failure","timed_out","action_required","startup_failure"}:continue
   success=[s for s in x if s["conclusion"]=="success" and s["started"]>=r["finished"] and s["id"]!=r["id"]]
   success+= [s for s in x if s["conclusion"]=="success" and s["started"]>=r["finished"] and s["id"]==r["id"] and s["attempt"]>r["attempt"]]
   exact=next((s for s in success if s["sha"]==r["sha"]),None)
   other=next((s for s in success if s["sha"]!=r["sha"]),None)
   lane="verified-same-commit" if exact else "different-commit-passed" if other else "needs-follow-up"
   x0=exact or other
   q.append({"run_id":r["id"],"attempt":r["attempt"],"commit":r["sha"],"status":lane,"lane":list(g),
             "reason":r["conclusion"],"failed_steps":r["failed_steps"],"later_success_run":x0["id"] if x0 else None,
             "run":"https://github.com/"+REPO+"/actions/runs/"+str(r["id"])})
 q.sort(key=lambda x:(x["status"]=="verified-same-commit",-x["run_id"]))
 return {"status":"needs-review" if any(i["status"]!="verified-same-commit" for i in q) else "checked",
         "summary":{"runs":len(doc["runs"]),"scoped_lanes":len(groups),"latest_success_badges":badge_success,
                    "incidents":len(q),"without_same_commit_success":sum(x["status"]!="verified-same-commit" for x in q)},
         "incidents":q}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("snapshot",type=Path);p.add_argument("--sha256",required=True)
 a=p.parse_args()
 try:r=analyse(safe(a.snapshot,a.sha256))
 except (ValueError,TypeError,OSError,KeyError,AttributeError) as e:print("Input rejected:",e,file=sys.stderr);return 2
 print(json.dumps(r,sort_keys=True,indent=2));return int(r["status"]=="needs-review")
if __name__=="__main__":sys.exit(main())
