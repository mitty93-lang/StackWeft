"""Prepare a fresh offline workbook using the exact included native demo artifacts."""
import argparse,json,sys
from pathlib import Path
import delivery as d
import localbatch as lb
from demo_workflow import cmd
D=Path(__file__).resolve().parent/'parent'/'demo'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
 try:
  a.root.mkdir();datasets=a.root/'datasets';datasets.mkdir();db=a.root/'workspace.sqlite';cmd(db,'init')
  pins=lb.decode((D/'pins.json').read_bytes());inputs=[]
  for name,files in [('sparseloom',[D/'sparseloom-batch.json']),('weightvault',sorted(D.glob('weightvault-batch-*.json')))]:
   cmd(db,'register',name,'published',D/'models'/(name+'-published'),'--pin',pins[name+'-published']);cmd(db,'promote',name,'published')
   entries=[]
   for f in files:
    b=f.read_bytes();(datasets/f.name).write_bytes(b);entries.append({'name':f.name,'format':'native-json','sha256':lb.digest(b)})
   inputs.append({'model':name,'version':'published','model_pin':pins[name+'-published'],'files':entries})
  raw=lb.enc({'schema':'stackweft.bulk-files.v1','batch':'delivery-demo','inputs':inputs});(a.root/'manifest.json').write_bytes(raw)
  print(json.dumps({'workspace':str(db),'datasets':str(datasets),'manifest':str(a.root/'manifest.json'),'manifest_sha256':lb.digest(raw)},sort_keys=True))
 except (ValueError,OSError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
