"""Connect an explicitly authorized in-process host to local visible-reply counters."""
import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

from f_scoreboard import CODE, Scoreboard
from phallus_counter import unique_fields, summarize

TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:/@+\-]{0,127}")
KEY_REF = "https://github.com/mitty93-lang/StackWeft/blob/bb288e70f8adca0cc2539358525842c90f46b462/README.md"
HOST = {"id", "model", "sequence", "role", "visibility"}


class VisibleReplyHook:
    """One ordered host stream. No event text, persistence, or network client."""
    def __init__(self, *, local_authorized=False, classifier=None, fallback=None):
        if local_authorized is not True or any(fn is not None and not callable(fn) for fn in (classifier,fallback)):
            raise ValueError("explicit local host authorization required")
        self._classifier = classifier
        self._fallback = fallback
        self.last_route = None
        self._seen = {}
        self._next = 1
        self._board = Scoreboard()

    def _metadata(self, event):
        if (type(event) is not dict or set(event) != HOST or event["role"] != "assistant"
                or event["visibility"] != "public_reply"):
            raise ValueError("only explicitly visible assistant replies are accepted")
        ident, model, seq = event["id"],event["model"],event["sequence"]
        if (any(type(x) is not str or not TOKEN.fullmatch(x) for x in (ident,model))
                or type(seq) is not int or not 1<=seq<=1_000_000_000):
            raise ValueError("invalid opaque reply metadata")
        previous=self._seen.get(ident)
        if previous is not None:
            if previous[:2] != (model,seq):
                raise ValueError("conflicting duplicate metadata")
        elif seq != self._next:
            raise ValueError("reply sequence out of order or incomplete")
        return ident,model,seq,previous

    def labeled_reply(self, event, codes):
        ident,model,seq,previous=self._metadata(event)
        if (type(codes) is not list or len(codes)>136
                or any(type(c) is not str or not CODE.fullmatch(c) for c in codes)):
            raise ValueError("invalid F-code occurrence array")
        normalized=tuple(sorted(codes))
        row=(model,seq,normalized)
        if previous is not None:
            if row!=previous:raise ValueError("conflicting duplicate labels")
            return False
        self._board.add({"event_id":ident,"f_codes":list(normalized)})
        self._seen[ident]=row
        self._next+=1
        return True

    def visible_reply(self, event, text):
        """Host calls this once after a visible reply has completed."""
        ident,model,seq,previous=self._metadata(event)
        if self._classifier is None:
            raise ValueError("no trusted local classifier configured")
        if type(text) is not str or not 1<=len(text)<=32768:
            raise ValueError("invalid bounded visible reply")
        for route,fn in (("primary",self._classifier),("fallback",self._fallback)):
            if fn is None:continue
            try:
                codes=fn(text)
            except Exception:
                continue
            if (type(codes) is not list or len(codes)>136 or
                    any(type(c) is not str or not CODE.fullmatch(c) for c in codes)):
                continue
            self.last_route=route
            return self.labeled_reply(event,codes)
        self.last_route="pending"
        raise ValueError("both classifier paths failed; reply remains pending")

    def totals(self):
        counters=summarize(json.dumps({"id":ident,"model":model,"outcome":"failure" if codes else "success"})
                           for ident,(model,seq,codes) in self._seen.items())
        return {"ordinary":counters,"forbidden":self._board.totals()}


