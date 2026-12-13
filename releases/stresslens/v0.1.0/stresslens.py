"""StressLens: offline quiz and primary stress ranking for supplied US English ARPABET."""
import argparse,json,math,re,sys
from pathlib import Path
VOWELS=frozenset('AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW'.split())
CONS=frozenset('B CH D DH F G HH JH K L M N NG P R S SH T TH V W Y Z ZH'.split())
PHONES=VOWELS|CONS
CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PRACTICE=Path(__file__).parent/'verified-run/practice.json'
def read(path,limit=8*1024*1024):
    with open(path,'rb') as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError('file too large')
    return json.loads(b)
def phones(x):
    if not isinstance(x,list) or not 1<=len(x)<=35 or any(type(v) is not str or v not in PHONES for v in x):
        raise ValueError('provide uppercase ARPABET phones without stress digits')
    n=sum(v in VOWELS for v in x)
    if not 2<=n<=5:raise ValueError('requires 2–5 vowel nuclei (one per syllable)')
    return x
def features(x):
    positions=[i for i,v in enumerate(x) if v in VOWELS]
    total=len(positions);out=[]
    for j,i in enumerate(positions):
        v=x[i];before=x[i-1] if i else '#';after=x[i+1] if i+1<len(x) else '#'
        left=positions[j-1] if j else -1;right=positions[j+1] if j+1<total else len(x)
        lv=x[left] if left>=0 else '#';rv=x[right] if right<len(x) else '#'
        onset=''.join(x[left+1:i][-2:]);ending=''.join(x[i+1:right][:3])
        out.append((f'0:{total}/{j}',f'1:{v}',f'2:{v}/{j}/{total}',f'3:{lv}/{v}',f'4:{v}/{rv}',
                    f'5:{before}/{v}',f'6:{v}/{after}',f'7:{j}/{min(3,i-left-1)}/{min(3,right-i-1)}',
                    f'8:{onset or "#"}/{v}',f'9:{v}/{ending or "#"}',f'10:{x[-1]}/{total}/{j}'))
    return out
def validate(m):
    if type(m) is not dict or m.get('schema')!='stresslens.arpabet.v1':raise ValueError('invalid model schema')
    f=m.get('scores');a=m.get('scales');b=m.get('baseline')
    ok=lambda x:type(x) in (int,float) and math.isfinite(x) and abs(x)<=30
    if not isinstance(f,dict) or not f or len(f)>50000 or not all(type(k) is str and len(k)<=60 and ok(v) for k,v in f.items()):
        raise ValueError('invalid learned feature table')
    if not isinstance(a,list) or len(a)!=11 or not all(ok(v) for v in a) or not isinstance(b,dict) or set(b)!={'2','3','4','5'}:
        raise ValueError('invalid configuration')
    if any(type(v) is not int or not 0<=v<int(k) for k,v in b.items()):raise ValueError('invalid baseline slots')
    return m
def ordering(m,f):
    totals=[sum(m['scores'].get(k,0.)*w for k,w in zip(row,m['scales'])) for row in f]
    return sorted(range(len(f)),key=lambda i:(-totals[i],i)),totals
def predict(m,q):
    if not isinstance(q,dict) or set(q)!={'phones'}:raise ValueError('request needs phones array')
    seq=phones(q['phones'])
    order,totals=ordering(m,features(seq)); best=totals[order[0]]
    scale=sum(math.exp(v-best) for v in totals)
    return {'primary_syllable':order[0]+1,'vowel_nuclei':[p for p in seq if p in VOWELS],
            'alternatives':[{'syllable':i+1,'score_share':round(math.exp(totals[i]-best)/scale,8)} for i in order],
            'baseline_syllable':m['baseline'][str(len(order))]+1}
def course(primary,word=None):
    if not isinstance(primary,dict) or primary.get('schema')!='stresslens.practice.v1' or not isinstance(primary.get('items'),list):
        raise ValueError('invalid practice set')
    if word is None:
        return [{'word':a['word'],'vowel_nuclei':[p[0:-1] for p in a['pronunciation'] if p[-1:] in '012']} for a in primary['items']]
    for a in primary['items']:
        if a['word']==word.casefold():return a
    raise ValueError('word is not in this practice set')
def grade(practice,word,slot):
    a=course(practice,word);word=a['word'];pred=a['primary_syllable']
    vowel=[p[:-1] for p in a['pronunciation'] if p[-1:] in '012']
    if type(slot) is not int or not 1<=slot<=len(vowel):raise ValueError('guess must be one of the numbered vowel nuclei')
    return {'word':word,'correct':slot==pred,'reference_syllable':pred,'stressed_vowel':vowel[pred-1],
            'pronunciation':a['pronunciation'],'coaching':f'Give vowel {pred} ({vowel[pred-1]}) the primary emphasis, then say the whole word.'}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json')
    sub=p.add_subparsers(dest='op',required=True)
    a=sub.add_parser('rank');a.add_argument('input')
    sub.add_parser('quiz')
    c=sub.add_parser('check');c.add_argument('word');c.add_argument('syllable',type=int)
    v=p.parse_args(argv)
    try:
        if v.op=='rank': result=predict(validate(read(v.weights)),read(v.input))
        elif v.op=='quiz':result=course(read(PRACTICE))
        else:result=grade(read(PRACTICE),v.word,v.syllable)
        print(json.dumps(result,sort_keys=True));return 0
    except (ValueError,OSError,KeyError,TypeError) as x:
        print(str(x),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
