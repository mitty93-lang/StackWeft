"""Fictional localization project and one licensed frozen translation-memory label."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent;p=argparse.ArgumentParser(description=__doc__);p.add_argument("new_folder",type=Path);a=p.parse_args();out=a.new_folder.resolve();out.mkdir();db=out/"review.sqlite";count=0
def call(action,args=None):
    global count
    cmd=[sys.executable,"-B",str(root/"studio.py"),str(db),action]
    if args is not None:
        count+=1;f=out/f"action-{count:02}.json";f.write_text(json.dumps(args),encoding="utf-8");cmd.append(str(f))
    return json.loads(subprocess.check_output(cmd))
call("init");call("create",{"project":"BOOK"})
for rev,name in enumerate(("example.json","revised.json"),1):
    f=root/name;call("ingest",{"project":"BOOK","source":str(f),"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"expected_revision":rev-1})
    data=call("show",{"project":"BOOK","revision":rev})
    for seq,row in enumerate(data["suggestions"]):
        key=row["key"];source=row["source"]
        if key=="menu-application-settings.label":mode="candidate";choice=0;translation=row["suggestions"][0]["translation"]
        elif key=="fictional-manual":mode="manual";choice=None;translation="Notizbuch öffnen" if rev==1 else "Notizbuch schließen"
        else:mode="skip";choice=None;translation=None
        call("choose",dict(project="BOOK",revision=rev,key=key,source=source,mode=mode,choice=choice,translation=translation,expected_sequence=seq))
    data=call("show",{"project":"BOOK","revision":rev});z=out/f"review-{rev}.zip";args={"project":"BOOK","revision":rev,"expected_receipt_sha256":data["receipt_sha256"]}
    print(call("export",dict(args,output=str(z))));print(call("verify",dict(args,archive=str(z))))
