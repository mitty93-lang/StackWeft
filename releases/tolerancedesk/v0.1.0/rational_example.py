"""Independent FP64 Horner implementation used as the candidate in the NIST gate."""
import argparse,json
from pathlib import Path
def run(q):
    b=list(map(float,q['coefficients']))
    if len(b)!=7:raise ValueError('expected seven coefficients')
    data={}
    for key,s in q['temperatures'].items():
        x=float(s)
        data[key]=format((((b[3]*x+b[2])*x+b[1])*x+b[0])/(((b[6]*x+b[5])*x+b[4])*x+1),'.17g')
    return {'observations':data}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fixture',type=Path);q=p.parse_args()
    try:print(json.dumps(run(json.loads(q.fixture.read_bytes())),indent=2,sort_keys=True))
    except (ValueError,ArithmeticError,KeyError,OSError) as e:p.exit(2,f'Candidate fixture: {e}\n')
