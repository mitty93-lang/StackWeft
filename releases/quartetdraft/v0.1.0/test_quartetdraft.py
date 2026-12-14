import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

import quartetdraft as m
P=Path(__file__).resolve().parent
R=P/'verified-run'
W=m.validate(m.read(R/'weights.json'))
X=m.read(R/'example.json')
Y=m.read(R/'example-result.json')
E=m.read(R/'evaluation.json')

def cli(*args):
    return subprocess.run([sys.executable,'-B',str(P/'quartetdraft.py'),*map(str,args)],capture_output=True,text=True)

def independent_check(data):
    hdr,l,fmt,tracks,tick,trk,sz=struct.unpack('>4sIHHH4sI',data[:22])
    assert (hdr,l,fmt,tracks,tick,trk,sz)==(b'MThd',6,0,1,480,b'MTrk',len(data)-22)
    a=22; points=[]; time=0; open_note=None; tempos=[]
    def delta(i):
        x=0
        for _ in range(4):
            b=data[i]; i+=1
            x=x*128+(b&127)
            if b<128:return x,i
        raise ValueError('unterminated VLQ')
    while a<len(data):
        d,a=delta(a);time+=d
        cmd=data[a]; a+=1
        if cmd==255:
            meta=data[a]; a+=1
            n,a=delta(a)
            if meta==81:tempos.append(int.from_bytes(data[a:a+n],'big'))
            if meta==47:assert n==0 and a==len(data)
            a+=n
        elif cmd==192:
            assert data[a]==40; a+=1
        elif cmd==144:
            assert open_note is None and data[a+1]>0
            open_note=(data[a],time); a+=2
        elif cmd==128:
            assert open_note[0]==data[a] and time-open_note[1]==240
            points.append(open_note[0]); open_note=None;a+=2
        else:
            raise AssertionError(cmd)
    assert open_note is None
    return points,tempos

class TestQuartetDraft(unittest.TestCase):
    def test_suggest_cli(self):
        q=cli('suggest',R/'example.json')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads(q.stdout),{k:v for k,v in Y.items() if k!='draft_midi_sha256'})

    def test_render_real_seed(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'demo.mid'
            q=cli('render',R/'example.json',f)
            self.assertEqual(q.returncode,0,q.stderr)
            dat=f.read_bytes()
            rows,tempos=independent_check(dat)
            self.assertEqual(rows,json.loads(q.stdout)['pitches'])
            self.assertEqual(rows[:len(X['seed_pitches'])],X['seed_pitches'])
            self.assertEqual(len(rows),len(X['seed_pitches'])+X['notes'])
            self.assertEqual(tempos,[60000000//X['bpm']])
            self.assertEqual(hashlib.sha256(dat).hexdigest(),Y['draft_midi_sha256'])

    def test_no_clobber(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'demo.mid'
            f.write_bytes(b'existing file')
            r=cli('render',R/'example.json',f)
            self.assertEqual(r.returncode,2)
            self.assertEqual(f.read_bytes(),b'existing file')

    def test_model_mass(self):
        for c in ([],[0],[0,12],[12,-12]):
            self.assertAlmostEqual(sum(m.distribution(W,c)),1)
            self.assertTrue(all(x>0 for x in m.distribution(W,c)))

    def test_composers_are_disjoint(self):
        splits=E['split_rollup']
        seen=set()
        for k in ('train','development','test'):
            group=set(splits[k]['composers'])
            self.assertTrue(group)
            self.assertFalse(group&seen)
            seen|=group
        self.assertEqual(sum(x['works'] for x in splits.values()),E['source_scores'])

    def test_same_scoring_scope(self):
        self.assertEqual({row['targets'] for row in E['test'].values()},{E['split_rollup']['test']['scorable_targets']})
        self.assertLess(E['test']['backoff_order2']['bits_per_interval'],E['test']['unconditional']['bits_per_interval'])

    def test_range_and_seed_validation(self):
        for bad in ([54,60],[60,77],[True,62],[60]):
            with self.assertRaises(ValueError):m.predict(W,bad)

    def test_repeat_long_form(self):
        a=m.melody(W,X['seed_pitches'],128,301)
        self.assertEqual(a,m.melody(W,X['seed_pitches'],128,301))
        self.assertEqual(len(a),len(X['seed_pitches'])+128)
        self.assertTrue(all(55<=x<=91 for x in a))

    def test_validate_rejects_negative_count(self):
        w=m.read(R/'weights.json')
        w['global'][0]=-1
        with self.assertRaises(ValueError):m.validate(w)

    def test_source_reader_closed(self):
        with tempfile.TemporaryDirectory() as d:
            source=m.read(P/'source-manifest.json')
            file=Path(d)/source['scores'][0]['file']
            file.write_bytes(b'wrong archive')
            with self.assertRaisesRegex(ValueError,'source checksum mismatch'):m.fit_manifest(d,source)
