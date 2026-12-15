"""Construct the demonstration from authentic StackWeft source tree supplied by the operator."""
import hashlib,json,shutil,sys
from pathlib import Path
from weaverun import dump
root=Path(sys.argv[1]); f=Path('evidence');f.mkdir(exist_ok=True)
src=root/'publication/index.json'; items=json.loads(src.read_bytes())['releases']
idx={v['id']:v for v in items}
shutil.copyfile(src,f/'publication-index.json')
nodes=[{'id':'catalogue-pin','op':'file-sha','after':[],'path':'publication-index.json','sha256':hashlib.sha256(src.read_bytes()).hexdigest()}]
for name in ['custodyroster','releasegate']:
    item=idx[name];infile=root/item['zip'];target=f/(name+'.zip')
    assert hashlib.sha256(infile.read_bytes()).hexdigest()==item['sha256']
    shutil.copyfile(infile,target)
    nodes+=[{'id':name+'-archive','op':'zip-manifest','after':['catalogue-pin'],'path':target.name,'sha256':item['sha256']},
            {'id':name+'-ready','op':'require-all','after':[name+'-archive']}]
nodes.append({'id':'publish-evidence-ready','op':'require-all','after':['custodyroster-ready','releasegate-ready']})
Path('demo-plan.json').write_bytes(dump({'schema':'weaverun.plan.v1','id':'archive-evidence-demo','nodes':nodes}))
