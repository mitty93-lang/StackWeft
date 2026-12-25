"""Fictional local portfolio, optionally exact unredistributed W3C survey pair."""
import json,sys,subprocess,shutil
from pathlib import Path
import portfolio as p
ROOT=Path(__file__).resolve().parent
def setup(dest,w3c=None):
 d=Path(dest);d.mkdir();before=d/'before';after=d/'after';before.mkdir();after.mkdir()
 fixtures={
 'lesson.html':(b'<h1>Paint</h1><img id="flower" src="flower.png"><button id="go"></button>',b'<h1>Paint</h1><img id="flower" src="flower.png" alt="Flower"><button id="go">Continue</button>'),
 'reading.html':(b'<h1>Read</h1><input id="answer"><img id="page" alt="Page">',b'<h1>Read</h1><input id="answer"><img id="page">'),
 'new.html':(None,b'<h1>New page</h1><a id="go" href="#missing"></a>'),
 'retired.html':(b'<h1>Old page</h1><img id="old">',None),
 'stable.html':(b'<h1>Stable</h1>',b'<h1>Stable</h1>')}
 if w3c is not None:
  left,right=(Path(x).read_bytes()for x in w3c)
  if (p.sha(left),p.sha(right))!=('473d7ab9803d84c47391c02ed56ff8b9e9fca953a905a93c479b8111d0a552ff','c87b97dd849a16df5345cc0300d2c01bab58fc24f8881951ecdbe1d2211e6aee'):raise ValueError('original W3C survey pair pin mismatch')
  fixtures['survey.html']=(left,right)
 rows=[]
 for name,pair in fixtures.items():
  pins=[]
  for folder,raw in zip((before,after),pair):
   if raw is not None:(folder/name).write_bytes(raw)
   pins.append(p.sha(raw)if raw is not None else None)
  rows.append(dict(path=name,before_sha256=pins[0],after_sha256=pins[1]))
 req={'title':'Fictional static document portfolio','pages':rows}
 (d/'request.json').write_bytes(p.enc(req));return req
def call(*args):
 r=subprocess.run([sys.executable,'-B',str(ROOT/'portfolio.py'),*map(str,args)],check=True,capture_output=True,text=True);return json.loads(r.stdout)
def run(dest,w3c=None):
 d=Path(dest);setup(d,w3c);args=(d/'before',d/'after',d/'request.json');pre=call('preview',*args);res=call('export',*args,pre['confirmation'],d/'portfolio.zip')
 if res!=call('verify',*args,d/'portfolio.zip'):raise ValueError('replay mismatch')
 return {'confirmation':pre['confirmation'],'packet':res}
if __name__=='__main__':
 if len(sys.argv)not in (2,4):raise SystemExit('demo.py folder [exact-w3c-before.html exact-w3c-after.html]')
 print(json.dumps(run(sys.argv[1],sys.argv[2:]or None),indent=2))
