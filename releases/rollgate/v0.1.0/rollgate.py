"""Offline progressive rollout state machine, exact content and fallback pins."""
import argparse,hashlib,json,re,sys
from pathlib import Path
H=re.compile("[a-f0-9]{64}")
N=re.compile("[A-Za-z0-9][A-Za-z0-9._-]{0,70}")
C={"planning","tamper-rejection"}

def read(p,pin,cap=20_000_000):
 if not p.is_file() or p.is_symlink() or not H.fullmatch(pin):raise ValueError("not an authorized regular input")
 with p.open("rb") as f:b=f.read(cap+1)
 if len(b)>cap or hashlib.sha256(b).hexdigest()!=pin:raise ValueError("content pin mismatch")
 return b
def load(p,h):
 def pairs(a):
  d={}
  for k,v in a:
   if k in d:raise ValueError("duplicate field")
   d[k]=v
  return d
 return json.loads(read(p,h,1_000_000),object_pairs_hook=pairs)
def verify_state(s):
 if set(s)!={"schema","phase","generation","candidate_sha","fallback_sha","active_sha","observations"} or s["schema"]!="stackweft.rollgate.v1" or s["phase"] not in ("ready","pilot","held","promoted","rolled-back") or type(s["generation"])!=int or not 0<=s["generation"]<=1000:
  raise ValueError("invalid state")
 a,b=s["candidate_sha"],s["fallback_sha"]
 if not H.fullmatch(a) or not H.fullmatch(b) or a==b:raise ValueError("invalid artifact identities")
 if s["active_sha"]!=(a if s["phase"]=="promoted" else b):raise ValueError("active artifact does not match phase")
 if not isinstance(s["observations"],dict) or not set(s["observations"])<=C:raise ValueError("unrecognized prior evidence")
 histories=set()
 for key,x in s["observations"].items():
  if set(x)!={"status","receipt_sha256","reviewer"} or x["status"] not in ("pass","fail") or not H.fullmatch(x["receipt_sha256"]) or not N.fullmatch(x["reviewer"]) or x["reviewer"] in histories:
   raise ValueError("invalid or duplicate observer")
  histories.add(x["reviewer"])
 p=s["phase"]
 if ((p in ("ready","pilot") and any(x["status"]=="fail" for x in s["observations"].values()))
     or (p=="ready" and (s["observations"] or s["generation"]!=0))
     or (p=="held" and not any(x["status"]=="fail" for x in s["observations"].values()))
     or (p=="promoted" and (set(s["observations"])!=C or any(x["status"]!="pass" for x in s["observations"].values())))):
  raise ValueError("state history contradicts phase")
 return s
def execute(s,action,artifact,receipt=None,pin=None):
 s=verify_state(s);p=s["phase"];g=s["generation"]
 if action=="start" and p=="ready":
  read(artifact,s["candidate_sha"]);s["phase"]="pilot"
 elif action=="observe" and p=="pilot":
  read(artifact,s["candidate_sha"])
  if set(receipt)!={"cohort","reviewer","status","candidate_sha","generation"} or receipt["cohort"] not in C or receipt["cohort"] in s["observations"] or receipt["candidate_sha"]!=s["candidate_sha"] or type(receipt["generation"]) is not int or receipt["generation"]!=g or receipt["status"] not in ("pass","fail") or not N.fullmatch(receipt["reviewer"]) or receipt["reviewer"] in {x["reviewer"] for x in s["observations"].values()}:
   raise ValueError("observation does not match candidate, unique cohort or current generation")
  s["observations"][receipt["cohort"]]={k:receipt[k] for k in ("status","reviewer")}|{"receipt_sha256":pin}
  if receipt["status"]=="fail":s["phase"]="held"
 elif action=="promote" and p=="pilot" and set(s["observations"])==C:
  read(artifact,s["candidate_sha"]);s.update(phase="promoted",active_sha=s["candidate_sha"])
 elif action=="rollback" and p in ("held","promoted","pilot"):
  read(artifact,s["fallback_sha"]);s.update(phase="rolled-back",active_sha=s["fallback_sha"])
 else:raise ValueError("transition not allowed or required observations absent")
 s["generation"]+=1
 return verify_state(s)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("state",type=Path);p.add_argument("--state-sha256",required=True)
 p.add_argument("action",choices=("start","observe","promote","rollback"));p.add_argument("artifact",type=Path)
 p.add_argument("--receipt",type=Path); p.add_argument("--receipt-sha256")
 a=p.parse_args()
 try:
  if (a.action=="observe")!=(a.receipt is not None and a.receipt_sha256 is not None):raise ValueError("wrong receipt arguments")
  r=load(a.receipt,a.receipt_sha256) if a.action=="observe" else None
  s=execute(load(a.state,a.state_sha256),a.action,a.artifact,r,a.receipt_sha256)
 except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:print("Input rejected:",e,file=sys.stderr);return 2
 print(json.dumps(s,sort_keys=True,indent=2));return 0
if __name__=="__main__":sys.exit(main())
