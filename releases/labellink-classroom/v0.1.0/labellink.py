"""Fictional static HTML label and description classroom comparison."""
import argparse,hashlib,html,io,json,re,sys,zipfile
from pathlib import Path
from upstream.anchoraccess import audit,compare
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.labellink.lesson.v1"
MAX_PACKET=8*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode()
def pairs(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate field")
        d[k]=v
    return d
def fields(d,keys):
    if type(d) is not dict or set(d)!=set(keys.split()):raise ValueError("unexpected fields")
def text(v,n):
    if type(v) is not str or not 1<=len(v)<=n or not v.isprintable() or v!=v.strip():raise ValueError("invalid classroom text")
    return v
def read(path,limit):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("regular local file required")
    with p.open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("file too large")
    return b
def lesson(raw):
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title controls")
    if o["schema"]!=SCHEMA:raise ValueError("invalid schema")
    text(o["title"],120)
    if type(o["controls"]) is not list or not 1<=len(o["controls"])<=32:raise ValueError("1–32 invented controls required")
    ids=set()
    for c in o["controls"]:
        fields(c,"id label description before after")
        k=c["id"]
        if type(k) is not str or not re.fullmatch("[a-z][a-z0-9-]{0,39}",k) or k in ids:raise ValueError("unique control ID required")
        ids.add(k);text(c["label"],120);text(c["description"],300)
        for stage in ("before","after"):
            v=c[stage];fields(v,"label_mode description_mode")
            if v["label_mode"] not in ("linked","missing","incorrect-target") or v["description_mode"] not in ("linked","unlinked","missing-target"):raise ValueError("unknown declared relationship")
    return o
def render(o,stage):
    esc=lambda s:html.escape(s,quote=True)
    lines=['<!doctype html><html lang="en"><head><meta charset="utf-8"><title>'+esc(o['title'])+'</title></head><body><main><h1>'+esc(o['title'])+'</h1>','<p>Fictional static label exercise; enter no personal information. Nothing is submitted.</p>']
    for c in o["controls"]:
        k=c["id"];v=c[stage];control="control-"+k;hint="hint-"+k
        lines.append("<section>")
        if v["label_mode"]!="missing":
            target=control if v["label_mode"]=="linked" else "missing-label-"+k
            lines.append('<label for="'+target+'">'+esc(c["label"])+'</label>')
        # Static examples are noninteractive; no form, scripts or persistence.
        ref=hint if v["description_mode"]=="linked" else "missing-hint-"+k if v["description_mode"]=="missing-target" else None
        lines.append('<input type="text" id="'+control+'" readonly'+(' aria-describedby="'+ref+'"' if ref else '')+'>')
        lines.append('<p id="'+hint+'">'+esc(c["description"])+'</p></section>')
    lines+=['<p>'+esc(CREDIT)+'</p></main></body></html>']
    return ("\n".join(lines)+"\n").encode()
def evaluate(raw):
    o=lesson(raw);before=render(o,"before");after=render(o,"after")
    a,b=audit(before,"before.html"),audit(after,"after.html");delta=compare(a,b)
    # Independently expected static-rule counts for this fixed markup grammar.
    for stage,r in (("before",a),("after",b)):
        expected={}
        for c in o["controls"]:
            q=c[stage]
            for code,cond in (("missing-input-name",q["label_mode"]!="linked"),("label-target",q["label_mode"]=="incorrect-target"),("broken-reference",q["description_mode"]=="missing-target")):
                if cond:expected[code]=expected.get(code,0)+1
        if r["counts"]!=expected:raise ArithmeticError("native audit differs from fixed exercise grammar")
    report={"schema":"stackweft.labellink.report.v1","credit":CREDIT,"source_sha256":sha(raw),"before":a,"after":b,"changes":delta}
    worksheet=["# "+o["title"],CREDIT,"","Inspect the two local pages. For each control, identify the label relationship, whether a description target exists, and whether a native rule finding changes."]
    for c in o["controls"]:worksheet.append("- "+c["id"]+": before ____; after ____; finding change ____")
    answer=["# "+o["title"]+" — answer key",CREDIT,"","Before counts: "+str(a["counts"]),"After counts: "+str(b["counts"])]
    for c in o["controls"]:answer.append("- "+c["id"]+": "+str(c["before"])+" -> "+str(c["after"]))
    files={"source.json":raw,"before.html":before,"after.html":after,"worksheet.txt":("\n".join(worksheet)+"\n").encode(),"answer-key.txt":("\n".join(answer)+"\n").encode(),"report.json":enc(report)}
    files["manifest.json"]=enc({"files":{k:sha(v) for k,v in sorted(files.items())}})
    return files
def bundle(raw):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        for k,v in sorted(evaluate(raw).items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    packet=out.getvalue()
    if len(packet)>MAX_PACKET:raise ValueError("packet exceeds shared 8 MiB bound")
    return packet
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    b=s.add_parser("build");b.add_argument("source");b.add_argument("packet",type=Path)
    v=s.add_parser("verify");v.add_argument("source");v.add_argument("packet",type=Path);v.add_argument("pin")
    a=p.parse_args()
    try:
        packet=bundle(read(a.source,65536))
        if a.cmd=="build":
            if a.packet.suffix.lower()!=".zip":raise ValueError("ZIP output required")
            with a.packet.open("xb") as f:f.write(packet)
            print(sha(packet))
        else:
            existing=read(a.packet,MAX_PACKET)
            if sha(existing)!=a.pin or existing!=packet:raise ValueError("exact replay mismatch")
            print("Verified",a.pin)
        return 0
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError,RecursionError) as e:
        print("LabelLink:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
