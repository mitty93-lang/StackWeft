"""ShelfThread revision-preserving local reading notebook."""
import argparse,json,sqlite3,os,tempfile,difflib
from pathlib import Path
import shelfthread as s
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def canonical(x):return s.enc(x).encode()
def dbopen(db,write=False):
    if db.is_symlink() or (db.exists() and not db.is_file()):raise ValueError("regular local database required")
    c=sqlite3.connect(db if write else db.resolve().as_uri()+"?mode=ro",uri=not write,timeout=3)
    c.execute("PRAGMA trusted_schema=OFF")
    c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
    if write:
        s.open_db(c)
        c.execute("CREATE TABLE IF NOT EXISTS note_history(id TEXT NOT NULL,ordinal INTEGER NOT NULL,event TEXT NOT NULL,record TEXT NOT NULL,digest TEXT NOT NULL,PRIMARY KEY(id,ordinal))")
    return c
def id_ok(ident):
    if type(ident)is not str or not s.SAFE_ID.fullmatch(ident):raise ValueError("invalid local ID")
def current(c,ident):
    id_ok(ident);r=c.execute("SELECT title,note,tags,rev FROM entries WHERE id=?",(ident,)).fetchone()
    if r is None:return None
    x=s.entry(ident,r[0],r[1],json.loads(r[2]))
    if x["rev"]!=r[3]:raise ValueError("stored record digest mismatch")
    return x
def history(c,ident):
    id_ok(ident);out=[];parent=None
    exists=c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='note_history'").fetchone()
    if exists:
        for n,event,rec,di in c.execute("SELECT ordinal,event,record,digest FROM note_history WHERE id=? ORDER BY ordinal",(ident,)):
            if len(out)>=500:raise ValueError("history limit")
            x=json.loads(rec);expected=s.entry(x["id"],x["title"],x["note"],x["tags"])
            obj={"id":ident,"ordinal":n,"event":event,"parent":parent,"entry":x}
            if n!=len(out)+1 or x!=expected or x["id"]!=ident or event not in {"import","create","edit","restore"} or s.obj_sha(obj)!=di:raise ValueError("revision history mismatch")
            out.append({**obj,"digest":di});parent=di
    now=current(c,ident)
    if out and out[-1]["entry"]!=now:raise ValueError("current note not aligned with history; legacy write conflict")
    return out,now
def append(c,x,event,prior):
    if len(prior)>=500:raise ValueError("history limit")
    obj={"id":x["id"],"ordinal":len(prior)+1,"event":event,"parent":prior[-1]["digest"] if prior else None,"entry":x}
    digest=s.obj_sha(obj);c.execute("INSERT INTO note_history VALUES(?,?,?,?,?)",(x["id"],obj["ordinal"],event,s.enc(x),digest));return {**obj,"digest":digest}
def modify(db,x,expected,restoring=None,expected_event=None):
    c=dbopen(db,True)
    try:
        ident=x["id"];prior,old=history(c,ident)
        if (old["rev"] if old else None)!=expected or (prior[-1]["digest"] if prior else None)!=expected_event:raise ValueError("note or history head revision mismatch")
        if old and not prior:prior=[append(c,old,"import",[])]
        if restoring is not None:
            if old is None or type(restoring)is not int or not 1<=restoring<=len(prior):raise ValueError("unknown revision")
            x=prior[restoring-1]["entry"]
        if old==x:
            c.commit();return {"state":"unchanged","entry":x,"history":len(prior),"revision_event":prior[-1]["digest"] if prior else None}
        c.execute("INSERT OR REPLACE INTO entries VALUES(?,?,?,?,?)",(ident,x["title"],x["note"],s.enc(x["tags"]),x["rev"]))
        event=append(c,x,"restore" if restoring else "edit" if old else "create",prior);c.commit()
        return {"state":event["event"],"entry":x,"revision_event":event["digest"],"ordinal":event["ordinal"]}
    except BaseException:c.rollback();raise
    finally:c.close()
def inspect(db,ident,compare=None):
    c=dbopen(db)
    try:
        h,x=history(c,ident)
        if x is None:raise ValueError("unknown note")
        if compare is None:return {"current":x,"history":h,"legacy_untracked":not h}
        a,b=compare
        if min(a,b)<1 or max(a,b)>len(h):raise ValueError("unknown revision")
        aa,bb=h[a-1]["entry"],h[b-1]["entry"]
        return {"from":aa["rev"],"to":bb["rev"],"title_before":aa["title"],"title_after":bb["title"],"tags_before":aa["tags"],"tags_after":bb["tags"],"note_diff":list(difflib.unified_diff(aa["note"].splitlines(),bb["note"].splitlines(),lineterm=""))}
    finally:c.close()
def export(db,ids,path):
    if not 1<=len(ids)<=100 or len(set(ids))!=len(ids):raise ValueError("select distinct note IDs")
    c=dbopen(db)
    try:
        notes=[]
        for ident in ids:
            h,x=history(c,ident)
            if x is None:raise ValueError("unknown note")
            notes.append(x)
        body=canonical({"schema":"shelfthread.selected-notes.v2","credit":CREDIT,"entries":notes})
    finally:c.close()
    if path.suffix.lower()!=".json" or path.exists() or path.is_symlink() or not path.parent.is_dir():raise ValueError("fresh JSON destination required")
    with tempfile.TemporaryDirectory(dir=path.parent) as td:
        f=Path(td)/"data";f.write_bytes(body);f.chmod(0o600);os.link(f,path)
    return {"export_sha256":s.digest(body),"entries":len(notes)}
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("save");a.add_argument("db",type=Path);a.add_argument("id");a.add_argument("title");a.add_argument("--note-file",type=Path,required=True);a.add_argument("--tag",action="append",default=[]);a.add_argument("--expected");a.add_argument("--expected-event")
    a=sub.add_parser("history");a.add_argument("db",type=Path);a.add_argument("id")
    a=sub.add_parser("diff");a.add_argument("db",type=Path);a.add_argument("id");a.add_argument("from_revision",type=int);a.add_argument("to_revision",type=int)
    a=sub.add_parser("restore");a.add_argument("db",type=Path);a.add_argument("id");a.add_argument("revision",type=int);a.add_argument("--expected",required=True);a.add_argument("--expected-event",required=True)
    a=sub.add_parser("export");a.add_argument("db",type=Path);a.add_argument("output",type=Path);a.add_argument("ids",nargs="+")
    args=p.parse_args()
    try:
        if args.cmd=="save":
            if not args.note_file.is_file() or args.note_file.is_symlink():raise ValueError("saved note file required")
            with args.note_file.open("rb") as f:raw=f.read(48001)
            if len(raw)>48000:raise ValueError("note file too large")
            r=modify(args.db,s.entry(args.id,args.title,raw.decode(),args.tag),args.expected,expected_event=args.expected_event)
        elif args.cmd=="restore":r=modify(args.db,{"id":args.id},args.expected,args.revision,args.expected_event)
        elif args.cmd=="export":r=export(args.db,args.ids,args.output)
        else:r=inspect(args.db,args.id,(args.from_revision,args.to_revision) if args.cmd=="diff" else None)
        print(s.enc(r),end="");return 0
    except (ValueError,TypeError,KeyError,OSError,sqlite3.Error,RecursionError) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
