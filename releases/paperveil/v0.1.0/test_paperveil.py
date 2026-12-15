import gzip,hashlib,io,json,re,shutil,subprocess,sys,tempfile,unittest,zipfile,zlib
from pathlib import Path
H=Path(__file__).parent
class Veil(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.d=Path(self.t.name)
        self.pages=self.d/'pages';shutil.copytree(H/'fixture',self.pages)
        self.p=self.d/'plan.json';self.p.write_bytes((H/'fixture-plan.json').read_bytes());self.z=self.d/'proof.zip'
    def cli(self,op='produce',code=0):
        r=subprocess.run([sys.executable,'-B',str(H/'paperveil.py'),op,str(self.p),str(self.pages),str(self.z)],capture_output=True,timeout=12)
        self.assertEqual(r.returncode,code,r.stderr);return r
    def modify(self,fn):
        x=json.loads(self.p.read_bytes());fn(x);self.p.write_text(json.dumps(x))
    def test_clean_produce_and_verify_exact(self):
        r=self.cli();self.assertEqual(r.stdout,(H/'FIXTURE-RESULT.json').read_bytes())
        self.assertEqual(self.cli('verify').stdout,r.stdout)
        self.assertEqual(hashlib.sha256(self.z.read_bytes()).hexdigest(),'81738281174f82219754bb34331b9ffc742f2d5574ae1c85e875f8146e69b7b7')
    def test_only_projected_images_and_pixels(self):
        self.cli()
        with zipfile.ZipFile(self.z) as z:
            self.assertEqual(z.namelist(),['receipt.json','redacted.pdf'])
            p=z.read('redacted.pdf')
        for k in [b'/JavaScript',b'/Metadata',b'/AcroForm',b'/Annots',b'/EmbeddedFiles',b'/Font']:
            self.assertNotIn(k,p)
        obj=re.findall(rb'/Subtype /Image /Width (\d+) /Height (\d+) /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length (\d+) >>\nstream\n',p)
        self.assertEqual(len(obj),2)
        matches=list(re.finditer(rb'/Subtype /Image .*? /Length (\d+) >>\nstream\n',p))
        plan=json.loads(self.p.read_bytes())
        for match,side in zip(matches,plan['pages']):
            raw=gzip.decompress((self.pages/side['file']).read_bytes());_,dim,_,pix=raw.split(b'\n',3);w,h=map(int,dim.split())
            actual=zlib.decompress(p[match.end():match.end()+int(match[1])]);self.assertEqual(len(actual),len(pix))
            # Independent scan across all input pixels, including original pixels outside rectangles.
            for y in range(h):
                targets=bytearray(pix[(y*w)*3:((y+1)*w)*3])
                for x0,y0,x1,y1 in side['masks']:
                    if y0<=y<y1:targets[x0*3:x1*3]=b'\0'*((x1-x0)*3)
                self.assertEqual(actual[(y*w)*3:((y+1)*w)*3],targets)
    def test_wrong_page_pin_rejected_without_output(self):
        self.modify(lambda x:x['pages'][0].update(sha256='0'*64))
        self.assertIn(b'digest mismatch',self.cli(code=2).stderr);self.assertFalse(self.z.exists())
    def test_traversal_and_bounds_refused(self):
        self.modify(lambda x:x['pages'][0].update(file='../page-1.ppm.gz'))
        self.assertIn(b'unsafe',self.cli(code=2).stderr)
        self.modify(lambda x:x['pages'][0].update(file='page-1.ppm.gz',masks=[[0,0,999,80]]))
        self.assertIn(b'outside',self.cli(code=2).stderr)
    def test_existing_archive_preserved_and_tamper_rejected(self):
        self.cli();old=self.z.read_bytes();self.cli(code=2);self.assertEqual(self.z.read_bytes(),old)
        self.z.write_bytes(old+b'!')
        self.assertIn(b'differs',self.cli('verify',2).stderr)
    def test_empty_masks_and_missing_pages_rejected(self):
        self.modify(lambda x:[q.update(masks=[]) for q in x['pages']])
        self.assertIn(b'no redaction',self.cli(code=2).stderr)
        (self.pages/'page-2.ppm.gz').unlink()
        self.assertIn(b'regular local',self.cli(code=2).stderr)
