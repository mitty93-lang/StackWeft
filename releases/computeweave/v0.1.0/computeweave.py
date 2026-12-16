"""Offline bounded workflow admission, scheduling and independent plan audit."""
import argparse,hashlib,json,re,sys
from pathlib import Path
NAME=re.compile("[A-Za-z0-9][A-Za-z0-9_.-]{0,70}")
HEX=re.compile("[a-f0-9]{64}")
def integer(a,lo,hi):return type(a) is int and lo<=a<=hi
def read(p,h):
 if not p.is_file() or p.is_symlink():raise ValueError("not a regular input file")
 with p.open("rb") as f:b=f.read(1_000_001)
 if len(b)>1_000_000 or not HEX.fullmatch(h) or hashlib.sha256(b).hexdigest()!=h:raise ValueError("pin mismatch or too large")
 def pairs(xs):
  r={}
  for k,v in xs:
   if k in r:raise ValueError("duplicate JSON field")
   r[k]=v
  return r
 return json.loads(b,object_pairs_hook=pairs)
def config(d):
 if set(d)!={"capacity","jobs","blackouts"} or not integer(d["capacity"],1,128):raise ValueError("invalid capacity")
 b=d["blackouts"]; jobs={}
 if not isinstance(b,list) or len(b)>64 or not isinstance(d["jobs"],list) or not 1<=len(d["jobs"])<=200:raise ValueError("unsupported sizes")
 for x in b:
  if len(x)!=3 or not integer(x[0],0,86_400) or not integer(x[1],x[0]+1,86_400) or not integer(x[2],1,d["capacity"]):raise ValueError("invalid blackout")
 for j in d["jobs"]:
  if set(j)!={"id","arrival","duration","deadline","slots","after"} or not NAME.fullmatch(j["id"]) or j["id"] in jobs:raise ValueError("job identity/fields")
  if not integer(j["arrival"],0,86_400) or not integer(j["duration"],1,7200) or not integer(j["deadline"],j["arrival"]+1,86_400) or not integer(j["slots"],1,d["capacity"]) or not isinstance(j["after"],list) or len(j["after"])>32 or len(j["after"])!=len(set(j["after"])):raise ValueError("job admission fields")
  jobs[j["id"]]=j
 missing=set().union(*(set(j["after"]) for j in jobs.values()))-set(jobs)
 if missing:raise ValueError("dependency missing")
 seen=set(); todo=set(jobs)
 while todo:
  step={x for x in todo if set(jobs[x]["after"])<=seen}
  if not step:raise ValueError("cyclic dependency")
  seen|=step;todo-=step
 return jobs,b,d["capacity"]
def loads(intervals):
 d={}
 for a,b,n in intervals:d[a]=d.get(a,0)+n; d[b]=d.get(b,0)-n
 used=0
 for t,n in sorted(d.items()):
  used+=n;yield t,used
def plan(d,mode):
 jobs,b,cap=config(d); reserve=[tuple(x) for x in b]
 if any(n>cap for _,n in loads(reserve)):raise ValueError("maintenance exceeds capacity")
 placed={}; held={}
 pending=set(jobs)
 while pending:
  ready=[jobs[x] for x in pending if all(k in placed or k in held for k in jobs[x]["after"])]
  key=(lambda j:(j["deadline"]-j["duration"],j["arrival"],j["id"])) if mode=="least-slack" else lambda j:(j["arrival"],j["id"])
  j=min(ready,key=key); k=j["id"]; pending.remove(k)
  if any(a in held for a in j["after"]):held[k]="dependency-held";continue
  earliest=max([j["arrival"],*(placed[a][1] for a in j["after"])])
  ends=sorted({earliest,*[e for _,e,_ in reserve if e>earliest]})
  for t in ends:
   stop=t+j["duration"]
   if stop<=j["deadline"] and all(n<=cap for _,n in loads(reserve+[(t,stop,j["slots"])])):
    placed[k]=(t,stop);reserve.append((t,stop,j["slots"]));break
  else:held[k]="no-capacity-before-deadline"
 return {"mode":mode,"placed":sorted([{"id":k,"start":v[0],"end":v[1]} for k,v in placed.items()],key=lambda x:(x["start"],x["id"])),
          "held":[{"id":k,"reason":v} for k,v in sorted(held.items())],"summary":{"assigned":len(placed),"held":len(held)}}
def verify(d,result):
 jobs,b,cap=config(d); tags=[p["id"] for p in result["placed"]]+[x["id"] for x in result["held"]]
 if len(tags)!=len(set(tags)) or set(tags)!=set(jobs):raise ValueError("missing or repeated placement")
 found={p["id"]:p for p in result["placed"]}
 for k,p in found.items():
  j=jobs[k]; a=p["start"]; e=p["end"]
  if not integer(a,j["arrival"],j["deadline"]) or not integer(e,a+1,j["deadline"]) or e-a!=j["duration"]:raise ValueError("invalid task interval")
  if any(q not in found or found[q]["end"]>a for q in j["after"]):raise ValueError("precedence violated")
 intervals=b+[[p["start"],p["end"],jobs[k]["slots"]] for k,p in found.items()]
 # Independent boundary occupancy; no planner delta sweep reused.
 for t in {x for row in intervals for x in row[:2]}:
  if sum(n for a,e,n in intervals if a<=t<e)>cap:raise ValueError("capacity exceeded")
 return True
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("workload",type=Path);p.add_argument("--sha256",required=True)
 a=p.add_subparsers(dest="action",required=True);a.add_parser("plan");v=a.add_parser("verify");v.add_argument("plan",type=Path);v.add_argument("--plan-sha256",required=True)
 n=p.parse_args()
 try:
  d=read(n.workload,n.sha256)
  if n.action=="plan":
   s=plan(d,"least-slack");f=plan(d,"fifo");verify(d,s);verify(d,f);r={"candidate":s,"fifo_baseline":f}
  else:
   result=read(n.plan,n.plan_sha256);verify(d,result["candidate"]);verify(d,result["fifo_baseline"]);r={"verified":True}
 except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:print("Input rejected:",e,file=sys.stderr);return 2
 print(json.dumps(r,sort_keys=True,indent=2));return 0
if __name__=="__main__":sys.exit(main())
