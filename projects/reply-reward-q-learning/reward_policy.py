"""Offline, allowlisted response-strategy learner. Stores outcomes and finite labels only."""
import argparse, json, math, random, re, sqlite3, sys
from pathlib import Path
STATES = ("quick_fact", "learning", "procedure")
ACTIONS = ("direct", "example", "steps")
REWARDS = {"success": 1, "failure": -1}
ALPHA = 0.25
GAMMA = 0.5

def check_word(value, domain):
    if type(value) is not str or value not in domain:
        raise ValueError("unknown state, action or outcome")
    return value

def unique_fields(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON field")
        out[k] = v
    return out

class Policy:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=5)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS q(state TEXT, action TEXT, value REAL NOT NULL,
                                    PRIMARY KEY(state,action));
        CREATE TABLE IF NOT EXISTS seen(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        """)
    def close(self):
        self.db.close()
    def values(self, state):
        check_word(state, STATES)
        rows = dict(self.db.execute("SELECT action,value FROM q WHERE state=?", (state,)))
        return {a: rows.get(a, 0.0) for a in ACTIONS}
    def choose(self, state, allowed=ACTIONS, *, epsilon=0.0, rng=None):
        if not math.isfinite(epsilon) or not 0 <= epsilon <= 1:
            raise ValueError("invalid exploration rate")
        if not allowed or any(a not in ACTIONS for a in allowed) or len(set(allowed)) != len(allowed):
            raise ValueError("invalid allowed actions")
        q = self.values(state)
        rng = rng or random.SystemRandom()
        return rng.choice(allowed) if epsilon and rng.random() < epsilon else max(allowed, key=q.get)
    def learn(self, event):
        if type(event) is not dict or set(event) != {"id","state","action","outcome","next_state","terminal"}:
            raise ValueError("invalid feedback envelope")
        ident = event["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[0-9a-f]{32}", ident):
            raise ValueError("id must be random opaque hex")
        s, a, o, t, n = (event[k] for k in ("state","action","outcome","terminal","next_state"))
        check_word(s, STATES); check_word(a, ACTIONS); check_word(o, REWARDS)
        if type(t) is not bool or (t and n is not None) or (not t and n not in STATES):
            raise ValueError("terminal requires null next_state; continuing feedback requires a known next_state")
        payload = json.dumps(event, sort_keys=True, separators=(",", ":"))
        try:
            self.db.execute("BEGIN IMMEDIATE")
            prior = self.db.execute("SELECT payload FROM seen WHERE id=?", (ident,)).fetchone()
            if prior:
                if prior[0] != payload:
                    raise ValueError("conflicting duplicate feedback")
                self.db.commit()
                return {"updated": False}
            old = self.values(s)[a]
            target = REWARDS[o] + (0 if t else GAMMA*max(self.values(n).values()))
            new = old + ALPHA * (target - old)
            self.db.execute("INSERT OR REPLACE INTO q VALUES (?,?,?)",(s,a,new))
            self.db.execute("INSERT INTO seen VALUES (?,?)",(ident,payload))
            self.db.commit()
            return {"updated": True,"reward": REWARDS[o],"q": new}
        except BaseException:
            self.db.rollback()
            raise

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, required=True)
    sub=p.add_subparsers(dest="cmd", required=True)
    a=sub.add_parser("choose");a.add_argument("state",choices=STATES);a.add_argument("--allow",nargs="+",choices=ACTIONS,default=list(ACTIONS))
    a.add_argument("--epsilon",type=float,default=0.0)
    sub.add_parser("learn")
    args=p.parse_args(argv)
    import os
    os.umask(0o077)
    try:
        policy=Policy(args.db)
        if args.cmd=="choose":
            print(json.dumps({"action": policy.choose(args.state,args.allow,epsilon=args.epsilon),"q":policy.values(args.state)},sort_keys=True))
        else:
            for line in iter(lambda: sys.stdin.buffer.readline(4097), b""):
                if len(line)>4096:
                    raise ValueError("feedback line too long")
                if line.strip():
                    print(json.dumps(policy.learn(json.loads(line,object_pairs_hook=unique_fields)),sort_keys=True))
        policy.close()
    except (ValueError, OSError, sqlite3.Error) as e:
        p.exit(2, f"{e}\n")

if __name__ == "__main__":
    main()
