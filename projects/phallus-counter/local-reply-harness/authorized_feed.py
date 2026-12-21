"""Private local host reference: bounded classifier subprocess and incremental journal."""
import argparse
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import sqlite3
import stat
import subprocess
import sys
import time
import uuid
from f_scoreboard import CODE
from phallus_counter import unique_fields

ALIASES={"assistant-a","assistant-b","assistant-c","unknown"}
FIELDS={"id","model","sequence","role","visibility","text"}
MAX_ATTEMPTS=3
TITLES=json.loads(Path(__file__).with_name("OFFICIAL-F-TITLES.json").read_text(encoding="utf-8"))
REASONS={"unrequested_framing":"The classifier marked an unrequested framing choice.",
         "wording_mismatch":"The classifier marked wording inconsistent with the selected delivery preference.",
         "order_mismatch":"The classifier marked a mismatch in response order or timing.",
         "scope_mismatch":"The classifier marked an expansion, omission or deviation from the requested scope.",
         "repetition":"The classifier marked avoidable repetition.",
         "other_style":"The classifier marked a stylistic occurrence covered by the named rubric entry."}

def hits(raw,require_reasons=False):
    if type(raw) is not list or len(raw)>136:
        raise ValueError("invalid occurrence array")
    normalized=[]
    for value in raw:
        if type(value) is dict and set(value)=={"code","reason"}:
            code,reason=value["code"],value["reason"]
        elif type(value) is str and not require_reasons:
            code,reason=value,"other_style"
        else:raise ValueError("reason token required for each occurrence")
        if type(code) is not str or not CODE.fullmatch(code) or code not in TITLES or type(reason) is not str or reason not in REASONS:
            raise ValueError("invalid occurrence or reason token")
        normalized.append({"code":code,"reason":reason})
    return normalized

def describe(rows):
    return [{"code":row["code"],"title":TITLES[row["code"]],"description":REASONS[row["reason"]]} for row in rows]



def validate(event):
    if (type(event) is not dict or set(event)!=FIELDS or event["role"]!="assistant"
            or event["visibility"]!="public_reply" or not isinstance(event["model"],str)
            or event["model"] not in ALIASES or type(event["sequence"]) is not int
            or not 1<=event["sequence"]<=1_000_000_000):
        raise ValueError("untrusted or malformed visible reply envelope")
    ident,text=event["id"],event["text"]
    if not isinstance(ident,str) or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",ident):
        raise ValueError("require opaque lowercase UUIDv4")
    if not isinstance(text,str) or not 1<=len(text.encode("utf-8"))<=16384:
        raise ValueError("invalid bounded visible reply")
    return hashlib.sha256(ident.encode()).hexdigest(),event["model"],event["sequence"],text