class LocalReplyJournal:
    """One explicitly authorized host stream and database; raw replies never stored."""
    def __init__(self,path,*,local_authorized=False,classifier=None,fallback=None):
        if local_authorized is not True:raise ValueError("explicit local host authorization required")
        if any(fn is not None and not callable(fn) for fn in (classifier,fallback)):
            raise ValueError("classifier callbacks must be local trusted callables")
        self.path=Path(path)
        if self.path.is_symlink():raise ValueError("journal path must not be a symlink")
        self.classifier=classifier
        self.fallback=fallback
        with self._connect() as con:
            con.executescript("""
            CREATE TABLE IF NOT EXISTS scored(seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE,
                model TEXT NOT NULL, labels TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS pending(seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, model TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audit(n INTEGER PRIMARY KEY, seq INTEGER NOT NULL, status TEXT NOT NULL);
            """)

    def _connect(self):
        return sqlite3.connect(self.path,timeout=5)

    @staticmethod
    def _event(seq,ident,model):
        return {"id":ident,"model":model,"sequence":seq,"role":"assistant","visibility":"public_reply"}

    def _restore(self,con):
        hook=VisibleReplyHook(local_authorized=True,classifier=self.classifier,fallback=self.fallback)
        for seq,ident,model,stored in con.execute("SELECT seq,id,model,labels FROM scored ORDER BY seq"):
            hook.labeled_reply(self._event(seq,ident,model),json.loads(stored))
        return hook

    def record(self,event,*,codes=None,text=None):
        if (codes is None)==(text is None):
            raise ValueError("provide classified labels or an ephemeral visible reply, not both")
        with self._connect() as con:
            con.execute("BEGIN IMMEDIATE")
            hook=self._restore(con)
            ident,model,seq,previous=hook._metadata(event)
            if previous is not None:
                # Trusted host owns IDs; raw-text retries are not reclassified.
                if codes is not None:hook.labeled_reply(event,codes)
                return {"status":"duplicate","sequence":seq}
            waiting=con.execute("SELECT id,model FROM pending WHERE seq=?",(seq,)).fetchone()
            if waiting and waiting!=(ident,model):raise ValueError("pending reply identity differs")
            if text is not None:
                try:
                    hook.visible_reply(event,text)
                except ValueError:
                    if hook.last_route!="pending":raise
                    if not waiting:
                        con.execute("INSERT INTO pending VALUES(?,?,?)",(seq,ident,model))
                        con.execute("INSERT INTO audit(seq,status) VALUES(?,?)",(seq,"pending"))
                    return {"status":"pending","sequence":seq}
                route=hook.last_route
            else:
                hook.labeled_reply(event,codes)
                route="classified"
            con.execute("INSERT INTO scored VALUES(?,?,?,?)",(seq,ident,model,json.dumps(hook._seen[ident][2])))
            con.execute("DELETE FROM pending WHERE seq=?",(seq,))
            con.execute("INSERT INTO audit(seq,status) VALUES(?,?)",(seq,route))
            return {"status":"recorded","sequence":seq,"route":route}

    def snapshot(self):
        with self._connect() as con:
            con.execute("BEGIN")
            return {"counts":self._restore(con).totals(),
                    "pending_sequences":[r[0] for r in con.execute("SELECT seq FROM pending ORDER BY seq")],
                    "audit":[dict(sequence=seq,status=status) for seq,status in con.execute("SELECT seq,status FROM audit ORDER BY n")]}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events",help="classified JSONL or - for stdin")
    parser.add_argument("--allow-local-visible-replies",action="store_true")
    parser.add_argument("--journal",type=Path,help="optional private SQLite path; each valid event commits independently")
    args=parser.parse_args(argv)
    if not args.allow_local_visible_replies:
        parser.exit(2,"Explicit local authorization required\n")
    hook=VisibleReplyHook(local_authorized=True)
    try:
        journal=LocalReplyJournal(args.journal,local_authorized=True) if args.journal else None
        source=sys.stdin.buffer if args.events=="-" else Path(args.events).open("rb")
        try:
            for number,raw in enumerate(iter(lambda:source.readline(4097),b""),1):
                if len(raw)>4096 or number>100000:raise ValueError("local input limit")
                if not raw.strip():continue
                item=json.loads(raw.decode("utf-8"),object_pairs_hook=unique_fields)
                if type(item) is not dict or set(item)!=HOST|{"f_codes"}:raise ValueError("invalid host reply schema")
                event={k:v for k,v in item.items() if k!="f_codes"}
                if journal:
                    journal.record(event,codes=item["f_codes"])
                else:
                    hook.labeled_reply(event,item["f_codes"])
        finally:
            if args.events!="-":source.close()
    except (OSError,ValueError,RecursionError,sqlite3.Error):
        parser.exit(2,"Invalid local reply stream; no summary emitted\n")
    print(json.dumps(journal.snapshot() if journal else hook.totals(),sort_keys=True))
    return 0

if __name__=="__main__":raise SystemExit(main())
