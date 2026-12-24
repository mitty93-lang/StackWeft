"""Local digit-annotation desk with durable review history and pinned exports."""
import argparse,json,os,sqlite3,sys
from pathlib import Path
import labelrelay as l

def connect(db):
    if not db.is_file():raise ValueError("review database not found")
    c=sqlite3.connect(db,timeout=10,isolation_level=None)
    c.row_factory=sqlite3.Row
    return c
def weights():
    return l.load_weights(l.RUN/"weights.json")
def init(db,cases):
    w,h=weights();x=l.read(cases);q=l.queue(x,w,h)
    fd=os.open(db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    c=connect(db)
    try:
        c.executescript("BEGIN IMMEDIATE; CREATE TABLE session (id INTEGER PRIMARY KEY CHECK(id=1), cases TEXT NOT NULL, queue TEXT NOT NULL); CREATE TABLE events (rev INTEGER PRIMARY KEY, case_id TEXT NOT NULL, digit INTEGER, previous TEXT NOT NULL, digest TEXT NOT NULL);")
        c.execute("INSERT INTO session VALUES (1,?,?)",(l.encode(x),l.encode(q)));c.execute("COMMIT")
        return q["queue_id"]
    except BaseException:
        c.close();db.unlink();raise
    finally:c.close()
def state(c):
    row=c.execute("SELECT cases, queue FROM session WHERE id=1").fetchone()
    if row is None:raise ValueError("missing session")
    x,q=map(json.loads,(row["cases"],row["queue"]));w,h=weights()
    if l.encode(l.queue(x,w,h))!=l.encode(q):raise ValueError("source/weights/queue mismatch")
    known={r["id"] for r in q["items"]};labels={};prior=q["queue_id"];revision=0
    for event in c.execute("SELECT rev,case_id,digit,previous,digest FROM events ORDER BY rev"):
        rev,ident,digit,previous,sha=tuple(event)
        if rev!=revision+1 or ident not in known or previous!=prior or (digit is not None and (type(digit) is not int or not 0<=digit<=9)) or sha!=l.identity([previous,rev,ident,digit]):raise ValueError("review-history mismatch")
        if digit is None:
            if ident not in labels:raise ValueError("invalid clear")
            del labels[ident]
        else:labels[ident]=digit
        prior=sha;revision=rev
    return x,q,w,h,labels,revision,prior
def snap(db):
    c=connect(db)
    try:
        c.execute("BEGIN")
        x,q,w,h,labels,rev,sha=state(c)
        coords={r["id"]:r["coordinates"] for r in x["items"]}
        pending=[r for r in q["items"] if r["id"] not in labels]
        return {"queue_id":q["queue_id"],"revision":rev,"history_sha256":sha,"reviewed":len(labels),"remaining":len(pending),"next":{**pending[0],"coordinates":coords[pending[0]["id"]]} if pending else None}
    finally:c.close()
def change(db,expected,ident,digit):
    c=connect(db)
    try:
        c.execute("BEGIN IMMEDIATE")
        x,q,w,h,labels,rev,prior=state(c)
        if type(expected) is not int or expected!=rev:raise ValueError("stale revision: refresh status")
        if ident not in {r["id"] for r in q["items"]}:raise ValueError("unknown case")
        if digit is None and ident not in labels:raise ValueError("case has no label to clear")
        if digit is not None and (type(digit) is not int or not 0<=digit<=9):raise ValueError("digit must be 0–9")
        new=rev+1;c.execute("INSERT INTO events VALUES (?,?,?,?,?)",(new,ident,digit,prior,l.identity([prior,new,ident,digit])));c.execute("COMMIT")
    finally:c.close()
    return snap(db)
def export(db,expected,partial):
    c=connect(db)
    try:
        c.execute("BEGIN")
        x,q,w,h,labels,rev,sha=state(c)
        if rev!=expected:raise ValueError("stale revision: refresh status")
        decisions={"schema":"labelrelay.decisions.v1","queue_id":q["queue_id"],"items":[{"id":k,"digit":v} for k,v in sorted(labels.items())]}
        receipt=l.finalize(x,w,h,q,decisions)
        if receipt["unresolved"] and not partial:raise ValueError("unreviewed cases remain; use --partial for an explicit partial receipt")
        return {"schema":"labelrelay.desk-export.v2","revision":rev,"history_sha256":sha,"receipt":receipt,"decisions":decisions}
    finally:c.close()
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="action",required=True)
    a=s.add_parser("init");a.add_argument("db",type=Path);a.add_argument("cases",type=Path)
    a=s.add_parser("status");a.add_argument("db",type=Path)
    for k in ("label","clear"):
        a=s.add_parser(k);a.add_argument("db",type=Path);a.add_argument("revision",type=int);a.add_argument("id")
        if k=="label":a.add_argument("digit",type=int)
    a=s.add_parser("export");a.add_argument("db",type=Path);a.add_argument("revision",type=int);a.add_argument("output",type=Path);a.add_argument("--partial",action="store_true")
    args=p.parse_args()
    try:
        if args.action=="init":init(args.db,args.cases);out=snap(args.db)
        elif args.action=="status":out=snap(args.db)
        elif args.action in ("label","clear"):out=change(args.db,args.revision,args.id,args.digit if args.action=="label" else None)
        else:
            out=export(args.db,args.revision,args.partial);l.output(args.output,out);out={"exported":str(args.output),"receipt_sha256":l.identity(out)}
        print(l.encode(out),end="")
    except (ValueError,OSError,sqlite3.Error,KeyError,TypeError,RecursionError) as e:p.exit(2,f"annotation desk: {e}\n")
if __name__=="__main__":main()
