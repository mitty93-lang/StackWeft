"""Exercise LocalBatch end to end on all bundled real held-out inputs."""
import argparse
from pathlib import Path
import subprocess
import sys
import localbatch as b

H=Path(__file__).resolve().parent
def cmd(db,*a):
    p=subprocess.run([sys.executable,"-B",str(H/"localbatch.py"),str(db),*map(str,a)],capture_output=True,check=False,timeout=30)
    if p.returncode:raise ValueError(p.stderr.decode("utf-8","replace"))
    return b.decode(p.stdout)
def native(adapter,pack,batch,work):
    if adapter=="weightvault":
        p=work/(batch.stem+"-native-input.json")
        p.write_bytes(b.enc(b.decode(batch.read_bytes())["rows"]))
        c=[str(H/"vendor/weightvault.py"),"predict",str(pack),str(p)]
    else:c=[str(H/"vendor/sparseloom.py"),"predict",str(pack/"weights.json"),str(batch)]
    r=subprocess.run([sys.executable,"-B",*c],check=True,capture_output=True,timeout=30)
    return b.decode(r.stdout)
def demo(work):
    work.mkdir()
    db=work/"demo.sqlite";d=H/"demo"
    pin=b.decode((d/"pins.json").read_bytes())
    cmd(db,"init")
    evidence={}
    for m,files in [
      ("sparseloom",[d/"sparseloom-batch.json"]),
      ("weightvault",sorted(d.glob("weightvault-batch-*.json")))]:
        for v in ("published","comparison"):
            pack=d/"models"/f"{m}-{v}"
            cmd(db,"register",m,v,pack,"--pin",pin[f"{m}-{v}"])
        cmd(db,"promote",m,"published")
        n=0; scores=[]
        for i,f in enumerate(files):
            job=f"{m}-live-{i}"
            a=cmd(db,"submit",job,m,f);assert a["version"]=="published"
            assert cmd(db,"status",job)["status"]=="queued"
            z=cmd(db,"run",job)
            ref=native(m,d/"models"/f"{m}-published",f,work)
            if z["result"]!=ref:raise ValueError("native inference parity mismatch")
            assert cmd(db,"result",job)==z
            n+=z["receipt"]["rows"];scores.append(z["receipt"]["result_sha256"])
        f=files[0]
        cmd(db,"submit",m+"-pinned-before-switch",m,f)
        cmd(db,"promote",m,"comparison")
        assert cmd(db,"run",m+"-pinned-before-switch")["receipt"]["version"]=="published"
        cmd(db,"submit",m+"-comparison-job",m,f);alt=cmd(db,"run",m+"-comparison-job")
        assert alt["receipt"]["version"]=="comparison" and alt["result"]==native(m,d/"models"/f"{m}-comparison",f,work)
        assert alt["result"]!=native(m,d/"models"/f"{m}-published",f,work)
        cmd(db,"rollback",m)
        cmd(db,"submit",m+"-rollback-job",m,f);rolled=cmd(db,"run",m+"-rollback-job")
        assert rolled["receipt"]["version"]=="published" and rolled["receipt"]["result_sha256"]==scores[0]
        evidence[m]={"heldout_rows":n,"batch_count":len(files),"native_parity":"exact decoded outputs",
                     "baseline_differs":True,"published_result_sha256s":scores,"restored":"published",
                     "queued_before_promotion_kept_original":True}
    report={"attribution":b.CREDIT,"evidence":evidence,"inventory":cmd(db,"inventory")}
    (work/"report.json").write_bytes(b.enc(report))
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("new_work_directory",type=Path)
    a=p.parse_args()
    try:sys.stdout.buffer.write(b.enc(demo(a.new_work_directory)));return 0
    except (OSError,ValueError,subprocess.SubprocessError,AssertionError) as e:
        print(f"demo: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
