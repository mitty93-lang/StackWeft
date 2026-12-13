"""SourceSpool: local evidence index for StackWeft releases.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from stackweft import unique,validate

DDL="""
CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE category(id TEXT PRIMARY KEY,domain TEXT NOT NULL,kind TEXT NOT NULL,name TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE offering(id TEXT PRIMARY KEY,name TEXT NOT NULL,provider TEXT NOT NULL,observed_on TEXT NOT NULL,
                      source_url TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE evidence(offering_id TEXT REFERENCES offering(id),category_id TEXT REFERENCES category(id),
                      url TEXT NOT NULL,PRIMARY KEY(offering_id,category_id)) WITHOUT ROWID;
CREATE INDEX by_category ON evidence(category_id);
CREATE INDEX by_domain ON category(domain,kind);
CREATE INDEX by_provider ON offering(provider COLLATE NOCASE,id);
"""
ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
REV=1


def load(path):
    with Path(path).open("rb") as f:
        raw=f.read(8_388_609)
    if len(raw)>8_388_608:
        raise ValueError("Catalogue input exceeds 8 MiB.")
    return raw,validate(json.loads(raw,object_pairs_hook=unique))


def build(source,dest):
    raw,d=load(source)
    dest=Path(dest).absolute()
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(prefix=".sourcespool-",dir=dest.parent) as tmp:
        temp=Path(tmp)/"index.sqlite"
        db=sqlite3.connect(temp)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute(f"PRAGMA user_version={REV}")
            db.executescript(DDL)
            with db:
                db.executemany("INSERT INTO meta VALUES (?,?)", sorted({
                    "attribution":ATTR,"source_sha256":hashlib.sha256(raw).hexdigest(),"version":d["version"]}.items()))
                db.executemany("INSERT INTO category VALUES (?,?,?,?)",
                    [(c["id"],c["domain"],c["type"],c["name"]) for c in sorted(d["categories"],key=lambda row:row["id"])])
                for o in sorted(d["offerings"],key=lambda row:row["id"]):
                    db.execute("INSERT INTO offering VALUES (?,?,?,?,?)",tuple(o[k] for k in ("id","name","provider","observed_on","source_url")))
                    db.executemany("INSERT INTO evidence VALUES (?,?,?)",[(o["id"],c,o.get("capability_sources",{}).get(c,o["source_url"]))
                                                                          for c in sorted(o["category_ids"])])
            if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Index integrity check failed.")
        finally:
            db.close()
        os.link(temp,dest)


def connect(path):
    db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA user_version").fetchone()[0]!=REV:
            raise ValueError("Unsupported index version; build a fresh index.")
        return db
    except BaseException:
        db.close();raise


def query(db,category=None,domain=None,kind=None,provider=None,after=None,limit=250):
    if not 1<=limit<=2000:
        raise ValueError("Limit must be between 1 and 2000.")
    sql="""SELECT o.id AS offering_id,o.name AS offering,o.provider,o.observed_on,
        c.id AS category_id,c.domain,c.kind,c.name AS category,e.url AS evidence_url
        FROM evidence e JOIN category c ON c.id=e.category_id JOIN offering o ON o.id=e.offering_id WHERE 1=1"""
    values=[]
    for value,expression in ((category,"c.id=?"),(domain,"c.domain=?"),(kind,"c.kind=?"),
                             (provider,"o.provider=? COLLATE NOCASE")):
        if value is not None:
            sql+=" AND "+expression;values.append(value)
    if after is not None:
        if not isinstance(after,str) or after.count("/")!=1:
            raise ValueError("Cursor must be offering/category.")
        o,c=after.split("/")
        if not o or not c:
            raise ValueError("Cursor must be offering/category.")
        sql+=" AND (o.id,c.id)>(?,?)";values.extend((o,c))
    rows=[dict(row) for row in db.execute(sql+" ORDER BY o.id,c.id LIMIT ?",(*values,limit+1))]
    cursor=None
    if len(rows)>limit:
        rows.pop()
        cursor=rows[-1]["offering_id"]+"/"+rows[-1]["category_id"]
    return {"results":rows,"next":cursor}


def coverage(db):
    return [dict(row) for row in db.execute("""SELECT c.domain,c.kind,COUNT(DISTINCT c.id) categories,
       COUNT(DISTINCT CASE WHEN e.offering_id IS NOT NULL THEN c.id END) AS mapped_categories,
       COUNT(DISTINCT e.offering_id) AS offerings,COUNT(e.offering_id) AS evidence_links
       FROM category c LEFT JOIN evidence e ON e.category_id=c.id GROUP BY c.domain,c.kind ORDER BY c.domain,c.kind""")]


def verify(db,source):
    raw,d=load(source)
    meta=dict(db.execute("SELECT key,value FROM meta").fetchall())
    if meta!={"attribution":ATTR,"source_sha256":hashlib.sha256(raw).hexdigest(),"version":d["version"]}:
        raise ValueError("Source digest or release metadata mismatch.")
    if [tuple(r) for r in db.execute("PRAGMA integrity_check")]!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Index integrity check failed.")
    for table,expected in (
        ("category",[(c["id"],c["domain"],c["type"],c["name"]) for c in d["categories"]]),
        ("offering",[(o["id"],o["name"],o["provider"],o["observed_on"],o["source_url"]) for o in d["offerings"]]),
        ("evidence",[(o["id"],i,o.get("capability_sources",{}).get(i,o["source_url"]))
                     for o in d["offerings"] for i in o["category_ids"]])):
        if sorted(tuple(r) for r in db.execute("SELECT * FROM "+table))!=sorted(expected):
            raise ValueError(f"{table} data differs from source.")
    return meta


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("build");a.add_argument("source");a.add_argument("index")
    a=sub.add_parser("verify");a.add_argument("source");a.add_argument("index")
    a=sub.add_parser("coverage");a.add_argument("index")
    a=sub.add_parser("query");a.add_argument("index")
    for key in ("category","domain","kind","provider","after"):
        a.add_argument("--"+key)
    a.add_argument("--limit",type=int,default=250)
    ar=p.parse_args()
    try:
        if ar.action=="build":
            build(ar.source,ar.index);r={"index":ar.index}
        else:
            db=connect(ar.index)
            try:
                if ar.action=="verify":r=verify(db,ar.source)
                elif ar.action=="coverage":r=coverage(db)
                else:r=query(db,ar.category,ar.domain,ar.kind,ar.provider,ar.after,ar.limit)
            finally:
                db.close()
        print(json.dumps(r,sort_keys=True,ensure_ascii=True))
    except (ValueError,OSError,sqlite3.Error,KeyError,TypeError,RecursionError) as err:
        p.exit(2,"sourcespool: "+str(err)+"\n")


if __name__=="__main__":
    main()
