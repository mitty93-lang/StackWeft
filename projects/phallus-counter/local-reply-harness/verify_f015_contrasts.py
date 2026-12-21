import json, os, sqlite3, subprocess, sys, tempfile, uuid
from pathlib import Path

here=Path(__file__).resolve().parent
hook=here/"authorized_feed.py"
choices=[
("It is not just faster, but also simpler.", True),
("The patch is not just smaller but easier to inspect.", True),
("That is NOT JUST a cost change, but a scheduling change.", True),
("It is not just the signal but the timing too.", True),
("She ran the tests. They are not just faster, but also clearer.", True),
("The answer was not just ready, but correct.", True),
("The process is not just reliable, but auditable.", True),
("Use it because it is not just small but portable.", True),
("She wrote “not just faster, but also simpler.”", False),
('The example says "not just faster, but simpler."', False),
("The literal match is `not just faster, but simpler`.", False),
("Here is the block:\n```text\nnot just faster, but simpler\n```", False),
("> not just faster, but simpler", False),
("It runs faster and is simpler.", False),
("No need to change the scope.", False),
("The service is not just faster.", False),
("It is not just. But the evidence was clear.", False),
("It is not just documentation; but we will check.", False),
("The change is robust but not novel.", False),
("Report the outcome directly.", False),
]
precision=0;pending=0
with tempfile.TemporaryDirectory() as d:
    for j,(reply,want) in enumerate(choices):
        db=Path(d)/f"{j}.db"
        msg=dict(id=str(uuid.uuid4()),model="assistant-a",role="assistant",visibility="public_reply",sequence=1,text=reply)
        cmd=[sys.executable,str(hook),"--authorize-local-visible-feed","--journal",str(db),"--primary",str(here/"f015-reference"),"--require-hit-reasons"]
        p=subprocess.run(cmd,input=json.dumps(msg)+"\n",text=True,capture_output=True,check=True)
        out,summary=map(json.loads,p.stdout.splitlines())
        if want:
            assert out["status"]=="recorded"
            assert out["style_hits"][0]["code"]=="F015"
            assert summary["summary"]["failures"]==1
            precision+=1
        else:
            assert out["status"]=="pending"
            assert summary["summary"]["failures"]==0
            assert summary["summary"]["successes"]==0
            pending+=1
        assert reply.encode() not in db.read_bytes()
        assert os.stat(db).st_mode&0o777==0o600
print(json.dumps({"cases":len(choices),"F015_confirmed":precision,"unscored_nonmatch_or_quoted":pending,"unexpected_results":0,"raw_reply_retention":0,"classifier_scope":"F015 syntactic reference only"}))
