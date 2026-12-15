"""Offline meeting transcript review from quoted, human-supplied utterances."""
from __future__ import annotations
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

CREDIT = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SOURCE_SHA = "56e29112cd89cfba76fbf8f10215eb245cc89b0d3d27355ba14b406a7ea7776c"
CLOSED = "who what where when why how which whose whom do does did are is was were am has have had can could would should will may might must shall you we they it i anyone somebody tell explain think know need want able possible right correct okay yes no please and so then but".split()
NS = "{http://nite.sourceforge.net/}id"
LABELS = {"ami_da_5", "ami_da_8", "ami_da_11", "ami_da_13"}
SCENARIO = re.compile(r"(?:ES2|IS1|TS3)[0-9]{3}[a-d]")
WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
FEATURES = tuple(["terminal-question", "any-question", "one-word", "short", "long"] +
                 [f"{location}:{word}" for location in ("first", "second", "any") for word in CLOSED])

def dumps(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False) + "\n"

def features(text):
    words = WORD.findall(text.lower())
    out = set()
    if text.rstrip().endswith("?"): out.add("terminal-question")
    if "?" in text: out.add("any-question")
    if len(words) == 1: out.add("one-word")
    if len(words) <= 5: out.add("short")
    if len(words) > 12: out.add("long")
    for i, place in enumerate(("first", "second")):
        if len(words) > i and words[i] in CLOSED: out.add(f"{place}:{words[i]}")
    out.update(f"any:{word}" for word in set(words).intersection(CLOSED))
    return sorted(out)

def score(model, text):
    weights = model["weights"]
    return round(model["intercept"] + math.fsum(weights[f] for f in features(text)), 8)

def validate(model):
    if set(model) != {"schema", "attribution", "intercept", "weights", "threshold"} or model["schema"] != "stackweft.agendacue.model.v1" or model["attribution"] != CREDIT:
        raise ValueError("unknown model schema or attribution")
    if not isinstance(model["weights"], dict) or set(model["weights"]) != set(FEATURES):
        raise ValueError("wrong feature set")
    if any(type(x) not in (int,float) or not math.isfinite(x) or abs(x) > 1000 for x in [model["threshold"],model["intercept"],*model["weights"].values()]):
        raise ValueError("invalid model weight")
    return model

def inspect(model, rows, policy="model"):
    if policy not in ("model","punctuation"): raise ValueError("unknown review policy")
    seen = set()
    out = []
    for r in rows:
        if set(r) != {"id","speaker","start","end","text"} or any(not isinstance(x,str) for x in r.values()):
            raise ValueError("use CSV columns id,speaker,start,end,text with no extras")
        data={k:r[k].strip() for k in r}
        if not data["id"] or data["id"] in seen or len(data["id"])>128 or not (0<len(data["speaker"])<=128) or not (0<len(data["text"])<=10000):
            raise ValueError("invalid or duplicate id, or invalid speaker/text")
        if any(not x.isprintable() for x in [data["id"],data["speaker"],data["text"]]):
            raise ValueError("control character in transcript")
        start,end=map(float,(data["start"],data["end"]))
        if not (0 <= start <= end <= 86400):
            raise ValueError("invalid start/end seconds")
        seen.add(data["id"])
        s=score(model,data["text"])
        out.append({**data,"start":start,"end":end,"margin":round(s-model["threshold"],8),"review": (s>=model["threshold"] if policy=="model" else "?" in data["text"])})
        if len(out)>100000: raise ValueError("row limit exceeded")
    if not out: raise ValueError("no transcript rows")
    ranked=sorted((r for r in out if r["review"]),key=lambda r:(-r["margin"],r["start"],r["id"]))
    return {"policy":policy,"rows":len(out),"review_count":len(ranked),"review_queue":ranked}

def source(path):
    if sha256(path.read_bytes()).hexdigest()!=SOURCE_SHA:
        raise ValueError("unexpected AMI annotation archive SHA-256")
    with zipfile.ZipFile(path) as z:
        for member in sorted(z.namelist()):
            match=re.fullmatch(r"dialogueActs/([A-Z0-9a-z]+)\.([A-D])\.dialog-act\.xml",member)
            if not match or not SCENARIO.fullmatch(match[1]): continue
            meeting,speaker=match.groups()
            stem=f"{meeting}.{speaker}"
            wfile=f"words/{stem}.words.xml"
            if wfile not in z.namelist(): raise ValueError(f"missing {wfile}")
            nodes=list(ET.fromstring(z.read(wfile)))
            index={n.get(NS):i for i,n in enumerate(nodes)}
            for act in ET.fromstring(z.read(member)).findall("dact"):
                pointers=[n.get("href","") for n in act if n.get("role")=="da-aspect"]
                if len(pointers)!=1: continue
                selected={}
                for node in act:
                    if not node.tag.endswith("}child"): continue
                    href=node.get("href","")
                    if not href.startswith(stem+".words.xml#"): raise ValueError(f"unexpected span owner: {member}")
                    ids=re.findall(r"id\(([^)]+)\)",href)
                    if len(ids) not in (1,2): raise ValueError(f"bad span: {member}")
                    left,right=index[ids[0]],index[ids[-1]]
                    if right<left: raise ValueError("inverted source span")
                    for i in range(left,right+1):
                        n=nodes[i]
                        if n.tag=="w" and n.text and n.get("starttime") is not None and n.get("endtime") is not None: selected[i]=n
                parts=[selected[i] for i in sorted(selected)]
                if not parts: continue
                text=" ".join(n.text.strip() for n in parts)
                if not WORD.search(text): continue
                yield meeting[:-1],int(any(pointers[0].endswith(f"({v})") for v in LABELS)),{"id":act.get(NS),"speaker":speaker,"start":parts[0].get("starttime"),"end":parts[-1].get("endtime"),"text":text}

