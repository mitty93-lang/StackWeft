#!/usr/bin/env python3
"""Restore the signed-off portable distribution into a new local directory."""
import argparse,hashlib,io,json,pathlib,sys,zipfile
sha=lambda b:hashlib.sha256(b).hexdigest()
ap=argparse.ArgumentParser()
ap.add_argument('volumes',type=pathlib.Path,help='directory containing manifest.json and every listed ZIP')
ap.add_argument('output',type=pathlib.Path,help='new output directory, which must not yet exist')
arg=ap.parse_args()
if arg.output.exists() or arg.output.is_symlink():sys.exit('Output directory must not exist.')
reg=json.loads((arg.volumes/'manifest.json').read_bytes())
expected={}
for k in ('historical','supplemental'):
 expected[k]={x['path']:x for x in reg['namespaces'][k]}
found={k:{} for k in expected}
for part in reg['parts']:
 group=part['namespace']
 name=part['name']
 if pathlib.PurePosixPath(name).name!=name or group not in expected:sys.exit('Invalid part path.')
 b=(arg.volumes/name).read_bytes()
 if len(b)!=part['zip_bytes'] or sha(b)!=part['sha256']:sys.exit('Part checksum mismatch: '+name)
 with zipfile.ZipFile(io.BytesIO(b)) as arc:
  if len(arc.infolist())!=part['files']:sys.exit('Part count mismatch.')
  for item in arc.infolist():
   n=item.filename
   dest=pathlib.PurePosixPath(n)
   if dest.is_absolute() or '..' in dest.parts or '\\' in n or not n in expected[group] or n in found[group]:
    sys.exit('Unexpected archive path.')
   want=expected[group][n]
   if item.file_size!=want['size']:sys.exit('Unexpected member size.')
   content=arc.read(item)
   if sha(content)!=want['sha256']:sys.exit('Member checksum mismatch: '+n)
   found[group][n]=content
if any(found[k].keys()!=expected[k].keys() for k in expected):sys.exit('Missing archive files.')
arg.output.mkdir(parents=True,exist_ok=False)
for k,vals in found.items():
 for n,b in vals.items():
  p=arg.output/k/n
  p.parent.mkdir(parents=True,exist_ok=True)
  p.write_bytes(b)
print('Verified and restored',sum(len(v) for v in found.values()),'files.')
