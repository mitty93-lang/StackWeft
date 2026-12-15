"""Run the pinned cohort-only numerical check without opening account records."""
import argparse,json,sys
from pathlib import Path
from benchmark import dump,sha,doctor
H=Path(__file__).parent
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--weights',type=Path,default=H/'out/weights.json')
 a=p.parse_args()
 try:
    fixed=(H/'out/centroids.json').read_bytes()
    if sha(fixed)!='88af934ad7fd3291ed4d54856422c0c43b027fd0c9235b0a83093329d91466c7':raise ValueError('fixed aggregate fixture digest mismatch')
    b=a.weights.read_bytes()
    if len(b)>100_000:raise ValueError('unsupported weights size')
    r=doctor(json.loads(b),json.loads(fixed))
    sys.stdout.buffer.write(dump(r));return 0
 except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
    print(f'cohortproof: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