def split_for(family):
    bucket=int(sha256(("stackweft-agenda-v1:"+family).encode()).hexdigest()[:8],16)%10
    return "test" if bucket in (0,1) else "validation" if bucket==2 else "train"

def metrics(y, decisions):
    cm=Counter(zip(y,decisions))
    tp,fp,fn,tn=[cm[k] for k in [(1,True),(0,True),(1,False),(0,False)]]
    return {"tp":tp,"fp":fp,"fn":fn,"tn":tn,"f1":round(2*tp/max(1,2*tp+fp+fn),8),"precision":round(tp/max(1,tp+fp),8),"recall":round(tp/max(1,tp+fn),8)}

def train(source_path,out):
    data={k:[] for k in ("train","validation","test")}
    for family,y,r in source(source_path): data[split_for(family)].append((family,y,r))
    counts=Counter(y for _,y,_ in data["train"])
    freq=Counter((y,f) for _,y,r in data["train"] for f in features(r["text"]))
    if min(counts.values())<20 or len(counts)!=2: raise ValueError("unqualified source split")
    p={y:{f:(freq[y,f]+1)/(counts[y]+2) for f in FEATURES} for y in (0,1)}
    intercept=math.log((counts[1]+1)/(counts[0]+1))+math.fsum(math.log((1-p[1][f])/(1-p[0][f])) for f in FEATURES)
    coef={f:round(math.log(p[1][f]/p[0][f])-math.log((1-p[1][f])/(1-p[0][f])),12) for f in FEATURES}
    m={"schema":"stackweft.agendacue.model.v1","attribution":CREDIT,"intercept":round(intercept,12),"weights":coef,"threshold":0}
    v=data["validation"]
    vy=[y for _,y,r in v]
    vs=[score(m,r["text"]) for _,y,r in v]
    grid=[x/4 for x in range(-48,49)]
    m["threshold"]=max(grid,key=lambda t:(metrics(vy,(s>=t for s in vs))["f1"],t))
    e={}
    for key, group in data.items():
        labels=[y for _,y,r in group]
        e[key]={"rows":len(group),"families":sorted({f for f,_,_ in group}),"positives":sum(labels),
                "split_sha256":sha256(dumps([[f,y,r["id"]] for f,y,r in group]).encode()).hexdigest(),
                "model":metrics(labels,(score(m,r["text"])>=m["threshold"] for _,_,r in group)),
                "punctuation":metrics(labels,("?" in r["text"] for _,_,r in group)),
                "always_no":metrics(labels,(False for _ in group)),
                "stripped_punctuation_model":metrics(labels,(score(m,r["text"].replace("?",""))>=m["threshold"] for _,_,r in group))}
    held=data["test"]
    yes=[r for _,y,r in held if y and score(m,r["text"])>=m["threshold"]][:3]
    no=[r for _,y,r in held if not y and score(m,r["text"])<m["threshold"]][:3]
    example=yes+no
    if len(example)!=6: raise ValueError("unable to select published examples")
    out.mkdir(parents=True,exist_ok=True)
    for name, obj in {"weights":m,"evaluation":e,"example":example,"example-result":inspect(m,example)}.items():
        (out/(name+".json")).write_text(dumps(obj),encoding="utf-8")
    with (out/"example.csv").open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=["id","speaker","start","end","text"],lineterminator="\n")
        writer.writeheader(); writer.writerows(example)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    t=sub.add_parser("fit"); t.add_argument("archive",type=Path); t.add_argument("out",type=Path)
    q=sub.add_parser("queue"); q.add_argument("transcript",type=Path); q.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
    q.add_argument("--policy",choices=("punctuation","model"),default="punctuation")
    args=p.parse_args()
    try:
        if args.cmd=="fit": train(args.archive,args.out)
        else:
            if args.transcript.stat().st_size>16_000_000: raise ValueError("transcript exceeds 16 MB")
            m=validate(json.loads(args.weights.read_text(encoding="utf-8")))
            with args.transcript.open(encoding="utf-8-sig",newline="") as f:
                r=csv.DictReader(f,strict=True)
                if r.fieldnames is None or len(r.fieldnames)!=5 or set(r.fieldnames)!={"id","speaker","start","end","text"}:
                    raise ValueError("invalid transcript header")
                sys.stdout.write(dumps(inspect(m,r,args.policy)))
        return 0
    except (OSError,ValueError,TypeError,KeyError,ET.ParseError,zipfile.BadZipFile,csv.Error) as exc:
        print(f"agendacue: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__": raise SystemExit(main())
