from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,subprocess
R=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R/'original'))
from demo_workflow import cmd,demo
P=Path(__file__).resolve().parent
with TemporaryDirectory() as tmp:
 work=Path(tmp)/'demo';demo(work);db=work/'demo.sqlite';d=R/'original'/'demo'
 pins=json.loads((d/'pins.json').read_bytes())
 total=0
 for model,batch in [('sparseloom',d/'sparseloom-batch.json'),('weightvault',sorted(d.glob('weightvault-batch-*.json'))[0])]:
  for tag,version in [('pinned-before-switch','published'),('comparison-job','comparison'),('rollback-job','published')]:
   name=f'{model}-{tag}';payload=cmd(db,'result',name); saved=work/(name+'.json')
   saved.write_text(json.dumps(payload))
   pack=d/'models'/f'{model}-{version}';pin=pins[f'{model}-{version}']
   args=[sys.executable,'-B',str(P/'replay_check.py'),'--result',str(saved),'--batch',str(batch),
         '--pack',str(pack),'--job',name,'--model',model,'--version',version,'--pin']
   got=subprocess.run(args+[pin],capture_output=True,text=True,timeout=20);assert got.returncode==0,got.stderr
   z=json.loads(got.stdout);assert z=={'receipt_consistent':True,'native_replay_matches':True,'job':name,'model':model,'version':version,'rows':payload['receipt']['rows']}
   wrong=subprocess.run(args+['0'*64],capture_output=True,text=True,timeout=20);assert wrong.returncode==2 and not wrong.stdout
   total+=z['rows'];print(json.dumps(z),flush=True)
 print(json.dumps({'rows_over_replayed_versions':total,'stock_receipts':6,'wrong_pin_rejections':6}))
