"""QuartetDraft builds first-violin interval models and renders original MIDI drafts."""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import random
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

CREATOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN='2614b0b2958dd1ce3f52e172a43e5f4d0e29570f'
VOCAB=tuple(range(-12,13))
HOME=Path(__file__).resolve().parent
BASE_STEP={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
MAX=12*1024*1024

def encode(x):
    return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()

def hashb(data): return hashlib.sha256(data).hexdigest()

def read(path):
    def strict(v):
        out={}
        for k,x in v:
            if k in out: raise ValueError('duplicate JSON field')
            out[k]=x
        return out
    return json.loads(Path(path).read_text(encoding='utf8'),object_pairs_hook=strict)

def small_xml(z,name):
    item=z.getinfo(name)
    if item.file_size>MAX: raise ValueError('score XML member is too large')
    data=z.read(item)
    low=data.lower()
    if b'<!entity' in low or b'\x00' in data: raise ValueError('entity or invalid XML encoding')
    return ET.fromstring(data)

def phrases(raw):
    if len(raw)>MAX: raise ValueError('compressed score is too large')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        cnt=small_xml(z,'META-INF/container.xml')
        file=cnt.find('.//rootfile')
        if file is None or not file.get('full-path'): raise ValueError('missing MusicXML entry')
        root=small_xml(z,file.get('full-path'))
    if root.tag!='score-partwise': raise ValueError('expected MusicXML score-partwise')
    first=None
    for s in root.findall('./part-list/score-part'):
        name=''.join(c for c in (s.findtext('part-name') or '').casefold() if c.isalnum())
        if name in ('violin1','violin1st','violinone','violini','violinoi','violin') and first is None:
            first=s.get('id')
    if first is None: raise ValueError('cannot identify first violin')
    parts=[part for part in root.findall('part') if part.get('id')==first]
    if len(parts)!=1: raise ValueError('ambiguous first violin')
    lines=[]
    seq=[]
    gaps=0
    def end():
        if len(seq)>=4: lines.append(tuple(seq))
        seq.clear()
    for m in parts[0].findall('measure'):
        for n in m.findall('note'):
            if n.findtext('voice','1')!='1' or n.find('grace') is not None or n.find('chord') is not None:
                continue
            if n.find('rest') is not None:
                end()
                continue
            if any(t.get('type')=='stop' for t in n.findall('tie')):
                continue
            p=n.find('pitch')
            if p is None:
                end()
                continue
            step=p.findtext('step')
            alter=float(p.findtext('alter','0'))
            octave=int(p.findtext('octave','-9'))
            if step not in BASE_STEP or not math.isfinite(alter) or abs(alter)>2 or not alter.is_integer():
                end()
                continue
            val=12*(octave+1)+BASE_STEP[step]+int(alter)
            if not 0<=val<=127:
                end()
                continue
            if seq and abs(val-seq[-1])>12:
                gaps+=1
                end()
            seq.append(val)
        if m.find('./barline/bar-style') is not None and m.findtext('./barline/bar-style')=='light-heavy':
            end()
    end()
    return lines,gaps

def trained(lines):
    global_counts=Counter()
    uni=defaultdict(Counter)
    bi=defaultdict(Counter)
    for ns in lines:
        ints=[b-a for a,b in zip(ns,ns[1:])]
        for i,y in enumerate(ints):
            global_counts[y]+=1
            if i: uni[(ints[i-1],)][y]+=1
            if i>=2: bi[(ints[i-2],ints[i-1])][y]+=1
    def pack(cs,minimum):
        return {','.join(map(str,k)):[[y,c[y]] for y in sorted(c)]
                for k,c in sorted(cs.items()) if sum(c.values())>=minimum}
    return {'format':'quartetdraft-interval-v1','creator':CREATOR,'pin':PIN,
            'global':[global_counts[v] for v in VOCAB],
            'one':pack(uni,2),'two':pack(bi,8)}

def validate(w):
    if type(w)!=dict or set(w)!={'format','creator','pin','global','one','two','strength'}:
        raise ValueError('invalid model structure')
    if w['format']!='quartetdraft-interval-v1' or w['creator']!=CREATOR or w['pin']!=PIN or type(w['strength'])!=int or w['strength'] not in (3,12,36):
        raise ValueError('invalid model metadata')
    if type(w['global'])!=list or len(w['global'])!=len(VOCAB) or any(type(n)!=int or not 0<=n<=10000000 for n in w['global']) or not sum(w['global']):
        raise ValueError('invalid global counts')
    for family,length in [('one',1),('two',2)]:
        if type(w[family])!=dict or len(w[family])>len(VOCAB)**length:
            raise ValueError('invalid context table')
        for k,counts in w[family].items():
            seq=tuple(int(t) for t in k.split(','))
            if len(seq)!=length or any(t not in VOCAB for t in seq) or k!=','.join(map(str,seq)):
                raise ValueError('invalid context key')
            if type(counts)!=list or not 1<=len(counts)<=len(VOCAB):
                raise ValueError('invalid context rows')
            targets=set()
            for row in counts:
                if type(row)!=list or len(row)!=2 or type(row[0])!=int or row[0] not in VOCAB or type(row[1])!=int or not 1<=row[1]<=10000000 or row[0] in targets:
                    raise ValueError('invalid context count')
                targets.add(row[0])
    return w

def distribution(w,context,level=2,strength=None):
    count=w['global']
    z=sum(count)+len(count)
    dist=[(n+1)/z for n in count]
    strength=w.get('strength',12) if strength is None else strength
    for length,key in [(1,'one'),(2,'two')][:level]:
        if len(context)<length: continue
        found=w[key].get(','.join(map(str,context[-length:])))
        if not found: continue
        counts=dict(found)
        total=sum(counts.values())+strength
        dist=[(counts.get(y,0)+strength*p)/total for y,p in zip(VOCAB,dist)]
    return dist

def comparison(w,ls,level,strength):
    loss=[]
    correct=n=0
    for ns in ls:
        ns=[b-a for a,b in zip(ns,ns[1:])]
        for i in range(2,len(ns)):
            d=distribution(w,ns[i-2:i],level,strength)
            loss.append(-math.log(d[ns[i]+12],2))
            correct+=ns[i]==VOCAB[max(range(len(d)),key=lambda j:d[j])]
            n+=1
    if not n: raise ValueError('empty comparison')
    return {'targets':n,'top1_correct':correct,'bits_per_interval':round(math.fsum(loss)/n,8)}

def pitch_seed(seed):
    if type(seed)!=list or not 2<=len(seed)<=12 or any(type(x)!=int or not 55<=x<=91 for x in seed) or any(abs(a-b)>12 for a,b in zip(seed,seed[1:])):
        raise ValueError('expected two to twelve pitches 55..91 at intervals up to an octave')
    return seed

def predict(w,seed):
    ns=pitch_seed(seed)
    d=distribution(w,[b-a for a,b in zip(ns,ns[1:])])
    valid=[(p,x) for p,x in zip(d,VOCAB) if 55<=ns[-1]+x<=91]
    total=math.fsum(p for p,_ in valid)
    ranked=sorted(valid,key=lambda a:(-a[0],a[1]))
    return {'last_pitch':ns[-1],'proposals':[{'pitch':ns[-1]+x,'probability':round(p/total,10)} for p,x in ranked[:5]],
            'range': [55,91]}

def melody(w,seed,count,rng_seed):
    pitches=list(pitch_seed(seed))
    if type(count)!=int or not 1<=count<=128 or type(rng_seed)!=int or not 0<=rng_seed<=2**32-1:
        raise ValueError('invalid generation length or random seed')
    rng=random.Random(rng_seed)
    for _ in range(count):
        ds=distribution(w,[b-a for a,b in zip(pitches[-3:],pitches[-2:])])
        if len(pitches)==2: ds=distribution(w,[pitches[1]-pitches[0]])
        entries=[(p,pitches[-1]+y) for y,p in zip(VOCAB,ds) if 55<=pitches[-1]+y<=91]
        candidate=rng.choices([v for _,v in entries],weights=[p for p,_ in entries],k=1)[0]
        pitches.append(candidate)
    return pitches

def vlq(x):
    if not 0<=x<=0x0fffffff: raise ValueError('invalid MIDI delta')
    bytes_=[x&127]
    x>>=7
    while x:
        bytes_.append((x&127)|128)
        x>>=7
    return bytes(reversed(bytes_))

def midi(pitches,bpm):
    if type(bpm)!=int or not 40<=bpm<=220 or not pitches or len(pitches)>140 or any(type(p)!=int or not 0<=p<=127 for p in pitches):
        raise ValueError('invalid MIDI pitches or bpm')
    track=bytearray(b'\x00\xff\x51\x03'+(60000000//bpm).to_bytes(3,'big')+b'\x00\xc0\x28')
    for p in pitches:
        track.extend(bytes((0,0x90,p,72))+vlq(240)+bytes((0x80,p,0)))
    track.extend(b'\x00\xff\x2f\x00')
    return b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(track))+track

def fit_manifest(source_dir,manifest):
    if manifest.get('pin')!=PIN or manifest.get('license')!='CC0-1.0':
        raise ValueError('invalid source manifest')
    groups=defaultdict(list)
    stats=defaultdict(list)
    composer_split={}
    ids=set()
    for it in manifest['scores']:
        filename,split,comp=it['file'],it['split'],it['composer']
        if Path(filename).name!=filename or not filename.endswith('.mxl') or filename in ids or split not in ('train','development','test') or comp in composer_split and composer_split[comp]!=split:
            raise ValueError('invalid or overlapping source manifest')
        ids.add(filename)
        composer_split[comp]=split
        data=(Path(source_dir)/filename).read_bytes()
        if len(data)!=it['bytes'] or hashb(data)!=it['sha256']:
            raise ValueError('source checksum mismatch: '+filename)
        try:
            lines,excluded=phrases(data)
        except (ValueError,ET.ParseError,KeyError,zipfile.BadZipFile) as exc:
            raise ValueError(filename+': '+str(exc)) from exc
        if not lines: raise ValueError(filename+': no eligible first-violin phrases')
        groups[split].extend(lines)
        stats[split].append({'file':filename,'composer':comp,'phrases':len(lines),'large_leaps_split':excluded,
                             'scorable_targets':sum(len(l)-3 for l in lines)})
    base=trained(groups['train'])
    dev={str(s):comparison(base,groups['development'],2,s) for s in (3,12,36)}
    strength=min((3,12,36),key=lambda s:(dev[str(s)]['bits_per_interval'],s))
    w=trained(groups['train']+groups['development'])
    w['strength']=strength
    example={'seed_pitches':list(groups['test'][0][:4]),'notes':16,'random_seed':1868,'bpm':96}
    output=predict(w,example['seed_pitches'])
    output['draft_midi_sha256']=hashb(midi(melody(w,example['seed_pitches'],example['notes'],example['random_seed']),example['bpm']))
    ev={'source_pin':PIN,'source_manifest_sha256':hashb(encode(manifest)),
        'source_scores':len(ids),'split_rollup':{k:{'works':len(stats[k]),'composers':sorted({x['composer'] for x in stats[k]}),'notes':sum(map(len,groups[k])), 'scorable_targets':sum(x['scorable_targets'] for x in stats[k])} for k in ('train','development','test')},
        'source_breakdown':stats,
        'development':dev,'selected_strength':strength,'test_split_sha256':hashb(encode(groups['test'])),
        'test':{'backoff_order2':comparison(w,groups['test'],2,strength),
                'backoff_order1':comparison(w,groups['test'],1,strength),
                'unconditional':comparison(w,groups['test'],0,strength)}}
    return {'weights':w,'evaluation':ev,'example':example,'example-result':output}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='cmd',required=True)
    train=s.add_parser('train'); train.add_argument('scores'); train.add_argument('out',type=Path)
    train.add_argument('--manifest',type=Path,default=HOME/'source-manifest.json')
    for name in ('suggest','render'):
        a=s.add_parser(name)
        a.add_argument('request')
        a.add_argument('--weights',type=Path,default=HOME/'verified-run'/'weights.json')
        if name=='render': a.add_argument('out',type=Path)
    a=p.parse_args()
    try:
        if a.cmd=='train':
            r=fit_manifest(a.scores,read(a.manifest))
            a.out.mkdir()
            for k,v in r.items(): (a.out/(k+'.json')).write_bytes(encode(v))
            result={'outputs':sorted(r)}
        else:
            w=validate(read(a.weights))
            q=read(a.request)
            if type(q)!=dict or set(q)!={'seed_pitches','notes','random_seed','bpm'}:
                raise ValueError('invalid draft request fields')
            if a.cmd=='suggest':
                result=predict(w,q['seed_pitches'])
            else:
                pitches=melody(w,q['seed_pitches'],q['notes'],q['random_seed'])
                data=midi(pitches,q['bpm'])
                with a.out.open('xb') as f: f.write(data)
                result={'pitches':pitches,'sha256':hashb(data)}
        sys.stdout.write(encode(result).decode())
    except (ValueError,TypeError,KeyError,ET.ParseError,OSError,zipfile.BadZipFile) as e:
        p.exit(2,'quartetdraft: '+str(e)+'\n')

if __name__=='__main__':
    main()
