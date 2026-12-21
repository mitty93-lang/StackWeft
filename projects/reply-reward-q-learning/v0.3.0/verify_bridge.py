"""Run the checked integration against an actual published Local Reply Harness checkout."""
import hashlib, json, os, subprocess, sys, tempfile, uuid
from pathlib import Path
root=Path(__file__).resolve().parent
harness=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    judge=d/"judge"
    judge.write_text("#!/usr/bin/python3\nimport json,sys\ns=json.load(sys.stdin)['visible_reply']\nif s == 'awaiting evaluation':sys.exit(3)\nprint(json.dumps([{'code':'F015','reason':'unrequested_framing'}] if 'not just' in s else []))\n")
    judge.chmod(0o700)
    journal=d/"journal.sqlite";policy=d/"policy.sqlite";html=d/"scorecard.html"
    script=[sys.executable,str(harness/"authorized_feed.py"),"--journal",str(journal),
            "--authorize-local-visible-feed","--primary",str(judge),"--require-hit-reasons"]
    bridge=[sys.executable,str(root/"feedback_bridge.py"),"--journal",str(journal),"--policy",str(policy),"--scorecard",str(html)]
    pick=[sys.executable,str(root/"reward_policy.py"),"--db",str(policy)]
    def go(cmd,rows=(),ok=True):
        p=subprocess.run(cmd,input="".join(json.dumps(x)+"\n" for x in rows),text=True,capture_output=True)
        if not ok:
            assert p.returncode==2
            return
        assert p.returncode==0,p.stderr
        return [json.loads(s) for s in p.stdout.splitlines()]
    def event(n,text):
        return dict(id=str(uuid.uuid4()),sequence=n,model="assistant-a",role="assistant",visibility="public_reply",text=text)
    def plan(e,action,consent=False):
        return dict(reply_id=e["id"],sequence=e["sequence"],state="learning",action=action,confirm_success=consent)
    start=go([*pick,"choose","learning"])[0]["action"]
    first=event(1,"It is not just faster, but easier.")
    go(script,[first])
    assert go(bridge,[plan(first,start,True)])[0]["status"]=="failure"
    after=go([*pick,"choose","learning"])[0]["action"]
    assert (start,after)==("direct","example")
    second=event(2,"For example, twenty percent is one fifth.")
    go(script,[second])
    assert go(bridge,[plan(second,after)])[0]["status"]=="awaiting_success_confirmation"
    third=event(3,"awaiting evaluation")
    go(script,[third])
    h=hashlib.sha256(journal.read_bytes()).hexdigest()
    assert [x["status"] for x in go(bridge,[plan(second,after,True),plan(second,after,True),plan(third,after,True)])]==["success","duplicate","awaiting_score"]
    assert hashlib.sha256(journal.read_bytes()).hexdigest()==h
    go(bridge,[dict(plan(second,after,True),reply_id=str(uuid.uuid4()))],ok=False)
    final=go([*pick,"score"])[0]
    assert (final["cookies"],final["peni_eaten"])==(1,1)
    assert "example ← next choice" in html.read_text()
    for thing in (first,second,third):
        assert all(thing["text"].encode() not in f.read_bytes() for f in (journal,policy,html))
    print(json.dumps({"path":"native local journal to Q updates and HTML scorecard","first":start,"after_penalty":after,
                      "cookies":1,"peni":1,"replay":0,"pending_reward":0,"journal_unchanged":True}))
