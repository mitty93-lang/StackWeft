"""Verify locally held exact PyPI JSON snapshots against packaged declaration evidence."""
import argparse,json
from pathlib import Path
from licenseweft import dump,load,sha
HERE=Path(__file__).parent
PIN='2b1a4a79c67556b855489926780b085dae16898307574a3b3e85f7eaccf94a4a'
def verify(root):
    manifest=load(HERE/'data/registry-fixture.json',PIN)
    proof=[]
    for r in manifest['packages']:
        p=root/(r['name']+'.json');b=p.read_bytes();actual=json.loads(b)['info']
        assert sha(b)==r['source_sha256'],r['name']+' source hash'
        assert actual['version']==r['version'] and actual.get('license_expression')==r['expression'],r['name']+' declaration differs'
        proof.append({'name':r['name'],'version':r['version'],'verified_expression':r['expression']})
    return {'source_rows':len(proof),'exact_capture_replay':proof}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('snapshots',type=Path);a=p.parse_args()
 print(dump(verify(a.snapshots)).decode(),end='')
