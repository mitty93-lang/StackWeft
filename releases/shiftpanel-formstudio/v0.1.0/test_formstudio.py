import unittest,tempfile,subprocess,sys,json,hashlib,itertools,re
from pathlib import Path
import formstudio as f
P=Path(__file__).with_name('formstudio.py');F=P.parent/'fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
class Studio(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.spec=self.d/'form.json';self.spec.write_bytes((F/'form.json').read_bytes());self.pin=sha(self.spec.read_bytes())
 def tearDown(self):self.t.cleanup()
 def runx(self,cmd,*args,fail=False):
  r=subprocess.run([sys.executable,'-B',str(P),cmd,str(self.spec),'--pin',self.pin,*map(str,args)],capture_output=True,text=True)
  self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
  if fail:self.assertNotIn('Traceback',r.stderr);return
  return json.loads(r.stdout)
 def test_cli(self):
  page=self.d/'form.html';self.runx('render',page);self.runx('verify-page',page);raw=page.read_bytes()
  self.assertIn(b'&lt;worksheet&gt;',raw);self.assertNotIn(b'<worksheet>',raw);self.assertIn(b'aria-live="polite"',raw)
  self.runx('render',page,fail=True);self.assertEqual(page.read_bytes(),raw)
  for k in ('pass','review'):
   result=self.d/(k+'.json');q=self.runx('evaluate',F/(k+'.json'),result);self.assertEqual(q['status'],k);self.runx('verify',result);obj=json.loads(result.read_bytes());obj['status']='pass' if k=='review' else 'review';result.write_text(json.dumps(obj));self.runx('verify',result,fail=True)
  page.write_bytes(raw+b'x');self.runx('verify-page',page,fail=True)
 def test_independent_native_ui(self):
  page=self.d/'form.html';self.runx('render',page);q=f.spec(self.spec.read_bytes());samples=[]
  for a,b,t in itertools.product(range(5),repeat=3):
   inp={'red':a,'blue':b,'target':t,'shape':'circle' if (a+b)%2 else 'square'}
   rules={'matches-target':a+b==t,'red-at-least-blue':a>=b,'low-le-high':min(a,b)<=max(a,b)};status='pass' if all(rules.values()) else 'review'
   expected={'schema':'shiftpanel.formstudio.v1','credit':f.CREDIT,'spec_sha256':self.pin,'inputs':inp,'derived':{'total':a+b,'difference':a-b,'low':min(a,b),'high':max(a,b)},'rules':rules,'status':status}
   self.assertEqual(f.evaluate(q,self.pin,inp),expected);samples.append({'inputs':inp,'status':status,'expected':json.dumps(expected,sort_keys=True,indent=2,allow_nan=False)+'\n'})
  p=self.d/'samples.json';p.write_text(json.dumps(samples));r=subprocess.run(['node',str(P.parent/'dom-test.cjs'),str(page),str(p)],capture_output=True,text=True)
  self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('125 exact receipt cases',r.stdout)
 def test_bad_spec_or_input(self):
  raw=self.spec.read_bytes();out=self.d/'bad.html'
  for k in ('code','forward','bool','bad-op','dup','prototype'):
   q=json.loads(raw)
   if k=='code':q['code']='print(1)'
   if k=='forward':q['derived'][0]['left']='low'
   if k=='bool':q['fields'][0]['min']=False
   if k=='bad-op':q['derived'][0]['op']='eval'
   if k=='dup':q['fields'][1]['id']='red'
   if k=='prototype':q['fields'][0]['id']='constructor'
   self.spec.write_text(json.dumps(q));self.pin=sha(self.spec.read_bytes());self.runx('render',out,fail=True);self.assertFalse(out.exists())
  self.spec.write_bytes(raw);self.pin=sha(raw);p=self.d/'input.json';r=self.d/'result.json'
  for x in ({'red':True,'blue':2,'target':5,'shape':'circle'},{'red':11,'blue':2,'target':5,'shape':'circle'},{'red':3,'blue':2,'target':5,'shape':'unknown'},{'red':3,'blue':2,'target':5,'shape':'circle','extra':6}):
   p.write_text(json.dumps(x));self.runx('evaluate',p,r,fail=True);self.assertFalse(r.exists())
  self.pin='0'*64;self.runx('render',out,fail=True)
if __name__=='__main__':unittest.main()
