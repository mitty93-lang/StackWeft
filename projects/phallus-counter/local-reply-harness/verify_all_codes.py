"""Run every valid F-code through the automatic local feed using an injected, synthetic classifier."""
import json, os, subprocess, sys, tempfile, uuid
from pathlib import Path

root = Path(__file__).resolve().parent
key = json.loads((root / "OFFICIAL-F-TITLES.json").read_text())
expected = [f"F{i:03d}" for i in range(1, 137)]
assert set(key) == set(expected)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    judge=p/"synthetic-evaluator"
    judge.write_text("#!/usr/bin/python3\nimport json,sys\ns=json.load(sys.stdin)['visible_reply']\nprint(json.dumps([{'code':s,'reason':'other_style'}]))\n")
    judge.chmod(0o700)
    rows=[dict(id=str(uuid.uuid4()),sequence=i+1,model="assistant-a",role="assistant",
               visibility="public_reply",text=code) for i,code in enumerate(expected)]
    args=[sys.executable,str(root/"authorized_feed.py"),"--authorize-local-visible-feed",
          "--journal",str(p/"review.db"),"--primary",str(judge),"--require-hit-reasons"]
    def go(body):
        done=subprocess.run(args,input="".join(json.dumps(x)+"\n" for x in body),
                            text=True,capture_output=True,check=True)
        return [json.loads(x) for x in done.stdout.splitlines()]
    out=go(rows)
    for code,item in zip(expected,out[:-1],strict=True):
        hit,=item["style_hits"]
        assert item["status"]=="recorded" and hit["code"]==code and hit["title"]==key[code] and hit["description"]
    total=out[-1]["summary"]
    assert (total["failures"],total["donkey_punch"],total["mushroom_stamp"],total["successes"]) == (136,136,135,0)
    replay=go(rows)
    assert all(x["status"]=="duplicate" for x in replay[:-1]) and replay[-1]==out[-1]
    unknown=dict(rows[0],id=str(uuid.uuid4()),sequence=137,text="F137")
    bad=go([unknown])
    assert bad[0]["status"]=="pending" and bad[-1]["summary"]["failures"]==136
    assert os.stat(p/"review.db").st_mode&0o777==0o600
print(json.dumps({"F_codes":136,"failures":136,"donkey_punches":136,"mushroom_stamps":135,
 "unchanged_after_replay":136,"out_of_range_held":1,"scope":"protocol only with synthetic classifier"}))
