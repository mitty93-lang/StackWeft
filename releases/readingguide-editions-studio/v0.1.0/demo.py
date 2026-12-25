"""Create native fictional guide and two independently approved local editions."""
import json,sys,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent;UP=ROOT/'upstream'
def run(script,*args):
 p=subprocess.run([sys.executable,'-B',str(script),*map(str,args)],capture_output=True,text=True,check=True)
 return json.loads(p.stdout)if p.stdout.strip()else None
def setup(out):
 d=Path(out);d.mkdir();run(UP/'examples/make_notes.py',d/'workshop-notes')
 notes=d/'workshop-notes/notes.json';plan=UP/'examples/plan.json';db=d/'workshop.sqlite';packet=d/'guide.zip'
 run(UP/'guide.py','init',db);run(UP/'guide.py','draft',db,'workshop',notes,plan,'--expected',0);r=run(UP/'guide.py','export',db,'workshop',1,packet)
 if run(UP/'guide.py','verify',packet,notes,plan,'workshop',1)['sha256']!=r['sha256']:raise ValueError("native guide verification failed")
 base=[packet,r['sha256'],notes,plan,'workshop',1];pre=run(ROOT/'editions.py','preview','participant',*base)
 authored={'guide_sha256':r['sha256'],'sections':[{'note_id':s['note_id'],'note_revision':s['note_revision'],'question_sha256':s['question_sha256'],'discussion_points':(['FACILITATOR ONLY: Compare the three described shapes.']if s['note_id']=='cloud'else ['FACILITATOR ONLY: Discuss an example of ripples.'])}for s in pre['edition']['sections']]}
 key=d/'facilitator.json';key.write_text(json.dumps(authored,indent=2)+'\n')
 return base,key
def demo(out):
 d=Path(out);base,key=setup(d);results=[]
 for role in ('participant','facilitator'):
  opts=[] if role=='participant'else ['--facilitator-file',key]
  pre=run(ROOT/'editions.py','preview',role,*base,*opts);dest=d/(role+'.zip')
  r=run(ROOT/'editions.py','export',role,*base,pre['confirmation'],dest,*opts)
  if run(ROOT/'editions.py','verify',role,*base,dest,*opts)!=r:raise ValueError("edition replay mismatch")
  results.append(r)
 return {'guide_sha256':base[1],'editions':results}
if __name__=='__main__':print(json.dumps(demo(sys.argv[1]),indent=2))
