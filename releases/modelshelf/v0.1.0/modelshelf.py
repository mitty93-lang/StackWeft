"""Discover registered StackWeft models offline and verify selected local weights without loading them."""
import argparse, hashlib, json, re, stat, sys, zipfile
from pathlib import Path

H = r'[a-f0-9]{64}'
NAME = r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}'
LICENSES = {'MIT', 'CC BY 4.0', 'Apache-2.0'}
COLUMNS = {'id','task','weight_license','heldout_rows','zip_path','artifact_commit','archive_bytes','archive_sha256','weights_sha256','weights_member'}

def local_bytes(p, limit):
    if p.is_symlink() or not p.is_file():
        raise ValueError('regular local file required')
    with p.open('rb') as f:
        b = f.read(limit + 1)
    if len(b) > limit:
        raise ValueError('input exceeds configured size')
    return b

def sha(b):
    return hashlib.sha256(b).hexdigest()

def load(p, pin):
    b = local_bytes(p, 4_000_000)
    if not re.fullmatch(H, pin) or sha(b) != pin:
        raise ValueError('JSON input pin mismatch')
    def pairs(seq):
        r = {}
        for k, v in seq:
            if k in r:
                raise ValueError('duplicate JSON key')
            r[k] = v
        return r
    return json.loads(b, object_pairs_hook=pairs)

def discover(shelf, policy):
    if set(shelf) != {'schema','offers'} or shelf['schema'] != 'stackweft.offline-shelf.v1' or not isinstance(shelf['offers'], list) or not 1 <= len(shelf['offers']) <= 300:
        raise ValueError('invalid shelf')
    if set(policy) != {'task','allowed_weight_licenses','min_heldout_rows','max_archive_bytes'} or not re.fullmatch(NAME, policy['task']):
        raise ValueError('invalid request')
    ls, n, cap = (policy[x] for x in ['allowed_weight_licenses','min_heldout_rows','max_archive_bytes'])
    if not isinstance(ls,list) or not ls or not set(ls) <= LICENSES or type(n) is not int or not 1 <= n <= 10**7 or type(cap) is not int or not 1 <= cap <= 50_000_000:
        raise ValueError('invalid request limits')
    ids, result, ranked, task_only = {}, [], [], 0
    for r in shelf['offers']:
        if set(r) != COLUMNS or not re.fullmatch(NAME,r['id']) or not re.fullmatch(NAME,r['task']) or r['id'] in ids:
            raise ValueError('invalid or repeated model')
        if r['weight_license'] is not None and r['weight_license'] not in LICENSES:
            raise ValueError('invalid license declaration')
        if not re.fullmatch(r'releases/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+\.zip',r['zip_path']) or not re.fullmatch(r'[a-f0-9]{40}',r['artifact_commit']) or not all(re.fullmatch(H,r[k]) for k in ('archive_sha256','weights_sha256')):
            raise ValueError('invalid immutable pin')
        if not re.fullmatch(r'(?:[A-Za-z0-9_-]+/)*weights\.json',r['weights_member']) or type(r['archive_bytes']) is not int or not 1 <= r['archive_bytes'] <= 50_000_000 or type(r['heldout_rows']) is not int or not 1 <= r['heldout_rows'] <= 10**7:
            raise ValueError('invalid evidence bounds')
        ids[r['id']] = r
        holds = []
        task_only += r['task'] == policy['task']
        if r['task'] != policy['task']: holds.append('task-mismatch')
        if r['weight_license'] not in ls: holds.append('weight-license-not-declared-or-allowed')
        if r['heldout_rows'] < n: holds.append('too-few-reported-heldout-rows')
        if r['archive_bytes'] > cap: holds.append('archive-budget')
        result.append({'id':r['id'],'holds':holds,'eligible':not holds})
        if not holds: ranked.append((r['archive_bytes'],r['id']))
    return ids, {'ordered_candidates':[k for _,k in sorted(ranked)],'decisions':result,'task_only_baseline':task_only}

def verify(row, path):
    import io
    b = local_bytes(path,row['archive_bytes'])
    if len(b) != row['archive_bytes'] or sha(b) != row['archive_sha256']:
        raise ValueError('archive identity mismatch')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names = set()
        target = None
        if len(z.infolist())>1000:
            raise ValueError('too many members')
        for member in z.infolist():
            name = member.filename
            if not name or any(c in name for c in ('\\',':')) or any(p in ('','.','..') for p in name.split('/')) or name.casefold() in names or stat.S_ISLNK(member.external_attr >> 16) or member.flag_bits & 1:
                raise ValueError('unsafe member')
            names.add(name.casefold())
            if name == row['weights_member']:
                target = member
        if target is None or target.file_size > 20_000_000:
            raise ValueError('weights missing or above limit')
        with z.open(target) as f:
            member = f.read(20_000_001)
        if len(member) > 20_000_000 or sha(member) != row['weights_sha256']:
            raise ValueError('weights identity mismatch')
    return {'verified':True,'id':row['id'],'archive_sha256':row['archive_sha256'],'weights_sha256':row['weights_sha256']}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('catalogue',type=Path); p.add_argument('--catalogue-sha256',required=True)
    p.add_argument('policy',type=Path); p.add_argument('--policy-sha256',required=True)
    p.add_argument('--select'); p.add_argument('--archive',type=Path); a=p.parse_args()
    try:
        ids,out=discover(load(a.catalogue,a.catalogue_sha256),load(a.policy,a.policy_sha256))
        if a.select:
            if a.select not in out['ordered_candidates']: raise ValueError('requested model is not eligible')
            row=ids[a.select]
            out['selection']={'id':a.select,'download':'https://raw.githubusercontent.com/mitty93-lang/StackWeft/'+row['artifact_commit']+'/'+row['zip_path']}
            if a.archive: out['intake']=verify(row,a.archive)
        elif a.archive: raise ValueError('archive requires a selected model')
    except (OSError,ValueError,TypeError,AttributeError,KeyError,zipfile.BadZipFile,RuntimeError) as exc:
        print('Input rejected:',exc,file=sys.stderr); return 2
    print(json.dumps(out,sort_keys=True,indent=2)); return 0

if __name__=='__main__': sys.exit(main())