class LocalExecutable:
    def __init__(self,path,timeout):
        self.path=Path(path)
        if not self.path.is_absolute() or self.path.is_symlink() or not self.path.is_file() or not os.access(self.path,os.X_OK):
            raise ValueError("classifier needs an explicitly named absolute local executable")
        if not 0.05<=timeout<=5:raise ValueError("classifier timeout must be 0.05–5 seconds")
        self.timeout=timeout

    def __call__(self,text):
        body=json.dumps({"visible_reply":text},ensure_ascii=False).encode()+b"\n"
        start=time.monotonic();output=bytearray();position=0
        proc=subprocess.Popen([str(self.path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"},start_new_session=True)
        try:
            with selectors.DefaultSelector() as selector:
                for stream,mode in ((proc.stdin,selectors.EVENT_WRITE),(proc.stdout,selectors.EVENT_READ)):
                    os.set_blocking(stream.fileno(),False);selector.register(stream,mode)
                while selector.get_map():
                    remaining=self.timeout-(time.monotonic()-start)
                    if remaining<=0:raise TimeoutError("classifier deadline")
                    for key,mode in selector.select(remaining):
                        stream=key.fileobj
                        if mode==selectors.EVENT_WRITE:
                            try:position+=os.write(stream.fileno(),body[position:])
                            except BrokenPipeError:position=len(body)
                            if position==len(body):selector.unregister(stream);stream.close()
                        else:
                            block=os.read(stream.fileno(),2049-len(output))
                            if not block:selector.unregister(stream);stream.close()
                            else:
                                output.extend(block)
                                if len(output)>2048:raise ValueError("classifier output limit")
            if proc.wait(timeout=max(.001,self.timeout-(time.monotonic()-start))):
                raise ValueError("classifier failed")
            labels=json.loads(output.decode("utf-8"))
            hits(labels)
            return labels

        finally:
            if proc.poll() is None:
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                proc.wait()
            for stream in (proc.stdin,proc.stdout):
                if stream and not stream.closed:stream.close()


class Feed:
    def __init__(self,path,primary,fallback=None,*,authorized=False,lease=15,require_reasons=False):
        if authorized is not True or not callable(primary) or (fallback is not None and not callable(fallback)):
            raise ValueError("explicit local host and classifier authorization required")
        self.path=Path(path);self.primary=primary;self.fallback=fallback;self.lease=lease;self.require_reasons=require_reasons
        parent=self.path.absolute().parent
        if self.path.is_symlink() or parent.resolve()!=parent or parent.stat().st_uid!=os.getuid() or parent.stat().st_mode&0o077:
            raise ValueError("journal requires a private owner-controlled nonsymlink directory")
        try:
            fd=os.open(self.path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        except FileExistsError:
            existing=self.path.lstat()
            if (not stat.S_ISREG(existing.st_mode) or existing.st_uid!=os.getuid() or existing.st_mode&0o077
                    or existing.st_nlink!=1):
                raise ValueError("existing journal is not a private regular owner file")
        else:os.close(fd)
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS state(one INTEGER PRIMARY KEY CHECK(one=1), next INTEGER,
                  fails INTEGER,succ INTEGER,dp INTEGER,ms INTEGER,previous INTEGER,route_failures INTEGER)""")
            db.execute("INSERT OR IGNORE INTO state VALUES(1,1,0,0,0,0,0,0)")
            db.execute("CREATE TABLE IF NOT EXISTS event(seq INTEGER PRIMARY KEY, opaque TEXT UNIQUE, alias TEXT, status TEXT, attempts INTEGER, lease REAL, token TEXT, hits TEXT, route TEXT)")

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path,timeout=3)) as con:
            with con:
                con.execute("BEGIN IMMEDIATE")
                yield con

    def record(self,event):
        opaque,alias,seq,text=validate(event)
        token=uuid.uuid4().hex
        with self.transaction() as db:
            next_seq,=db.execute("SELECT next FROM state WHERE one=1").fetchone()
            row=db.execute("SELECT opaque,alias,status,attempts,lease FROM event WHERE seq=?",(seq,)).fetchone()
            if row and row[:2]!=(opaque,alias):raise ValueError("conflicting opaque sequence binding")
            if seq<next_seq:
                if row and row[2]=="scored":return {"status":"duplicate","sequence":seq}
                raise ValueError("unexpected prior sequence")
            if seq>next_seq:return {"status":"backpressure","sequence":seq}
            if row and row[3]>=MAX_ATTEMPTS:return {"status":"pending_exhausted","sequence":seq}
            if row and row[4]>time.time():return {"status":"busy","sequence":seq}
            db.execute("INSERT INTO event VALUES(?,?,?,'pending',1,?,?,NULL,NULL) ON CONFLICT(seq) DO UPDATE SET "
                       "attempts=attempts+1,lease=excluded.lease,token=excluded.token",
                       (seq,opaque,alias,time.time()+self.lease,token))
        failures=0;labels=None;route=None
        for name,runner in (("primary",self.primary),("fallback",self.fallback)):
            if runner is None:continue
            try:
                attempt=runner(text)
                labels=hits(attempt,self.require_reasons);route=name;break
            except Exception:
                failures+=1
        with self.transaction() as db:
            current=db.execute("SELECT token FROM event WHERE seq=? AND status='pending'",(seq,)).fetchone()
            if current is None or current[0]!=token:return {"status":"superseded","sequence":seq}
            if labels is None:
                db.execute("UPDATE event SET lease=0, token=NULL WHERE seq=?",(seq,))
                db.execute("UPDATE state SET route_failures=route_failures+? WHERE one=1",(failures,))
                return {"status":"pending","sequence":seq}
            flagged=int(bool(labels))
            db.execute("UPDATE event SET status='scored',lease=0,token=NULL,hits=?,route=? WHERE seq=?",(json.dumps(labels,separators=(',',':')),route,seq))
            db.execute("UPDATE state SET next=next+1,fails=fails+?,succ=succ+?,dp=dp+?,ms=ms+previous*?,previous=?,"
                       "route_failures=route_failures+? WHERE one=1",
                       (flagged,1-flagged,len(labels),flagged,flagged,failures))
            return {"status":"recorded","sequence":seq,"route":route,"style_hits":describe(labels)}

    def snapshot(self):
        with self.transaction() as db:
            _,f,s,dp,ms,_,failed=db.execute("SELECT next,fails,succ,dp,ms,previous,route_failures FROM state").fetchone()
            pending=db.execute("SELECT seq,attempts FROM event WHERE status='pending'").fetchall()
            routes=dict(db.execute("SELECT route,count(*) FROM event WHERE status='scored' GROUP BY route"))
        return {"failures":f,"successes":s,"donkey_punch":dp,"mushroom_stamp":ms,"classifier_route_failures":failed,"scored_by_route":routes,
                "pending":[{"sequence":i,"attempts":n,"exhausted":n>=MAX_ATTEMPTS} for i,n in pending]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorize-local-visible-feed",action="store_true")
    parser.add_argument("--journal",type=Path,required=True)
    parser.add_argument("--primary",required=True);parser.add_argument("--fallback")
    parser.add_argument("--timeout",type=float,default=1.0)
    parser.add_argument("--require-hit-reasons",action="store_true")
    args=parser.parse_args()
    try:
        if not args.authorize_local_visible_feed:raise ValueError("authorization required")
        import math
        if not math.isfinite(args.timeout):raise ValueError("invalid timeout")
        os.umask(0o077)
        feed=Feed(args.journal,LocalExecutable(args.primary,args.timeout),
                  LocalExecutable(args.fallback,args.timeout) if args.fallback else None,authorized=True,
                  require_reasons=args.require_hit_reasons)
        for raw in iter(lambda:sys.stdin.buffer.readline(100001),b""):
            if len(raw)>100000:raise ValueError("event exceeds input bound")
            if not raw.strip():continue
            item=json.loads(raw.decode("utf-8"),object_pairs_hook=unique_fields)
            print(json.dumps(feed.record(item),sort_keys=True),flush=True)
        print(json.dumps({"summary":feed.snapshot()},sort_keys=True))
    except (ValueError,OSError,sqlite3.Error,RecursionError):
        parser.exit(2,"Invalid local feed, classifier setup, or journal operation\n")

if __name__=="__main__":main()
