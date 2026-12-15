"""Replay the packaged authentic snapshots without creating an attestation."""
import argparse,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
S=[
 ('33c8618953935d1796d3105de36ad5e6aad6c689','6ccd7bb17f3c605e10368cb6e96a0c20fd3747bdb72dfaeeaf7fb4eefe44564f','9b31980368b5f6600959bb856bebcc1fd702888f4368c8cc64df5d8df5bbb3a4'),
 ('5ac08ab7cf40427e47e3b25feb2329c4cc1ba18e','b91b39a40e4970e5f9230b7186eb0f77389e27d7020170e19339eab9149b5d27','444bf60e53e2f16c29206c8efb0ea76ff0b0c3e92605ea79493b051649b19e70')]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',type=Path);a=p.parse_args()
 if a.path.exists():p.error('select a new database')
 base=[sys.executable,'-B',str(H/'roster.py'),str(a.path)];records=[];expected='none'
 for commit,reg,rel in S:
  q=H/'inputs'
  r=subprocess.check_output([*base,'import',commit,expected,str(q/(commit[:7]+'-models-index.json')),reg,str(q/(commit[:7]+'-publication-index.json')),rel])
  records.append(json.loads(r));expected=commit
 witness=json.loads(subprocess.check_output([*base,'witness',expected,str(H/'fixture')]))
 print(json.dumps({'earlier_model_count':records[0]['model_count'],'later_model_count':records[1]['model_count'],'change':records[1]['diff'],'fixture_witness':witness['counts']},indent=2))
if __name__=='__main__':main()
