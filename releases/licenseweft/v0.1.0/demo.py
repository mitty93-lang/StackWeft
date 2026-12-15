"""Run either authentic packaged release-policy scenario."""
import argparse,sys
from pathlib import Path
from licenseweft import load,dump,evaluate
H=Path(__file__).parent/'data'
P={'constrained':'1e1a9c82358a003cc80073d59f4f2f4fdc5b54612d88a5939c1050c5840ac226','broadened':'c0e55a321b70f7c467cf8ac3d3bc3b7c6439794334c259489d56d2532a3a1e54'}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('choice',choices=P);a=p.parse_args()
 r=evaluate(load(H/'registry-fixture.json','2b1a4a79c67556b855489926780b085dae16898307574a3b3e85f7eaccf94a4a'),load(H/(a.choice+'-policy.json'),P[a.choice]))
 sys.stdout.buffer.write(dump(r));raise SystemExit(3 if r['status']=='HOLD' else 0)
