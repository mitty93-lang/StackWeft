"""LocaleLens: offline localization text-language checks."""
import argparse,csv,functools,io,json,math,re,sys,unicodedata
from pathlib import Path

LANGS=('es','fr','pt')
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
FROZEN_WORDS={
'es':set('el los las una unos unas y no en por para con que del al su sus se como es está más este esta pero también hay entre desde sin son fueron'.split()),
'fr':set('le les des une un et ou en pour par avec qui que du au aux dans ce cette est sont était mais aussi chez très leurs ses sans sur lors après'.split()),
'pt':set('os as uma uns umas e ou em por para com que do da dos das ao aos às não se é são foi seus suas seu sua mas também entre pelo pela pelos delas'.split())}
MAX=16*1024*1024

def read(path):
    with open(path,'rb') as f:b=f.read(MAX+1)
    if len(b)>MAX:raise ValueError('file exceeds size limit')
    return b

def tokens(s):
    s=unicodedata.normalize('NFC',s).casefold()
    return re.findall(r'[^\W\d_]+',s,re.UNICODE)

def normalized(s):
    return ' '.join(tokens(s))

@functools.lru_cache(maxsize=32768)
def hashed(n,t):
    # Stable 32-bit FNV-1a; the table stores feature IDs, not the corpus.
    h=2166136261
    for v in (str(n)+':'+t).encode('utf-8'):h=((h^v)*16777619)&0xffffffff
    return format(h,'08x')

def features(tok):
    text='^'+' '.join(tok)+'$'
    return {hashed(n,text[i:i+n]) for n in (2,3,4) for i in range(len(text)-n+1)}

def baseline(tok):
    raw=[sum(t in FROZEN_WORDS[k] for t in tok) for k in LANGS]
    return max(range(3),key=lambda i:(raw[i],-i))

def validate(m):
    if not isinstance(m,dict) or m.get('schema')!='localelens.romance.v1' or tuple(m.get('labels',()))!=LANGS:
        raise ValueError('unsupported model schema')
    table=m.get('features');thr=m.get('review_threshold')
    if not isinstance(table,dict) or not 1<=len(table)<=12000 or any(not re.fullmatch(r'[a-f0-9]{8}',k) or not isinstance(v,list) or len(v)!=3 or not all(type(a) in (float,int) and math.isfinite(a) and -100<=a<=100 for a in v) for k,v in table.items()):
        raise ValueError('invalid feature weight table')
    if type(thr) not in (float,int) or not .333<=thr<=.99:raise ValueError('invalid review threshold')
    return m

def weights(m,fts):
    sumv=[0.]*3;n=0
    for k in sorted(fts):
        a=m['features'].get(k)
        if a is not None:
            n+=1
            for i in range(3):sumv[i]+=a[i]
    return sumv,n

def label(m, tok, fts):
    score,n=weights(m,fts)
    best=max(range(3),key=lambda i:(score[i],-i))
    den=sum(math.exp(max(-50,(v-score[best])/max(1,math.sqrt(n)))) for v in score)
    share=1/den
    return best,share,n

def predict(m,raw):
    if type(raw) is not str or len(raw)>4096 or any(unicodedata.category(c)=='Cs' for c in raw):
        raise ValueError('text must be valid Unicode and at most 4,096 characters')
    tok=tokens(raw); letters=sum(map(len,tok))
    if letters<16:return {'suggested_language':None,'score_share':None,'matched_features':0,'review_reasons':['too_short']}
    fts=features(tok);best,share,n=label(m,tok,fts)
    why=[]
    if n<10:why.append('insufficient_model_features')
    if share<m['review_threshold']:why.append('low_separation')
    return {'suggested_language':LANGS[best],'score_share':round(share,8),'matched_features':n,'review_reasons':why}

def audit(m,text):
    d=csv.DictReader(io.StringIO(text))
    if d.fieldnames!=['id','locale','text']:raise ValueError('expected header id,locale,text')
    out=[];seen=set()
    for row in d:
        k=row.get('id');loc=row.get('locale');raw=row.get('text')
        if None in row or type(k) is not str or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}',k) or k in seen or type(loc) is not str or not re.fullmatch(r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,3}',loc):
            raise ValueError(f'malformed/duplicate row {d.line_num}')
        seen.add(k)
        base=loc.split('-',1)[0].casefold()
        if base not in LANGS:
            pred={'suggested_language':None,'score_share':None,'matched_features':0,'review_reasons':['unsupported_locale']}
        else:
            pred=predict(m,raw)
            if pred['suggested_language'] is not None and base!=pred['suggested_language']:
                pred['review_reasons'].append('possible_locale_mismatch')
        out.append({'id':k,'declared_locale':loc,**pred})
        if len(out)>20000:raise ValueError('row limit exceeded')
    if not out:raise ValueError('empty export')
    return out

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json')
    sub=p.add_subparsers(dest='action',required=True);a=sub.add_parser('audit');a.add_argument('csv')
    a=sub.add_parser('label');a.add_argument('request')
    v=p.parse_args(argv)
    try:
        m=validate(json.loads(read(v.weights)))
        if v.action=='audit':
            for row in audit(m,read(v.csv).decode('utf-8-sig')):print(json.dumps(row,sort_keys=True))
        else:
            q=json.loads(read(v.request))
            if not isinstance(q,dict) or set(q)!={'text'}:raise ValueError('expected a JSON object with text')
            print(json.dumps(predict(m,q['text']),sort_keys=True))
        return 0
    except (ValueError,OSError,TypeError) as e:
        print(str(e),file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
