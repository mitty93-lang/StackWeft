import contextlib,copy,io,json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import delivery as d
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent;D=H/'parent'/'demo'
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.root=Path(cls.t.name);cls.seed=cls.root/'seed.sqlite';cls.pins=lb.decode((D/'pins.json').read_bytes())
  cmd(cls.seed,'init')
  for m in ('sparseloom','weightvault'):
   for v in ('published','comparison'):cmd(cls.seed,'register',m,v,D/'models'/(m+'-'+v),'--pin',cls.pins[m+'-'+v])
   cmd(cls.seed,'promote',m,'published')
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def setUp(self):
  self.t2=tempfile.TemporaryDirectory(dir=self.root);self.w=Path(self.t2.name);self.db=self.w/'workspace.sqlite'
  with sqlite3.connect(self.seed) as src,sqlite3.connect(self.db) as dst:src.backup(dst)
  self.inputs=self.w/'datasets';self.inputs.mkdir();self.manifest=self.w/'manifest.json'
  fs={'sparseloom':[D/'sparseloom-batch.json'],'weightvault':sorted(D.glob('weightvault-batch-*.json'))};self.fs=fs
  inputs=[]
  for m,paths in fs.items():
   entries=[]
   for path in paths:
    b=path.read_bytes();(self.inputs/path.name).write_bytes(b);entries.append({'name':path.name,'format':'native-json','sha256':lb.digest(b)})
   inputs.append({'model':m,'version':'published','model_pin':self.pins[m+'-published'],'files':entries})
  self.doc={'schema':'stackweft.bulk-files.v1','batch':'delivery','inputs':inputs};self.save_doc(self.doc)
 def tearDown(self):self.t2.cleanup()
 def save_doc(self,doc):
  b=lb.enc(doc);self.manifest.write_bytes(b);self.pin=lb.digest(b)
 def args(self):return (self.db,self.inputs,self.manifest,self.pin)
 def dump(self):
  with sqlite3.connect(self.db) as c:return tuple(c.iterdump())
 def jobs(self):
  with sqlite3.connect(self.db) as c:return c.execute('SELECT id,status FROM job ORDER BY id').fetchall()
 def test_full_delivery_independent_native(self):
  before=self.dump();plan=d.read_plan(*self.args());self.assertEqual(plan['state'],'ready');self.assertEqual(plan['jobs'],5);self.assertEqual(before,self.dump())
  out=self.w/'delivery.zip';x=d.run(*self.args(),out);self.assertEqual(x['rows'],4213);self.assertEqual(len(self.jobs()),5);self.assertTrue(all(v=='complete' for _,v in self.jobs()))
  with zipfile.ZipFile(out) as z:
   self.assertEqual(set(z.namelist()),{'dataset-manifest.json','native-result.json','aligned-results.zip','delivery-receipt.json','README.md','SHA256SUMS'})
   self.assertEqual(z.read('dataset-manifest.json'),self.manifest.read_bytes());r=lb.decode(z.read('native-result.json'))['native_result']
   self.assertNotIn('weights.json',z.namelist())
   for m in r['models']:
    name=m['model'];field='predictions' if name=='sparseloom' else 'rows';expected=[]
    for f in self.fs[name]:expected.extend(native(name,D/'models'/(name+'-published'),f,self.w)[field])
    self.assertEqual(m['result'][field],expected)
  before=self.dump();self.assertTrue(d.verify(*self.args(),out)['verified']);self.assertEqual(before,self.dump())
  for m in ('sparseloom','weightvault'):cmd(self.db,'promote',m,'comparison')
  before=self.dump();other=self.w/'recovered.zip';d.recover(*self.args(),other);self.assertEqual(out.read_bytes(),other.read_bytes());self.assertEqual(before,self.dump())
 def test_fault_and_read_only_recovery(self):
  with patch('delivery.atomic',side_effect=OSError('injected final delivery write failure')):
   with self.assertRaisesRegex(OSError,'injected'):d.run(*self.args(),self.w/'failed.zip')
  self.assertFalse((self.w/'failed.zip').exists());self.assertEqual(d.read_plan(*self.args())['state'],'complete')
  before=self.dump();out=self.w/'fixed.zip';d.recover(*self.args(),out);self.assertEqual(before,self.dump())
  self.assertTrue(d.verify(*self.args(),out)['verified']);self.assertEqual(before,self.dump())
  with self.assertRaises(ValueError):d.run(*self.args(),out)
  self.assertEqual(before,self.dump())
 def test_refuse_changed_and_pending(self):
  before=self.dump()
  with self.assertRaisesRegex(ValueError,'complete'):d.recover(*self.args(),self.w/'not-yet.zip')
  self.assertEqual(before,self.dump());self.assertEqual(self.jobs(),[])
  broken=copy.deepcopy(self.doc);broken['inputs'][0]['files'][0]['sha256']='0'*64;self.save_doc(broken)
  with self.assertRaisesRegex(ValueError,'dataset digest'):d.run(*self.args(),self.w/'no.zip')
  self.assertEqual(before,self.dump())
  self.save_doc(self.doc);cmd(self.db,'promote','sparseloom','comparison');before=self.dump()
  with self.assertRaisesRegex(ValueError,'active version'):d.run(*self.args(),self.w/'no.zip')
  self.assertEqual(before,self.dump())
 def test_rehashed_forgery_and_cli(self):
  cli=[sys.executable,'-B',str(H/'delivery.py')];args=[str(self.db),str(self.inputs),str(self.manifest),'--pin',self.pin]
  out=self.w/'packet.zip';r=subprocess.run(cli+['run']+args+[str(out)],capture_output=True,timeout=60);self.assertEqual(r.returncode,0,r.stderr)
  before=self.dump();r=subprocess.run(cli+['verify']+args+[str(out)],capture_output=True,timeout=60);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(before,self.dump())
  with zipfile.ZipFile(out) as z:files={k:z.read(k) for k in z.namelist() if k!='SHA256SUMS'}
  receipt=lb.decode(files['delivery-receipt.json']);receipt['rows']=1;files['delivery-receipt.json']=lb.enc(receipt);files['SHA256SUMS']=(''.join(lb.digest(v)+'  '+k+'\n' for k,v in sorted(files.items()))).encode()
  bad=self.w/'bad.zip'
  with zipfile.ZipFile(bad,'w') as z:
   for k,v in sorted(files.items()):
    i=zipfile.ZipInfo(k,(2026,12,23,0,0,0));i.create_system=3;i.external_attr=0o100600<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
  with self.assertRaisesRegex(ValueError,'replay'):d.verify(*self.args(),bad)
  self.assertEqual(before,self.dump())
if __name__=='__main__':unittest.main()
