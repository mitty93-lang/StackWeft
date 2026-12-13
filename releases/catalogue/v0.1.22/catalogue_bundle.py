"""Synthicsoft Labs StackWeft RelationPack: checksummed catalogue exchange.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import unicodedata
from zipfile import BadZipFile, ZipFile, ZipInfo
from stackweft import unique,validate

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
TABLES={"categories.csv":("category_id","domain","type","name"),
        "offerings.csv":("offering_id","name","provider","observed_on","source_url"),
        "relations.csv":("offering_id","category_id","evidence_url")}
META="metadata.json"; CHECK="SHA256SUMS"
MAX_FILE=8*1024*1024


def sha(b):return hashlib.sha256(b).hexdigest()


def spreadsheet(text):
    # Neutralize formula-like strings while keeping predictable roundtrip text.
    if unicodedata.normalize("NFKC",text).lstrip().startswith(("=","+","-","@")) or text[:1] in ("\t","\r","\n"):
        return "'"+text
    return text


def csv_bytes(name,rows,mode):
    f=io.StringIO(newline="")
    w=csv.writer(f,lineterminator="\n")
    w.writerow(TABLES[name])
    for row in rows:
        w.writerow(spreadsheet(x) if mode=="spreadsheet" else x for x in row)
    return f.getvalue().encode()


def build(raw,mode):
    if mode not in {"spreadsheet","raw"}:raise ValueError("invalid export mode")
    if len(raw)>MAX_FILE:raise ValueError("catalogue input exceeds 8 MiB")
    d=validate(json.loads(raw,object_pairs_hook=unique))
    cats=sorted(d["categories"],key=lambda x:x["id"]); opts=sorted(d["offerings"],key=lambda x:x["id"])
    c=[(x["id"],x["domain"],x["type"],x["name"]) for x in cats]
    o=[(x["id"],x["name"],x["provider"],x["observed_on"],x["source_url"]) for x in opts]
    edges=[(x["id"],k,x.get("capability_sources",{}).get(k,x["source_url"])) for x in opts for k in sorted(x["category_ids"])]
    values={name:csv_bytes(name,rows,mode) for name,rows in zip(TABLES,(c,o,edges))}
    meta={"schema":"stackweft.relationpack.v1","mode":mode,"catalogue_version":d["version"],
          "catalogue_sha256":sha(raw),"row_counts":dict(zip(TABLES,map(len,(c,o,edges)))),
          "primary_keys":{"categories.csv":["category_id"],"offerings.csv":["offering_id"],"relations.csv":["offering_id","category_id"]},
          "foreign_keys":{"relations.csv":{"offering_id":"offerings.csv.offering_id","category_id":"categories.csv.category_id"}},
          "attribution":CREDIT}
    values[META]=(json.dumps(meta,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
    if any(len(x)>MAX_FILE for x in values.values()):raise ValueError("export member exceeds 8 MiB")
    values[CHECK]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(values.items())).encode()
    archive=io.BytesIO()
    with ZipFile(archive,"w") as z:
        for name,data in sorted(values.items()):
            item=ZipInfo(name,(2026,12,13,0,0,0));item.create_system=3;item.external_attr=0o100644<<16
            z.writestr(item,data)
    return archive.getvalue()


def verify(raw):
    if len(raw)>5*MAX_FILE:raise ValueError("archive exceeds 40 MiB")
    names=set(TABLES)|{META,CHECK}
    with ZipFile(io.BytesIO(raw)) as z:
        if len(z.namelist())!=len(names) or set(z.namelist())!=names:
            raise ValueError("unexpected or duplicate archive members")
        if any(x.file_size>MAX_FILE or x.is_dir() for x in z.infolist()):raise ValueError("invalid archive member size")
        v={n:z.read(n) for n in names}
    expected="".join(f"{sha(v[k])}  {k}\n" for k in sorted(names-{CHECK})).encode()
    if v[CHECK]!=expected:raise ValueError("manifest checksum mismatch")
    meta=json.loads(v[META],object_pairs_hook=unique)
    digest=meta.get("catalogue_sha256","") if type(meta) is dict else ""
    if (type(meta) is not dict or meta.get("schema")!="stackweft.relationpack.v1" or
        meta.get("attribution")!=CREDIT or meta.get("mode") not in ("spreadsheet","raw") or
        type(digest) is not str or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest)):
        raise ValueError("invalid metadata")
    tables={}
    for n,header in TABLES.items():
        it=csv.reader(io.StringIO(v[n].decode(),newline=""),strict=True)
        if next(it,None)!=list(header):raise ValueError("invalid CSV schema")
        lines=list(it)
        if any(len(row)!=len(header) for row in lines):raise ValueError("invalid CSV row")
        tables[n]=lines
    c,o,rel=(tables[n] for n in TABLES)
    cats={r[0] for r in c};opts={r[0] for r in o}
    if len(cats)!=len(c) or len(opts)!=len(o) or len({tuple(r[:2]) for r in rel})!=len(rel):
        raise ValueError("duplicate primary key")
    if any(r[0] not in opts or r[1] not in cats for r in rel):raise ValueError("broken catalogue relationship")
    counts={n:len(rows) for n,rows in tables.items()}
    if counts!=meta.get("row_counts"):raise ValueError("incorrect table row counts")
    return {"schema":meta["schema"],"mode":meta["mode"],"row_counts":counts,
            "catalogue_sha256":digest,"package_sha256":sha(raw)}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    exp=sub.add_parser("build");exp.add_argument("output",type=Path)
    exp.add_argument("--catalogue",type=Path,default=Path(__file__).with_name("catalogue-v0.1.22.json"))
    exp.add_argument("--raw",action="store_true",help="preserve native text; do not open raw exports in spreadsheets")
    ver=sub.add_parser("verify");ver.add_argument("archive",type=Path)
    a=p.parse_args()
    try:
        if a.mode=="verify":
            with a.archive.open("rb") as f:r=verify(f.read(5*MAX_FILE+1))
        else:
            with a.catalogue.open("rb") as f:out=build(f.read(MAX_FILE+1),"raw" if a.raw else "spreadsheet")
            r=verify(out)
            with a.output.open("xb") as f:f.write(out)
        print(json.dumps(r,sort_keys=True,indent=2))
    except (OSError,BadZipFile,ValueError,TypeError,csv.Error,RecursionError) as ex:p.exit(2,f"{ex}\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
