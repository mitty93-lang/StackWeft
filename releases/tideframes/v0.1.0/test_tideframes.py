import json,struct,subprocess,sys,tempfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
import tideframes as t
H=Path(__file__).parent;D=H/'data';P=H/'verified-run';W=P/'weights.json';S=D/'noaa-hourly.json.gz'
def run(*x):return subprocess.run([sys.executable,'-B',str(H/'tideframes.py'),*map(str,x)],capture_output=True)
def gif_data(b):
    if b[:6]!=b'GIF89a':raise ValueError('wrong GIF header')
    w,h,flags,_,_=struct.unpack_from('<HHBBB',b,6);p=13+3*(2**((flags&7)+1))
    durations=[]; delays=[]; frames=[]
    def blocks(i):
        out=bytearray()
        while b[i]:
            size=b[i];out.extend(b[i+1:i+1+size]);i+=1+size
        return bytes(out),i+1
    while b[p]!=0x3b:
        if b[p]==0x21:
            tag=b[p+1];data,p=blocks(p+2)
            if tag==0xf9:delays.append(struct.unpack_from('<H',data,1)[0])
        elif b[p]==0x2c:
            p+=10;assert b[p]==3;p+=1;data,p=blocks(p)
            codes=[v for c in data for v in (c&15,c>>4)]
            pix=[]
            for c in codes:
                if c==9:break
                if c!=8:pix.append(c)
            assert len(pix)==w*h
            frames.append(tuple(pix));durations+=delays;delays=[]
        else:raise ValueError('unexpected GIF block')
    assert p+1==len(b)
    return w,h,frames,durations
class Tests(unittest.TestCase):
    def test_actual_svg_cli_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'motion.svg';q=run('render',S,'2023-04-15',p,'--weights',W)
            self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(p.read_bytes(),(D/'honolulu-example.svg').read_bytes())
            x=ET.fromstring(p.read_bytes())
            a=x.findall('.//{*}animate');self.assertEqual(len(a),2)
            self.assertTrue(all(len(i.get('values').split(';'))==24 for i in a))
            self.assertFalse(x.findall('.//{*}script'))
    def test_actual_gif_cli_and_24_frames(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'motion.gif';q=run('gif',S,'2023-04-15',p,'--weights',W)
            self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(p.read_bytes(),(D/'honolulu-preview.gif').read_bytes())
            w,h,frames,dur=gif_data(p.read_bytes())
            self.assertEqual((w,h,len(frames),len(set(frames)),sum(dur)),(128,64,24,24,800))
    def test_actual_invalid_date_produces_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'never.svg';q=run('render',S,'2026-12-01',p)
            self.assertEqual(q.returncode,2);self.assertFalse(p.exists());self.assertFalse(q.stdout)
    def test_actual_weights_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'never.gif';w=Path(d)/'wrong.json';a=json.loads(W.read_bytes());a['snapshot_sha256']='0'*64;w.write_text(json.dumps(a))
            q=run('gif',S,'2023-04-15',p,'--weights',w)
            self.assertEqual(q.returncode,2);self.assertFalse(p.exists());self.assertIn(b'snapshot does not match',q.stderr)
    def test_overwrite_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'prior.gif';p.write_bytes(b'old')
            q=run('gif',S,'2023-04-15',p)
            self.assertEqual(q.returncode,2);self.assertEqual(p.read_bytes(),b'old')
    def test_observed_only(self):
        p=t.svg(t.read(S),'2023-04-15',4)
        x=ET.fromstring(p);self.assertEqual(len(x.findall('.//{*}polyline')),1)
    def test_model_fixture_exact(self):
        q=run('predict',W,P/'fixture.json')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(P/'fixture-result.json').read_bytes())
    def test_full_exact_retrain(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'replay';q=run('train',S,p);self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual({x.name:x.read_bytes() for x in p.iterdir()},{x.name:x.read_bytes() for x in P.iterdir()})
    def test_signed_sensor_input_and_no_imputation(self):
        q=json.loads(t.read(S));q['heights_mm'].pop()
        with self.assertRaises(ValueError):t.snapshot(t.enc(q))
        with self.assertRaises(ValueError):t.mm('NaN')
        self.assertEqual(t.mm('-0.105'),-105)
    def test_benchmark_evidence(self):
        e=json.loads((P/'evaluation.json').read_bytes());self.assertEqual((e['fit_rows'],e['development_rows'],e['holdout_rows']),(1416,744,720))
        self.assertLess(e['heldout_mae_mm'],e['same_hour_previous_day_mae_mm'])
