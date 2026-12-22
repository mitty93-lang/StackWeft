"""Verify a saved LocalBatch receipt and compare exact pinned model recomputation."""
from argparse import ArgumentParser
from pathlib import Path
import json,sys,tempfile,types
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'original'),str(ROOT/'check')]
import localbatch as local
import verify_receipt as receipt
def main():
 p=ArgumentParser(description=__doc__)
 for k in ['result','batch','pack']:p.add_argument('--'+k,type=Path,required=True)
 for k in ['job','model','version','pin']:p.add_argument('--'+k,required=True)
 a=p.parse_args()
 try:
  raw,m,files,adapter=local.load_pack(a.pack,a.pin)
  raw_result,observed=receipt.read(a.result)
  raw_batch,batch=receipt.read(a.batch)
  with tempfile.TemporaryDirectory() as tmp:
   d=Path(tmp)
   for p,b in ((d/'manifest',raw),(d/'result',raw_result),(d/'batch',raw_batch)):p.write_bytes(b)
   proved=receipt.verify(types.SimpleNamespace(result=d/'result',batch=d/'batch',manifest=d/'manifest',job=a.job,model=a.model,version=a.version,pin=a.pin))
  repeat=adapter.score(batch)
  if receipt.canon(repeat)!=receipt.canon(observed['result']):
   print(json.dumps({**proved,'native_replay_matches':False},sort_keys=True));return 1
  print(json.dumps({**proved,'native_replay_matches':True},sort_keys=True));return 0
 except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
  print('Held: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
