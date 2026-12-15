"""Find reviewable Python 2 migration markers locally without executing or editing code."""
from __future__ import annotations
import argparse
import ast
from collections import Counter
from hashlib import sha256
from io import BytesIO,StringIO
import json
import math
from pathlib import Path,PurePosixPath
import re
import sys
import tarfile
import tokenize
import warnings

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
HASH2="aa3822dc1615ccaf88352f1c4f2e5687d708be9a45c4c1c93cec64ee123dbec7"
HASH3="f17bfa7f531634cae186e3c1d6a6f48704febeddf86c59a3998bf4e7d128191f"
LEGACY={"ConfigParser":"configparser","Queue":"queue","StringIO":"io","cStringIO":"io","cPickle":"pickle","copy_reg":"copyreg",
        "SocketServer":"socketserver","urlparse":"urllib.parse","urllib2":"urllib.request, urllib.error or urllib.parse",
        "BaseHTTPServer":"http.server","SimpleHTTPServer":"http.server","CGIHTTPServer":"http.server","httplib":"http.client",
        "xmlrpclib":"xmlrpc.client","SimpleXMLRPCServer":"xmlrpc.server","thread":"_thread or threading",
        "__builtin__":"builtins","Tkinter":"tkinter","tkFileDialog":"tkinter.filedialog"}
BUILTINS={"xrange":"range","raw_input":"input","unicode":"str","basestring":"str","unichr":"chr","long":"int"}
MODERN=set(["configparser","queue","io","pickle","copyreg","socketserver","urllib","http","xmlrpc","threading","builtins","tkinter","pathlib","functools","contextlib"])
OLD_ATTR={"iteritems":"items","iterkeys":"keys","itervalues":"values","has_key":"membership test or schema review","next":"next(iterator), if appropriate"}
VARS={"async","await","print","yield","raise","except","super","nonlocal","memoryview","format","bytes","bytearray","zip","map","filter","range","str","asyncio","typing"}
STATIC=tuple(sorted({"python3_parse_error","legacy_import","legacy_builtin","legacy_method","fstring","ret_annotation","future","import_modern","print_stmt","exec_stmt","except_comma","super_no_args"}|{f"name:{x}" for x in VARS}))

def dump(o):
    return json.dumps(o,ensure_ascii=True,indent=2,sort_keys=True,allow_nan=False)+"\n"

def text(b):
    if len(b)>1_000_000 or b"\x00" in b:raise ValueError("not a supported Python source file")
    e,_=tokenize.detect_encoding(BytesIO(b).readline)
    return b.decode(e)

def statements(source):
    active=[]
    ts=tokenize.generate_tokens(StringIO(source).readline)
    for t in ts:
        if t.type in (tokenize.ENCODING,tokenize.NL,tokenize.INDENT,tokenize.DEDENT,tokenize.COMMENT):continue
        if t.type in (tokenize.NEWLINE,tokenize.ENDMARKER) or t.string==";" and t.type==tokenize.OP:
            if active:yield active
            active=[]
        else:
            active.append(t)

def imports(q):
    vals=[t.string for t in q]
    if not vals:return []
    if vals[0]=="from" and len(vals)>2 and q[1].type==tokenize.NAME:return [q[1]]
    if vals[0]=="import" and len(vals)>1:
        return [q[i] for i in range(1,len(q)) if (i==1 or vals[i-1]==",") and q[i].type==tokenize.NAME]
    return []

def extract(source):
    findings=[]; feats=set()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",SyntaxWarning)
            ast.parse(source)
    except (SyntaxError,ValueError,RecursionError):feats.add("python3_parse_error")
    for q in statements(source):
        vals=[t.string for t in q]
        if vals[0] in ("print","exec") and len(vals)>1 and vals[1] not in ("(","=",".","[",":"):
            feats.add(vals[0]+"_stmt")
            findings.append((q[0],"legacy_statement",f"Review {vals[0]} statement as a function call"))
        if vals[0]=="except" and len(vals)>3 and "," in vals[1:-1] and "(" not in vals:
            feats.add("except_comma");findings.append((q[0],"legacy_exception","Review exception binding with as"))
        if vals[0]=="from" and len(vals)>2 and vals[1]=="__future__":feats.add("future")
        if "->" in vals:feats.add("ret_annotation")
        if any(vals[i:i+3]==["super","(",")"] for i in range(max(0,len(vals)-2))):feats.add("super_no_args")
        for x in imports(q):
            if x.string in LEGACY:
                feats.add("legacy_import")
                findings.append((x,"legacy_import",f"Review {x.string} migration to {LEGACY[x.string]}"))
            if x.string in MODERN:feats.add("import_modern")
        for i,x in enumerate(q):
            if x.type==tokenize.STRING and re.match(r"[fF][rR]?['\"]|[rR][fF]['\"]",x.string):feats.add("fstring")
            if x.type!=tokenize.NAME:continue
            n=x.string
            if n in VARS:feats.add("name:"+n)
            if n in BUILTINS and i+1<len(q) and vals[i+1]=="(" and (not i or vals[i-1] not in (".","def")):
                feats.add("legacy_builtin");findings.append((x,"legacy_builtin",f"Review {n} call and {BUILTINS[n]} semantics"))
            if n in OLD_ATTR and i>0 and vals[i-1]=="." and i+1<len(q) and vals[i+1]=="(":
                feats.add("legacy_method")
                if n!="next":findings.append((x,"legacy_method",f"Review .{n}() and {OLD_ATTR[n]}"))
    r=[{"line":t.start[0],"column":t.start[1]+1,"token":t.string,"kind":k,"review":v} for t,k,v in findings]
    r.sort(key=lambda a:(a["line"],a["column"],a["kind"]))
    return sorted(feats),r

