"""Turn verified local Phallus journal outcomes into idempotent Q-learning feedback."""
import argparse, contextlib, hashlib, json, os, re, sqlite3, stat, uuid
from pathlib import Path
from reward_policy import Policy, STATES, ACTIONS, unique_fields, write_scorecard

FIELDS = {"reply_id","sequence","state","action","confirm_success"}

def lock_private(path):
    p=path.absolute()
    parent=p.parent
    if parent.resolve()!=parent or parent.stat().st_uid!=os.getuid() or parent.stat().st_mode&0o077:
        raise ValueError("choose a private owner-controlled directory")
    if p.exists() or p.is_symlink():
        s=p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1 or s.st_mode&0o077:
            raise ValueError("choose a private regular owner file")
    return p

def plan(row):
    if type(row) is not dict or set(row)!=FIELDS:
        raise ValueError("invalid strategy receipt")
    raw=row["reply_id"]
    if not isinstance(raw,str) or not re.fullmatch(r"[0-9a-f-]{36}",raw):
        raise ValueError("invalid opaque reply ID")
    token=uuid.UUID(raw)
    if token.version!=4 or str(token)!=raw:
        raise ValueError("invalid opaque reply ID")
    n=row["sequence"]
    if (type(n) is not int or not 1<=n<=1_000_000_000 or row["state"] not in STATES
            or row["action"] not in ACTIONS or type(row["confirm_success"]) is not bool):
        raise ValueError("invalid strategy receipt")
    return raw,n

def feedback(source,p,record):
    raw,seq=plan(record)
    match=source.execute("SELECT opaque,status,hits FROM event WHERE seq=?",(seq,)).fetchone()
    if not match:
        return "awaiting_reply"
    digest=hashlib.sha256(raw.encode("ascii")).hexdigest()
    if digest!=match[0]:
        raise ValueError("reply ID does not match journal")
    if match[1]!="scored":
        return "awaiting_score"
    labels=json.loads(match[2])
    if type(labels) is not list or any(type(hit) is not dict or not re.fullmatch(r"F(?:00[1-9]|0[1-9][0-9]|1[0-2][0-9]|13[0-6])",hit.get("code","")) for hit in labels):
        raise ValueError("invalid journal classification")
    if not labels and not record["confirm_success"]:
        return "awaiting_success_confirmation"
    outcome="failure" if labels else "success"
    feedback_id=hashlib.sha256(("phallus-q-bridge-v1:"+raw).encode("ascii")).hexdigest()[:32]
    result=p.learn(dict(id=feedback_id,state=record["state"],action=record["action"],outcome=outcome,next_state=None,terminal=True))
    return outcome if result["updated"] else "duplicate"

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--journal",type=Path,required=True);a.add_argument("--policy",type=Path,required=True)
    a.add_argument("--scorecard",type=Path)
    args=a.parse_args()
    os.umask(0o077)
    try:
        journal,policy=map(lock_private,(args.journal,args.policy))
        if journal==policy or (policy.exists() and journal.samefile(policy)):
            raise ValueError("journal and learner must have separate database files")
        learner=Policy(policy)
        try:
            uri=journal.as_uri()+"?mode=ro"
            with contextlib.closing(sqlite3.connect(uri, uri=True,timeout=5)) as db:
                import sys
                for line in iter(lambda:sys.stdin.buffer.readline(4097),b""):
                    if len(line)>4096:
                        raise ValueError("strategy receipt is too long")
                    if line.strip():
                        row=json.loads(line,object_pairs_hook=unique_fields)
                        result=feedback(db,learner,row)
                        print(json.dumps({"sequence":row["sequence"],"status":result},sort_keys=True))
                if args.scorecard:
                    if args.scorecard.resolve()==journal or (args.scorecard.exists() and args.scorecard.samefile(journal)):
                        raise ValueError("scorecard cannot replace a journal")
                    write_scorecard(learner.scorecard(),args.scorecard,policy)
        finally:
            learner.close()
    except (ValueError,OSError,sqlite3.Error,TypeError) as e:
        a.exit(2,f"{e}\n")

if __name__=="__main__":
    main()
