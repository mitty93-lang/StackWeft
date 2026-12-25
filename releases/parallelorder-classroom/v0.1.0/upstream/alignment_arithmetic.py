import hashlib,unicodedata

LANG=('bos_Latn','ces_Latn','hrv_Latn','pol_Latn','slk_Latn','slv_Latn')

def sha(b):return hashlib.sha256(b).hexdigest()

def norm(s):
 if not isinstance(s,str) or not s.strip() or len(s)>10000 or '\n' in s or '\r' in s:raise ValueError('nonempty single segment required')
 return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())

def audit(rows,manifest=None):
 if not isinstance(rows,list) or not 1<=len(rows)<=20000:raise ValueError('bad collection size')
 seen=set();found={}
 for r in rows:
  if not isinstance(r,dict) or set(r)!={'id','segments'} or type(r['id']) is not int or r['id']<1 or r['id'] in seen:raise ValueError('invalid or duplicate alignment ID')
  i=r['id'];seen.add(i);seg=r['segments']
  if not isinstance(seg,dict) or set(seg)!=set(LANG):raise ValueError('missing or unknown locale for '+str(i))
  # Preserve original bytes in the manifest; normalization operates only in features.
  for s in seg.values():norm(s)
  found[str(i)]={l:sha(t.encode()) for l,t in seg.items()}
 if manifest is not None and manifest!={'locales':list(LANG),'rows':found,'schema':'parallelproof.collection.v1'}:raise ValueError('collection segment digest or rows differ')
 return {'schema':'parallelproof.collection.v1','locales':list(LANG),'rows':found}