def scan(src):
    f,r=extract(text(src));return {"findings":r,"count":len(r),"parseable_by_this_python3": "python3_parse_error" not in f,
                                  "source_sha256":sha256(src).hexdigest()}

EXCLUDED={"test","tests","idlelib","ensurepip","lib2to3","tkinter","turtledemo","sqlite3","distutils","lib-tk","venv","site-packages"}

def archive(path,expected):
    if sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError("unexpected CPython archive SHA-256")
    result={}
    with tarfile.open(path,"r:gz") as t:
        for m in t:
            pp=PurePosixPath(m.name);q=pp.parts
            if len(q)<3 or q[1]!="Lib" or q[2] in EXCLUDED or any(x in (".","..") for x in q) or not m.isfile() or pp.suffix!=".py" or m.size>1_000_000:continue
            key="/".join(q[2:]);data=t.extractfile(m)
            if data is None or key in result:raise ValueError("duplicate or invalid reviewed module path")
            result[key]=data.read()
    return result

def label_group(p):return p.split("/")[0].removesuffix(".py").lstrip("_")

def split(k):
    return "test" if int(sha256(("portstencil-v1:"+k).encode()).hexdigest()[:8],16)%5==0 else "fit"

def valid(model):
    if not isinstance(model,dict) or model.get("schema")!="stackweft.portstencil.v1" or model.get("attribution")!=CREDIT: raise ValueError("invalid release-origin weights")
    w=model.get("weights")
    if not isinstance(w,dict) or set(w)!=set(STATIC) or any(type(x) not in (float,int) or not math.isfinite(x) or abs(x)>100 for x in [model.get("intercept"),*w.values()]):
        raise ValueError("invalid coefficient set")
    return model

def predict(m,f):
    if not isinstance(f,list) or any(not isinstance(x,str) or x not in STATIC for x in f) or len(f)!=len(set(f)):
        raise ValueError("invalid feature vector")
    y=round(m["intercept"]+math.fsum(m["weights"][a] for a in f),8)
    return {"older_archive_style":y>=0,"log_odds":y}

def fit(a,b,out):
    older,newer=archive(a,HASH2),archive(b,HASH3)
    cuts={"fit":[],"test":[]};skip=0
    for k in sorted(older.keys()&newer.keys()):
        try:x=extract(text(older[k]))[0];y=extract(text(newer[k]))[0]
        except (ValueError,SyntaxError,tokenize.TokenError,UnicodeError,RecursionError):skip+=1;continue
        cuts[split(label_group(k))].extend(((k,1,x),(k,0,y)))
    rows=cuts["fit"]; t=cuts["test"]
    if min(len(rows),len(t))<30:raise ValueError("insufficient grouped fit or holdout files")
    count=Counter(y for _,y,_ in rows); hit=Counter((y,g) for _,y,f in rows for g in f)
    p={y:{g:(hit[y,g]+1)/(count[y]+2) for g in STATIC} for y in (0,1)}
    b=math.log((count[1]+1)/(count[0]+1))+math.fsum(math.log((1-p[1][g])/(1-p[0][g])) for g in STATIC)
    m={"schema":"stackweft.portstencil.v1","attribution":CREDIT,"intercept":round(b,12),
       "weights":{g:round(math.log(p[1][g]/p[0][g])-math.log((1-p[1][g])/(1-p[0][g])),12) for g in STATIC}}
    e={}
    for k,v in cuts.items():
        e[k]={"files":len(v),"families":len({label_group(q) for q,_,_ in v}),"skipped_pairs":skip,
           "split_sha256":sha256(dump([[q,y] for q,y,_ in v]).encode()).hexdigest(),
           "model_correct":sum(predict(m,f)["older_archive_style"]==bool(y) for _,y,f in v),
           "python3_parser_correct":sum(("python3_parse_error" in f)==bool(y) for _,y,f in v),
           "legacy_marker_correct":sum(any(g in f for g in ("legacy_import","legacy_builtin","legacy_method","print_stmt","exec_stmt","except_comma"))==bool(y) for _,y,f in v),
           "majority_correct":len(v)//2}
    k,y,f=t[0]
    e["example_provenance"]={"path":"Lib/"+k,"archive":"v2.7.18" if y else "v3.10.19"}
    out.mkdir(parents=True,exist_ok=True)
    for k,v in {"weights":m,"evaluation":e,"example":f,"example-result":predict(m,f)}.items():
        (out/(k+".json")).write_text(dump(v),encoding="utf-8")

def main():
    pa=argparse.ArgumentParser(description=__doc__)
    sub=pa.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("scan");s.add_argument("path",type=Path);s.add_argument("--gate",action="store_true")
    f=sub.add_parser("fit");f.add_argument("older",type=Path);f.add_argument("newer",type=Path);f.add_argument("out",type=Path)
    q=sub.add_parser("score");q.add_argument("weights",type=Path);q.add_argument("feature_json",type=Path)
    a=pa.parse_args()
    try:
        if a.cmd=="fit":fit(a.older,a.newer,a.out)
        elif a.cmd=="score":sys.stdout.write(dump(predict(valid(json.loads(a.weights.read_text())),json.loads(a.feature_json.read_text()))))
        else:
            if a.path.stat().st_size>1_000_000:raise ValueError("source exceeds one MB")
            r=scan(a.path.read_bytes());sys.stdout.write(dump(r))
            if a.gate and (r["count"] or not r["parseable_by_this_python3"]):return 1
    except (SyntaxError,ValueError,KeyError,TypeError,tokenize.TokenError,tarfile.TarError,OSError) as e:
        print(f"portstencil: {e}",file=sys.stderr);return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
