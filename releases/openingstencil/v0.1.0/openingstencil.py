"""OpeningStencil: offline exploration of common chess opening continuations."""
import argparse,json,math,re,sys
from pathlib import Path
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SAN=re.compile(r'(?:O-O(?:-O)?|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?)[+#]?\Z')
DEPTH=6
LIMIT=16*1024*1024
def get(path):
    with open(path,'rb') as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError('files must be at most 16 MiB')
    return json.loads(b)
def san(x):
    if type(x) is not str or not SAN.fullmatch(x):raise ValueError('moves must be short standard algebraic notation strings, such as Nf3')
    return x
def key(moves):return ' '.join(moves)
def validate(m):
    if not isinstance(m,dict) or m.get('schema')!='openingstencil.book.v1' or m.get('max_ply')!=DEPTH:
        raise ValueError('unexpected fitted model format')
    for label in ('full','suffix','marginal'):
        b=m.get(label)
        if not isinstance(b,dict) or len(b)>16000:raise ValueError('invalid opening grouping table')
        for k,row in b.items():
            if type(k) is not str or len(k)>85 or not isinstance(row,dict) or not row or len(row)>120 or any(not SAN.fullmatch(x) or type(v) is not int or v<=0 or v>2000000 for x,v in row.items()):
                raise ValueError('invalid move counts')
    mix=m.get('smoothing')
    if not isinstance(mix,list) or len(mix)!=3 or not all(type(x) in (float,int) and math.isfinite(x) and 0<=x<=10000 for x in mix):
        raise ValueError('invalid backoff weights')
    return m
def counts(model,moves):
    d=len(moves)
    full=model['full'].get(key(moves),{})
    # No backward position reconstruction: suffix support is evidence only, not a legal move list.
    trail=model['suffix'].get(f'{d}|'+moves[-1],{}) if moves else {}
    marginal=model['marginal'].get(str(d),{})
    return full,trail,marginal
def rankings(model,moves,baseline=False):
    a,b,z=counts(model,moves)
    if not a:
        return []
    # Default list stays on moves actually observed from this exact prefix.
    moveset=a.keys()
    nxt=[]
    if baseline:
        # Compare the observed-prefix list in order of past one-move context popularity.
        parent=b or z
        for k in moveset:nxt.append((k,parent.get(k,0),a[k]))
    else:
        _, wb,wz=model['smoothing']
        s,t=sum(b.values()),sum(z.values())
        for k in moveset:nxt.append((k,a[k]+wb*b.get(k,0)/max(1,s)+wz*z.get(k,0)/max(1,t),a[k]))
    return sorted(nxt,key=lambda v:(-v[1],v[0]))
def rank(model,request):
    if not isinstance(request,dict) or set(request)-{'moves','limit','baseline'} or 'moves' not in request:
        raise ValueError('request needs moves, optionally limit and baseline')
    moves=request['moves'];limit=request.get('limit',5);baseline=request.get('baseline',False)
    if not isinstance(moves,list) or not 0<=len(moves)<DEPTH or type(limit) is not int or not 1<=limit<=20 or type(baseline) is not bool:
        raise ValueError('enter up to five SAN moves and a limit of 1–20')
    for x in moves:san(x)
    picks=rankings(model,moves,baseline)
    return {'prefix':moves,'ply_to_play':len(moves)+1,'retained_prefix_observations':sum(counts(model,moves)[0].values()),
            'method':'suffix_popularity' if baseline else 'core_counts_with_backoff',
            'moves':[{'san':k,'prefix_count':n,'ranking_score':round(score,8)} for k,score,n in picks[:limit]],
            'status':'observed_prefix' if picks else 'not_enough_observations'}
def quiz(p):
    if not isinstance(p,dict) or not isinstance(p.get('items'),list):raise ValueError('invalid practice file')
    return [{'id':x['id'],'moves':x['moves']} for x in p['items']]
def check(p,id,move):
    san(move)
    for x in p['items']:
        if x['id']==id:
            yes=move==x['observed']
            return {'id':id,'matched_recorded_continuation':yes,'recorded_continuation':x['observed'],
                    'message':'That matches the recorded game.' if yes else 'That differs from the recorded game, not a finding that your move is illegal or worse.'}
    raise ValueError('unknown exercise id')
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json')
    p.add_argument('--quiz-data',default=Path(__file__).parent/'verified-run/practice.json')
    sub=p.add_subparsers(dest='op',required=True);m=sub.add_parser('rank');m.add_argument('request')
    sub.add_parser('quiz');m=sub.add_parser('check');m.add_argument('id');m.add_argument('move')
    v=p.parse_args(argv)
    try:
        if v.op=='rank':out=rank(validate(get(v.weights)),get(v.request))
        else:
            practice=get(v.quiz_data)
            out=quiz(practice) if v.op=='quiz' else check(practice,v.id,v.move)
        print(json.dumps(out,sort_keys=True));return 0
    except (ValueError,OSError,TypeError,KeyError) as e:
        print(str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
