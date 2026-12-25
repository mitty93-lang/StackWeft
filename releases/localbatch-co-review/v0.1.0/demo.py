"""Prepare two fictional co-review selections through the existing recipient CLI."""
import json,sys,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PIN='9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143'
def call(script,*args):
 r=subprocess.run([sys.executable,'-B',str(script),*map(str,args)],capture_output=True,text=True,check=True)
 return json.loads(r.stdout)
def setup(packet,root):
 p=Path(packet).resolve();d=Path(root);d.mkdir()
 if hashlib.sha256(p.read_bytes()).hexdigest()!=PIN:raise ValueError("exact native demo result packet required")
 w=ROOT/'upstream/workbench.py'
 a=d/'left.json';b=d/'right.json'
 l=call(w,'prepare',p,'--pin',PIN,a,'--pick','sparseloom-batch.json:1:3:reviewed','--pick','weightvault-batch-4.json:974:976:flagged')
 r=call(w,'prepare',p,'--pin',PIN,b,'--pick','sparseloom-batch.json:2:2:reviewed','--pick','sparseloom-batch.json:3:3:flagged','--pick','sparseloom-batch.json:4:4:deferred','--pick','weightvault-batch-4.json:973:973:reviewed','--pick','weightvault-batch-4.json:975:975:flagged','--pick','weightvault-batch-4.json:976:976:deferred')
 base=[p,PIN,a,l['selection_sha256'],b,r['selection_sha256']]
 comp=call(ROOT/'coreview.py','compare',*base)
 plan={'comparison_sha256':comp['comparison_sha256'],'decisions':[{'source_name':'sparseloom-batch.json','source_row':3,'choice':'right'},{'source_name':'weightvault-batch-4.json','source_row':976,'choice':'hold'}]}
 key=d/'resolution.json';key.write_text(json.dumps(plan,indent=2)+'\n')
 return base,key,comp
def demo(packet,root):
 base,key,comp=setup(packet,root);d=Path(root);script=ROOT/'coreview.py'
 pre=call(script,'preview',*base,key)
 r=call(script,'export',*base,key,pre['confirmation'],d/'co-review.zip')
 if call(script,'verify',*base,key,d/'co-review.zip')!=r:raise ValueError("exact co-review replay mismatch")
 return {'comparison':comp['comparison']['status_counts'],'delivery_rows':comp['comparison']['delivery_rows'],'comparison_sha256':comp['comparison_sha256'],'receipt':r}
if __name__=='__main__':print(json.dumps(demo(sys.argv[1],sys.argv[2]),indent=2))
