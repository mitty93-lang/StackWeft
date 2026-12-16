"""Replay and independently count qualification decisions on public factual metadata."""
from pathlib import Path
import hashlib,json,sqlite3,subprocess,sys

H=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    metadata=H/'evidence/qualification-projection.json'; approval=H/'demo/approval.json'
    expected=json.loads((H/'evidence/qualification.json').read_bytes())
    if digest(metadata)!=expected['projection_sha256']:
        raise ValueError("qualification projection pin mismatch")
    p=subprocess.run([sys.executable,"-B",str(H/'registryintake.py'),str(metadata),"--snapshot-sha256",expected['projection_sha256'],
        "review",str(approval),"--approvals-sha256",expected['approval_sha256']],capture_output=True,check=True)
    observed=json.loads(p.stdout)
    db=sqlite3.connect(':memory:')
    db.execute('create table listings(name, version, latest, status, remote)')
    db.execute('create table review(name, version, permits_remote)')
    db.executemany('insert into listings values(?,?,?,?,?)',[(r['name'],r['version'],r['latest'],r['status'],
        int(r['classes']==['remote_transport'])) for r in json.loads(metadata.read_bytes())['rows']])
    db.executemany('insert into review values(?,?,?)',[(r['name'],r['version'],int(r['allowed_classes']==['remote_transport']))
        for r in json.loads(approval.read_bytes())['approvals']])
    broad=db.execute('select listings.name,listings.version from listings join review on listings.name=review.name where latest=1 order by listings.name').fetchall()
    exact=db.execute("select name,version from listings join review using(name,version) where latest=1 and status='active' and remote=1 and permits_remote=1 order by name").fetchall()
    inactive=db.execute("select count(*) from listings where status!='active'").fetchone()[0]
    if [list(x) for x in exact]!=expected['independent_sql_exact_versions'] or [list(x) for x in broad]!=expected['independent_sql_name_latest_versions'] or inactive!=expected['genuine_inactive_rows'] or observed['summary']!=expected['summary']:
        raise ValueError("qualification result mismatch")
    print(json.dumps(observed['summary'],sort_keys=True))

if __name__=="__main__":
    main()
