"""End-to-end offline LocalBatch deployment quickstart on the bundled public fixtures."""
import argparse,csv,io,os,subprocess,sys,zipfile,json
from pathlib import Path
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
def entry(name,*args):
    p=subprocess.run([sys.executable,"-B",str(H/name),*map(str,args)],capture_output=True,timeout=60)
    if p.returncode:raise ValueError(p.stderr.decode("utf-8","replace"))
    return p.stdout
def demo(root):
    root.mkdir();dataset=root/"datasets";dataset.mkdir()
    d=H/"demo";db=root/"workspace.sqlite";pins=lb.decode((d/"pins.json").read_bytes())
    fs={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
    cmd(db,"init");inputs=[]
    for m,files in fs.items():
        for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/(m+"-"+v),"--pin",pins[m+"-"+v])
        cmd(db,"promote",m,"published");entries=[]
        for f in files:
            n=dataset/f.name
            n.write_bytes(f.read_bytes());entries.append({"name":n.name,"format":"native-json","sha256":lb.digest(n.read_bytes())})
        inputs.append({"model":m,"version":"published","model_pin":pins[m+"-published"],"files":entries})
    manifest=root/"dataset-manifest.json";manifest.write_bytes(lb.enc({"schema":"stackweft.bulk-files.v1","batch":"quickstart","inputs":inputs}));pin=lb.digest(manifest.read_bytes())
    result=root/"native-results.json";raw=entry("bulk_files.py",db,dataset,manifest,"--pin",pin);result.write_bytes(raw);r=lb.decode(raw)
    for m in r["native_result"]["models"]:
        n=m["model"];field="predictions" if n=="sparseloom" else "rows";expected=[]
        for f in fs[n]:expected.extend(native(n,d/"models"/(n+"-published"),f,root)[field])
        if m["result"][field]!=expected:raise ValueError("independent native reference mismatch")
    archive=root/"results.zip";export=lb.decode(entry("bulk_result_bundle.py",result,archive,"--pin",lb.digest(raw)))
    for m in fs:cmd(db,"promote",m,"comparison")
    backup=root/"backup.sqlite";br=lb.decode(entry("workspace_backup.py","backup",db,backup))
    restored=root/"restored.sqlite";entry("workspace_backup.py","restore",backup,restored,"--pin",br["sha256"])
    replay=entry("bulk_files.py",restored,dataset,manifest,"--pin",pin)
    if replay!=raw:raise ValueError("restored replay differs")
    if cmd(restored,"inventory")!=cmd(db,"inventory"):raise ValueError("restored registry differs")
    receipt={"schema":"stackweft.deployment-quickstart.v1","attribution":lb.CREDIT,"rows":r["native_result"]["rows"],"source_datasets":len(r["datasets"]),"model_versions":4,"manifest_sha256":pin,"native_result_sha256":lb.digest(raw),"result_bundle_sha256":export["bundle_sha256"],"backup_sha256":br["sha256"],"restored_replay_exact":True,"reference_native_exact":True}
    (root/"receipt.json").write_bytes(lb.enc(receipt))
    return receipt
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("new_workspace_directory",type=Path);a=p.parse_args()
    try:sys.stdout.buffer.write(lb.enc(demo(a.new_workspace_directory)))
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":main()
